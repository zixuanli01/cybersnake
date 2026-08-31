#!/usr/bin/env python3
"""Interactive, base-only low-speed WASD teleop for a DYNAMIXEL OpenCR base."""
from __future__ import annotations

import argparse
import select
import sys
import termios
import time
import tty

from dxl_motors import Motors

LINEAR_SPEED = 0.05
ANGULAR_SPEED = 0.35


def read_key(timeout: float = 0.10) -> str | None:
    readable, _, _ = select.select([sys.stdin], [], [], timeout)
    if not readable:
        return None
    return sys.stdin.read(1).lower()


def turn_left_by_degrees(motors: Motors, degrees: float) -> None:
    """Perform one conservative, time-based in-place left turn and stop."""
    duration_s = abs(float(degrees)) * 3.141592653589793 / 180.0 / ANGULAR_SPEED
    print(f"Turning left {degrees:.0f} deg ({duration_s:.1f} s)", flush=True)
    try:
        motors.turn_left(ANGULAR_SPEED)
        time.sleep(duration_s)
    finally:
        motors.stop()
        print("STOP", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Low-speed DYNAMIXEL OpenCR teleop")
    parser.add_argument("--device", default="/dev/ttyACM0")
    parser.add_argument("--baudrate", type=int, default=1_000_000)
    args = parser.parse_args()
    old_settings = termios.tcgetattr(sys.stdin)
    motors = Motors(device=args.device, baudrate=args.baudrate)
    try:
        motors.connect()
        motors.stop()
        print("W=forward S=backward A=left D=right", flush=True)
        print("Z=left 180deg X=left 360deg C=left 90deg SPACE=stop Q=quit", flush=True)
        print(f"Low speed: {LINEAR_SPEED:.2f} m/s, {ANGULAR_SPEED:.2f} rad/s", flush=True)
        tty.setraw(sys.stdin.fileno())
        while True:
            key = read_key()
            if key is None:
                continue
            if key == "w":
                motors.forward(LINEAR_SPEED)
            elif key == "s":
                motors.backward(LINEAR_SPEED)
            elif key == "a":
                motors.turn_left(ANGULAR_SPEED)
            elif key == "d":
                motors.turn_right(ANGULAR_SPEED)
            elif key == "z":
                turn_left_by_degrees(motors, 180.0)
            elif key == "x":
                turn_left_by_degrees(motors, 360.0)
            elif key == "c":
                turn_left_by_degrees(motors, 90.0)
            elif key == " ":
                motors.stop()
            elif key in ("q", "\x03", "\x1b"):
                break
    finally:
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_settings)
        motors.close()
        print("SAFE_STOP", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
