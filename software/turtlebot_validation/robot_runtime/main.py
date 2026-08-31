#!/usr/bin/env python3
"""Run camera and motor controller together; default motor command is stop."""

from __future__ import annotations

import argparse
import sys
import time

from camera import Camera
from motors import Motors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--frames",
        type=int,
        default=0,
        help="exit after N frames; 0 means run until Ctrl+C",
    )
    args = parser.parse_args()
    if args.frames < 0:
        parser.error("--frames must be non-negative")

    camera = None
    motors = Motors()
    count = 0
    started_at = time.monotonic()
    try:
        motors.connect()
        motors.stop()
        print(f"Motors connected and stopped: {motors.base_model}")
        camera = Camera(width=640, height=480)
        camera.start()
        print("Camera started")
        while args.frames == 0 or count < args.frames:
            frame = camera.get_frame()
            count += 1
            elapsed = max(time.monotonic() - started_at, 1e-9)
            if count == 1 or count % 30 == 0:
                print(f"Frame {count}: shape={frame.shape}, average_fps={count / elapsed:.1f}")
        print(f"PASS: captured {count} frames while motors remained stopped")
        return 0
    except KeyboardInterrupt:
        print("Interrupted by user")
        return 0
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    finally:
        if camera is not None:
            camera.close()
        motors.stop()
        motors.close()
        print("Camera stopped; motors stopped; serial port closed")


if __name__ == "__main__":
    raise SystemExit(main())

