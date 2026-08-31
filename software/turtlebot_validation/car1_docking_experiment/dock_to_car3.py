#!/usr/bin/env python3
"""Cautiously scan for Car 3's rear Tag 3 and dock Car 1 behind it.

Motion is refused unless --confirm-safe is supplied.  Car 3 must remain still.
Car 2 is not contacted.  Every movement is followed by a zero-velocity command.
"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
import math
from pathlib import Path
import signal
import time
from typing import Any

import cv2
import numpy as np

from motors import Motors
from raw10_camera import Raw10Camera


def args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-safe", action="store_true", help="allow physical motion after clearing the workspace")
    parser.add_argument("--dry-run", action="store_true", help="capture/detect only; do not open the motor controller")
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("dock_config.json"))
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).with_name("dock_runs"))
    return parser.parse_args()


class Detector:
    def __init__(self, cfg: dict[str, Any]) -> None:
        self.target_id = int(cfg["target_tag_id"])
        self.marker_size = float(cfg["marker_size_m"])
        intr = cfg["fallback_intrinsics"]
        self.matrix = np.array([[intr["fx"], 0, intr["cx"]], [0, intr["fy"], intr["cy"]], [0, 0, 1]], dtype=np.float64)
        self.distortion = np.asarray(intr["dist_coeffs"], dtype=np.float64).reshape(-1, 1)
        dictionary = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, str(cfg["dictionary"])))
        if hasattr(cv2.aruco, "ArucoDetector"):
            self.detector = cv2.aruco.ArucoDetector(dictionary, cv2.aruco.DetectorParameters())
            self.detect_fn = lambda gray: self.detector.detectMarkers(gray)
        else:
            parameters = cv2.aruco.DetectorParameters_create()
            self.detect_fn = lambda gray: cv2.aruco.detectMarkers(gray, dictionary, parameters=parameters)
        half = self.marker_size / 2
        self.object_points = np.array([[-half, half, 0], [half, half, 0], [half, -half, 0], [-half, -half, 0]], dtype=np.float32)

    def find(self, frame: np.ndarray) -> dict[str, Any] | None:
        corners, ids, _ = self.detect_fn(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
        if ids is None:
            return None
        for corner, marker_id in zip(corners, ids.reshape(-1)):
            if int(marker_id) != self.target_id:
                continue
            points = corner.reshape(4, 2).astype(np.float32)
            ok, _rvec, tvec = cv2.solvePnP(self.object_points, points, self.matrix, self.distortion, flags=cv2.SOLVEPNP_IPPE_SQUARE)
            if not ok or float(tvec[2, 0]) <= 0:
                continue
            center = points.mean(axis=0).astype(int)
            return {"distance_m": float(np.linalg.norm(tvec)), "center_x": int(center[0]), "center_y": int(center[1]), "corners": corner}
        return None


def save_frame(frame: np.ndarray, target: dict[str, Any] | None, path: Path, note: str) -> None:
    image = frame.copy()
    if target:
        cv2.aruco.drawDetectedMarkers(image, [target["corners"]], np.array([[3]], dtype=np.int32))
        text = f"ID 3 D ~{target['distance_m']:.3f}m C ({target['center_x']},{target['center_y']})"
        cv2.putText(image, text, (8, 26), cv2.FONT_HERSHEY_SIMPLEX, .52, (0, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(image, note, (8, image.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX, .48, (255, 255, 255), 1, cv2.LINE_AA)
    if not cv2.imwrite(str(path), image):
        raise RuntimeError(f"could not save {path}")


def turn(motors: Motors, left: bool, radians: float, speed: float) -> None:
    (motors.turn_left if left else motors.turn_right)(speed)
    try:
        time.sleep(abs(radians / speed))
    finally:
        motors.stop()


def stopped(motors: Motors, seconds: float) -> None:
    motors.stop(); time.sleep(seconds)
    status = motors.get_feedback()
    if status["velocity_left_raw"] != 0 or status["velocity_right_raw"] != 0:
        raise RuntimeError(f"wheel motion remained after stop: {status}")


def main() -> int:
    cli = args()
    if not cli.dry_run and not cli.confirm_safe:
        raise SystemExit("REFUSED: use --confirm-safe only after clearing the workspace")
    cfg = json.loads(cli.config.read_text(encoding="utf-8"))
    scan, dock = cfg["scan"], cfg["docking"]
    run_dir = cli.output_dir / datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=False)
    width = int(cfg["camera"]["width"])
    camera = Raw10Camera(
        width,
        int(cfg["camera"]["height"]),
        device=str(cfg["camera"].get("device", "/dev/video0")),
    )
    detector, motors = Detector(cfg), None
    interrupted = False
    def interrupt(_signal: int, _frame: Any) -> None:
        nonlocal interrupted; interrupted = True
    signal.signal(signal.SIGINT, interrupt); signal.signal(signal.SIGTERM, interrupt)
    try:
        if not cli.dry_run:
            opencr = cfg.get("opencr", {})
            motors = Motors(
                device=str(opencr.get("device", "/dev/ttyACM0")),
                baudrate=int(opencr.get("baudrate", 1_000_000)),
            )
            motors.connect(); stopped(motors, .4)
        target: dict[str, Any] | None = None
        for direction in range(int(scan["directions"])):
            if interrupted: raise KeyboardInterrupt
            if direction and not cli.dry_run:
                turn(motors, True, math.radians(float(scan["step_deg"])), float(scan["turn_speed_rad_s"]))
                stopped(motors, float(scan["settle_s"]))
            for photo in range(int(scan["photos_per_direction"])):
                frame = camera.capture(); target = detector.find(frame)
                save_frame(frame, target, run_dir / f"scan_{direction:02d}_{photo}.jpg", f"scan {direction * float(scan['step_deg']):.0f} deg")
                print(f"SCAN direction={direction} photo={photo} target={None if target is None else round(target['distance_m'], 3)}", flush=True)
                if target: break
                time.sleep(.25)
            if target: break
        if not target:
            # Directions 0..11 leave Car 1 at +330 degrees. Restore its
            # initial heading before the separate Car 3 tag-reveal sequence.
            if not cli.dry_run:
                turn(motors, True, math.radians(float(scan["step_deg"])), float(scan["turn_speed_rad_s"]))
                stopped(motors, float(scan["settle_s"]))
            print("RESULT no Tag 3 found; Car1 restored to initial heading and stopped; run Car3 tag-reveal sequence next", flush=True); return 3
        if cli.dry_run:
            print("RESULT dry-run Tag 3 found; no motion was enabled", flush=True); return 0
        for align in range(18):
            if interrupted: raise KeyboardInterrupt
            frame = camera.capture(); target = detector.find(frame)
            save_frame(frame, target, run_dir / f"align_{align:02d}.jpg", f"align {align}")
            if not target: raise RuntimeError("Tag 3 lost during alignment")
            error = target["center_x"] - width // 2
            if abs(error) <= int(dock["align_tolerance_px"]): break
            turn(motors, left=error < 0, radians=min(.16, max(.045, abs(error) / width * .55)), speed=.18); stopped(motors, .25)
        else: raise RuntimeError("could not centre Tag 3")
        last_distance, lost = float(target["distance_m"]), 0
        while last_distance > float(dock["visual_handoff_m"]):
            if interrupted: raise KeyboardInterrupt
            motors.forward(float(dock["approach_speed_m_s"])); time.sleep(float(dock["approach_pulse_s"])); stopped(motors, .25)
            frame = camera.capture(); target = detector.find(frame)
            save_frame(frame, target, run_dir / f"approach_{int(time.time()*1000)}.jpg", "approach")
            if not target:
                lost += 1
                if lost >= 2: raise RuntimeError("Tag 3 lost before final handoff")
                continue
            lost = 0; last_distance = float(target["distance_m"])
            error = target["center_x"] - width // 2
            if abs(error) > 48: turn(motors, left=error < 0, radians=.05, speed=.16); stopped(motors, .2)
        remaining = max(0.0, last_distance - float(dock["target_camera_to_tag_m"]))
        if remaining > float(dock["max_blind_final_m"]): raise RuntimeError(f"refusing blind final movement of {remaining:.3f}m")
        if remaining > .003:
            motors.forward(.02); time.sleep(remaining / .02); stopped(motors, .5)
        print("RESULT Car1 docked behind Car3; target camera-to-Tag distance=0.10m", flush=True)
        return 0
    except KeyboardInterrupt:
        print("RESULT interrupted", flush=True); return 130
    except Exception as exc:
        print(f"RESULT aborted: {type(exc).__name__}: {exc}", flush=True); return 1
    finally:
        if motors:
            try: motors.stop()
            finally: motors.close()
        print("SAFE_STOP Car1 velocity=0", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
