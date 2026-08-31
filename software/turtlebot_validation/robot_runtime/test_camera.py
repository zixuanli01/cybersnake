#!/usr/bin/env python3
"""End-to-end headless camera test."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from camera import Camera


def main() -> int:
    camera = None
    output = Path(__file__).with_name("camera_python_test.jpg")
    try:
        camera = Camera(width=640, height=480)
        camera.start()
        print("Camera started")
        frame = camera.get_frame()
        print(f"Frame shape: {frame.shape}")
        print(f"Frame dtype: {frame.dtype}")
        if frame.shape != (480, 640, 3):
            raise RuntimeError(f"unexpected frame shape: {frame.shape}")
        if frame.dtype != np.uint8:
            raise RuntimeError(f"unexpected frame dtype: {frame.dtype}")
        saved = camera.capture(output)
        if not saved.is_file() or saved.stat().st_size == 0:
            raise RuntimeError(f"saved image is missing or empty: {saved}")
        print(f"Saved: {saved}")
        print(f"Saved bytes: {saved.stat().st_size}")
        print("PASS")
        return 0
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    finally:
        if camera is not None:
            camera.close()
        print("Camera stopped")


if __name__ == "__main__":
    raise SystemExit(main())
