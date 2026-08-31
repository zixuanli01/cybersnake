#!/usr/bin/env python3
"""Scan in 15-degree stops, acquire one ArUco ID, and approach cautiously."""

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
from picamera2 import Picamera2

from aruco_stream import load_intrinsics
from motors import Motors


SCAN_STEP_DEG = 15.0
SCAN_ANGULAR_SPEED = 0.35
SCAN_SETTLE_S = 0.55
ALIGN_ANGULAR_SPEED = 0.22
ALIGN_TOLERANCE_PX = 24
APPROACH_SPEED_M_S = 0.025
APPROACH_PULSE_S = 0.45
VISUAL_HANDOFF_M = 0.10
FINAL_TARGET_M = 0.05
MAX_FINAL_BLIND_M = 0.06
MAX_APPROACH_S = 180.0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--confirm-safe", action="store_true")
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("aruco_config.json"))
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).with_name("scan_photos"))
    return parser.parse_args()


class Detector:
    def __init__(self, config: dict[str, Any], base_dir: Path):
        self.allowed_ids = {int(value) for value in config["allowed_ids"]}
        self.marker_size = float(config["marker_size_m"])
        self.matrix, self.distortion, self.calibrated, self.calibration_source = load_intrinsics(config, base_dir)
        dictionary_name = str(config["dictionary"])
        dictionary = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, dictionary_name))
        parameters = cv2.aruco.DetectorParameters()
        parameters.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
        self.detector = cv2.aruco.ArucoDetector(dictionary, parameters)
        half = self.marker_size / 2.0
        self.object_points = np.array(
            [[-half, half, 0.0], [half, half, 0.0], [half, -half, 0.0], [-half, -half, 0.0]],
            dtype=np.float32,
        )

    def detect(self, frame: np.ndarray, target_id: int | None = None) -> list[dict[str, Any]]:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        corners, ids, _ = self.detector.detectMarkers(gray)
        found: list[dict[str, Any]] = []
        if ids is None:
            return found
        for marker_corners, marker_id_value in zip(corners, ids.reshape(-1)):
            marker_id = int(marker_id_value)
            if marker_id not in self.allowed_ids or (target_id is not None and marker_id != target_id):
                continue
            image_points = marker_corners.reshape(4, 2).astype(np.float32)
            ok, rvec, tvec = cv2.solvePnP(
                self.object_points,
                image_points,
                self.matrix,
                self.distortion,
                flags=cv2.SOLVEPNP_IPPE_SQUARE,
            )
            if not ok:
                continue
            xyz = tvec.reshape(3)
            distance = float(np.linalg.norm(xyz))
            if not math.isfinite(distance) or float(xyz[2]) <= 0:
                continue
            center = image_points.mean(axis=0)
            found.append(
                {
                    "id": marker_id,
                    "distance_m": distance,
                    "center_x": int(round(float(center[0]))),
                    "center_y": int(round(float(center[1]))),
                    "corners": marker_corners,
                    "rvec": rvec,
                    "tvec": tvec,
                }
            )
        return found


def capture_fresh(camera: Picamera2, discard: int = 2) -> np.ndarray:
    frame = camera.capture_array("main")
    for _ in range(discard):
        frame = camera.capture_array("main")
    return frame


def annotate_and_save(frame: np.ndarray, detections: list[dict[str, Any]], output: Path, note: str) -> None:
    for item in detections:
        corners = item["corners"]
        cv2.aruco.drawDetectedMarkers(frame, [corners], np.array([[item["id"]]], dtype=np.int32))
        center = (item["center_x"], item["center_y"])
        cv2.drawMarker(frame, center, (0, 0, 255), cv2.MARKER_CROSS, 18, 2)
        cv2.putText(
            frame,
            f"ID {item['id']} D {item['distance_m']:.3f}m C {center}",
            (max(4, center[0] - 110), max(24, center[1] - 14)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 255),
            2,
            cv2.LINE_AA,
        )
    cv2.putText(frame, note, (8, frame.shape[0] - 12), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    if not cv2.imwrite(str(output), frame):
        raise RuntimeError(f"failed to save {output}")


def stopped_pause(motors: Motors, seconds: float) -> None:
    motors.stop()
    time.sleep(seconds)
    feedback = motors.get_feedback()
    if feedback["velocity_left_raw"] != 0 or feedback["velocity_right_raw"] != 0:
        raise RuntimeError(f"wheels did not stop: {feedback}")


def turn_for(motors: Motors, left: bool, angular_speed: float, duration: float) -> None:
    if duration <= 0:
        return
    (motors.turn_left if left else motors.turn_right)(angular_speed)
    try:
        deadline = time.monotonic() + duration
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(0.05, remaining))
    finally:
        motors.stop()


