#!/usr/bin/env python3
"""One-car scan agent used by the three-car coordinator.

This process owns one camera and one base only.  It requires --confirm-safe for
motion, takes two observations at each 30-degree stop, writes JSON, then
returns the scanner to its initial heading before exiting.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import time
from typing import Any

from capture_tag_observations import observe


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--backend", choices=("dxl", "rosserial"), required=True)
    p.add_argument("--device", help="serial device; backend default is used when omitted")
    p.add_argument("--baudrate", type=int, help="DYNAMIXEL baud rate")
    p.add_argument("--camera", choices=("picamera", "raw10"), required=True)
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--directions", type=int, default=12, help="number of observation stops, including the initial heading")
    p.add_argument("--step-degrees", type=float, default=30.0, help="turn angle between consecutive stops")
    p.add_argument("--photos-per-stop", type=int, default=2)
    p.add_argument("--leave-at-final-heading", action="store_true", help="do not return to the initial heading after the scan")
    p.add_argument("--clockwise", action="store_true", help="turn right/counter to the default left-turn scan direction")
    p.add_argument("--confirm-safe", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    return p.parse_args()


def load_motors(backend: str, device: str | None, baudrate: int | None):
    if backend == "dxl":
        from dxl_motors import Motors
        kwargs: dict[str, Any] = {}
        if device is not None:
            kwargs["device"] = device
        if baudrate is not None:
            kwargs["baudrate"] = baudrate
        return Motors(**kwargs)
    from rosserial_motors import RosserialMotors
    return RosserialMotors(port=device)


class CameraSession:
    def __init__(self, kind: str, cfg: dict[str, Any]) -> None:
        self.kind, self.camera = kind, None
        self.width, self.height = int(cfg["width"]), int(cfg["height"])
        if kind == "picamera":
            from picamera2 import Picamera2
            self.camera = Picamera2()
            self.camera.configure(self.camera.create_video_configuration(main={"size": (self.width, self.height), "format": "RGB888"}, buffer_count=4))
            self.camera.start(); time.sleep(2.0)
            # Discard initial auto-exposure frames.
            for _ in range(3): self.camera.capture_array("main")
        else:
            from raw10_camera import Raw10Camera
            self.camera = Raw10Camera(self.width, self.height)
    def capture(self):
        if self.kind == "picamera":
            import cv2
            return cv2.cvtColor(self.camera.capture_array("main"), cv2.COLOR_RGB2BGR)
        return self.camera.capture()
    def close(self) -> None:
        if self.kind == "picamera" and self.camera is not None:
            self.camera.stop(); self.camera.close()


def start_motors(motors: Any, backend: str) -> None:
    motors.connect()
    if backend == "rosserial": motors.arm()
    motors.stop(); time.sleep(.35)


def turn(motors: Any, backend: str, radians: float, speed: float, clockwise: bool) -> None:
    if backend == "dxl":
        (motors.turn_right if clockwise else motors.turn_left)(speed)
    else:
        motors.set_velocity(0.0, -speed if clockwise else speed)
    try: time.sleep(radians / speed)
    finally: motors.stop()


def main() -> int:
    args = parse_args()
    if not args.dry_run and not args.confirm_safe:
        raise SystemExit("REFUSED: --confirm-safe is required for a physical scan")
    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    if args.directions < 1 or args.photos_per_stop < 1 or args.step_degrees <= 0:
        raise SystemExit("REFUSED: directions/photos must be positive and step-degrees must be > 0")
    step = math.radians(args.step_degrees); turn_speed = .20
    directions, photos = args.directions, args.photos_per_stop
    records: list[dict[str, Any]] = []
    motors = None; camera = None
    try:
        camera = CameraSession(args.camera, cfg)
        frames_dir = args.output.with_suffix("").with_name(args.output.stem + "_frames")
        frames_dir.mkdir(parents=True, exist_ok=True)
        if not args.dry_run:
            motors = load_motors(args.backend, args.device, args.baudrate)
            start_motors(motors, args.backend)
        for direction in range(directions):
            if direction and not args.dry_run:
                turn(motors, args.backend, step, turn_speed, args.clockwise); time.sleep(.65)
            for photo in range(photos):
                frame = camera.capture(); detections = observe(frame, cfg)
                import cv2
                cv2.imwrite(str(frames_dir / f"d{direction:02d}_p{photo}.jpg"), frame)
                records.append({"direction_index": direction, "commanded_yaw_rad": round(direction * step, 6), "photo_index": photo, "detections": detections})
                args.output.write_text(json.dumps({"schema": 1, "scanner_car_id": int(cfg["car_id"]), "checkpoint": True, "records": records}, ensure_ascii=False, indent=2), encoding="utf-8")
                print(f"SCAN direction={direction} photo={photo} ids={[d['id'] for d in detections]}", flush=True)
                time.sleep(.25)
        # Return one final step only when the caller explicitly wants to restore heading.
        if not args.dry_run and not args.leave_at_final_heading and directions > 1:
            turn(motors, args.backend, step, turn_speed, args.clockwise); motors.stop(); time.sleep(.35)
        output = {"schema": 1, "timestamp": datetime.now(timezone.utc).isoformat(), "scanner_car_id": int(cfg["car_id"]), "step_degrees": args.step_degrees, "clockwise": args.clockwise, "restored_initial_heading": (not args.dry_run and not args.leave_at_final_heading), "records": records}
        args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
        return 0
    finally:
        if motors is not None:
            try: motors.stop()
            finally: motors.close()
        print("SAFE_STOP scan_agent", flush=True)
        if camera is not None: camera.close()


if __name__ == "__main__": raise SystemExit(main())