def choose_scan_target(detections: list[dict[str, Any]], image_width: int) -> dict[str, Any]:
    return min(detections, key=lambda item: abs(item["center_x"] - image_width / 2))


def main() -> int:
    args = parse_args()
    if not args.confirm_safe:
        raise SystemExit("REFUSED: rerun with --confirm-safe after clearing the robot area")
    config_path = args.config.expanduser().resolve()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    detector = Detector(config, config_path.parent)
    output_dir = args.output_dir.expanduser().resolve() / datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir.mkdir(parents=True, exist_ok=False)
    camera_cfg = config["camera"]
    width, height = int(camera_cfg["width"]), int(camera_cfg["height"])
    camera = Picamera2()
    camera.configure(camera.create_video_configuration(
        main={"size": (width, height), "format": "RGB888"},
        raw={"size": (int(camera_cfg["sensor_width"]), int(camera_cfg["sensor_height"]))},
        controls={"FrameRate": float(camera_cfg["fps"])},
        buffer_count=4,
    ))
    motors = Motors()
    interrupted = False

    def request_stop(_signum: int, _frame: Any) -> None:
        nonlocal interrupted
        interrupted = True

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)

    try:
        camera.start()
        time.sleep(1.0)
        motors.connect()
        stopped_pause(motors, 0.3)
        print(f"READY calibrated={detector.calibrated} source={detector.calibration_source}", flush=True)

        target: dict[str, Any] | None = None
        for step in range(25):
            if interrupted:
                raise KeyboardInterrupt
            if step > 0:
                turn_duration = math.radians(SCAN_STEP_DEG) / SCAN_ANGULAR_SPEED
                print(f"SCAN step={step}/24 turn_left={SCAN_STEP_DEG:.1f}deg", flush=True)
                turn_for(motors, True, SCAN_ANGULAR_SPEED, turn_duration)
                stopped_pause(motors, SCAN_SETTLE_S)
            frame = capture_fresh(camera)
            detections = detector.detect(frame)
            annotate_and_save(frame, detections, output_dir / f"scan_{step:02d}.jpg", f"scan {step * SCAN_STEP_DEG:.0f} deg")
            printable = [(item["id"], round(item["distance_m"], 3), item["center_x"], item["center_y"]) for item in detections]
            print(f"PHOTO step={step} detections={printable}", flush=True)
            if detections:
                target = choose_scan_target(detections, width)
                motors.stop()
                print(f"TARGET id={target['id']} distance={target['distance_m']:.3f}m center=({target['center_x']},{target['center_y']})", flush=True)
                break
        if target is None:
            print("RESULT no allowed ID found after one full scan", flush=True)
            return 3

        target_id = int(target["id"])
        lost_count = 0
        for align_step in range(24):
            if interrupted:
                raise KeyboardInterrupt
            frame = capture_fresh(camera)
            detections = detector.detect(frame, target_id)
            if not detections:
                lost_count += 1
                motors.stop()
                print(f"ALIGN target_lost count={lost_count}", flush=True)
                if lost_count >= 3:
                    raise RuntimeError("target lost during alignment")
                time.sleep(0.25)
                continue
            lost_count = 0
            target = detections[0]
            error_px = target["center_x"] - width // 2
            annotate_and_save(frame, detections, output_dir / f"align_{align_step:02d}.jpg", f"align error {error_px}px")
            print(f"ALIGN step={align_step} error_px={error_px} distance={target['distance_m']:.3f}m", flush=True)
            if abs(error_px) <= ALIGN_TOLERANCE_PX:
                break
            pulse = min(0.45, max(0.10, abs(error_px) / width * 1.1))
            turn_for(motors, left=error_px < 0, angular_speed=ALIGN_ANGULAR_SPEED, duration=pulse)
            stopped_pause(motors, 0.25)
        else:
            raise RuntimeError("could not centre target")

        approach_started = time.monotonic()
        last_distance = float(target["distance_m"])
        lost_count = 0
        approach_step = 0
        while last_distance > VISUAL_HANDOFF_M:
            if interrupted:
                raise KeyboardInterrupt
            if time.monotonic() - approach_started > MAX_APPROACH_S:
                raise RuntimeError("approach timeout")
            motors.forward(APPROACH_SPEED_M_S)
            try:
                time.sleep(APPROACH_PULSE_S)
            finally:
                motors.stop()
            stopped_pause(motors, 0.18)
            frame = capture_fresh(camera, discard=1)
            detections = detector.detect(frame, target_id)
            annotate_and_save(frame, detections, output_dir / f"approach_{approach_step:03d}.jpg", f"approach {approach_step}")
            approach_step += 1
            if not detections:
                lost_count += 1
                print(f"APPROACH target_lost count={lost_count} last_distance={last_distance:.3f}m", flush=True)
                if lost_count >= 2:
                    if last_distance <= 0.12:
                        break
                    raise RuntimeError("target lost before safe final handoff")
                continue
            lost_count = 0
            target = detections[0]
            measured = float(target["distance_m"])
            if measured > last_distance + 0.08:
                raise RuntimeError(f"distance jumped from {last_distance:.3f}m to {measured:.3f}m")
            last_distance = measured
            error_px = target["center_x"] - width // 2
            print(f"APPROACH step={approach_step} distance={last_distance:.3f}m error_px={error_px}", flush=True)
            if abs(error_px) > 55:
                pulse = min(0.25, max(0.08, abs(error_px) / width * 0.7))
                turn_for(motors, left=error_px < 0, angular_speed=0.18, duration=pulse)
                stopped_pause(motors, 0.2)

        remaining = max(0.0, last_distance - FINAL_TARGET_M)
        if remaining > MAX_FINAL_BLIND_M:
            raise RuntimeError(f"refusing blind final move of {remaining:.3f}m")
        if remaining > 0.002:
            final_speed = 0.02
            final_duration = remaining / final_speed
            print(f"FINAL dead_reckoning={remaining:.3f}m duration={final_duration:.2f}s", flush=True)
            motors.forward(final_speed)
            try:
                deadline = time.monotonic() + final_duration
                while True:
                    if interrupted:
                        raise KeyboardInterrupt
                    final_remaining = deadline - time.monotonic()
                    if final_remaining <= 0:
                        break
                    time.sleep(min(0.05, final_remaining))
            finally:
                motors.stop()
        stopped_pause(motors, 0.5)
        final_frame = capture_fresh(camera)
        final_detections = detector.detect(final_frame, target_id)
        annotate_and_save(final_frame, final_detections, output_dir / "final.jpg", "final stop target 0.05m")
        feedback = motors.get_feedback()
        print(f"RESULT reached target_id={target_id} estimated_camera_distance={FINAL_TARGET_M:.3f}m", flush=True)
        print(f"FINAL_FEEDBACK {feedback}", flush=True)
        return 0
    except KeyboardInterrupt:
        print("RESULT interrupted", flush=True)
        return 130
    except Exception as exc:
        print(f"RESULT aborted: {type(exc).__name__}: {exc}", flush=True)
        return 1
    finally:
        try:
            motors.stop()
        finally:
            motors.close()
        try:
            camera.stop()
        except Exception:
            pass
        camera.close()
        print("SAFE_STOP motors=0 camera=closed", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
