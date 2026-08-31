#!/usr/bin/env python3
"""Safe terminal WASD control for the minimal TurtleBot project."""

from __future__ import annotations

import argparse
import select
import sys
import termios
import time
import tty

from motors import Motors


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--linear-speed",
        type=float,
        default=0.05,
        help="forward/backward speed in m/s (default: 0.05, max: 0.10)",
    )
    parser.add_argument(
        "--angular-speed",
        type=float,
        default=0.5,
        help="in-place turn speed in rad/s (default: 0.5, max: 1.0)",
    )
    parser.add_argument(
        "--deadman-timeout",
        type=float,
        default=0.35,
        help="stop after this many seconds without a motion key (default: 0.35)",
    )
    args = parser.parse_args()
    if not 0 < args.linear_speed <= Motors.MAX_LINEAR_SPEED:
        parser.error(
            f"--linear-speed must be > 0 and <= {Motors.MAX_LINEAR_SPEED}"
        )
    if not 0 < args.angular_speed <= Motors.MAX_ANGULAR_SPEED:
        parser.error(
            f"--angular-speed must be > 0 and <= {Motors.MAX_ANGULAR_SPEED}"
        )
    if not 0.1 <= args.deadman_timeout <= 1.0:
        parser.error("--deadman-timeout must be between 0.1 and 1.0 seconds")
    return args


def main() -> int:
    args = parse_args()
    if not sys.stdin.isatty():
        print("FAIL: teleop_wasd.py must run in an interactive terminal", file=sys.stderr)
        return 2

    motors = Motors()
    old_terminal = None
    motion_deadline = None
    last_action = None
    try:
        motors.connect()
        motors.stop()
        print(f"Connected and stopped: {motors.base_model}")
        print()
        print("  W  forward")
        print("  S  backward")
        print("  A  turn left in place")
        print("  D  turn right in place")
        print("SPACE or X  stop")
        print("  Q  stop and quit")
        print()
        print(
            "Dead-man enabled: motion stops automatically when key repeats stop."
        )
        print("Hold a motion key; keep the robot within reach.")

        old_terminal = termios.tcgetattr(sys.stdin.fileno())
        tty.setcbreak(sys.stdin.fileno())

        while True:
            readable, _, _ = select.select([sys.stdin], [], [], 0.05)
            now = time.monotonic()
            if readable:
                key = sys.stdin.read(1).lower()
                if key == "w":
                    motors.forward(args.linear_speed)
                    action = f"FORWARD {args.linear_speed:.2f} m/s"
                elif key == "s":
                    motors.backward(args.linear_speed)
                    action = f"BACKWARD {args.linear_speed:.2f} m/s"
                elif key == "a":
                    motors.turn_left(args.angular_speed)
                    action = f"TURN LEFT {args.angular_speed:.2f} rad/s"
                elif key == "d":
                    motors.turn_right(args.angular_speed)
                    action = f"TURN RIGHT {args.angular_speed:.2f} rad/s"
                elif key in (" ", "x"):
                    motors.stop()
                    motion_deadline = None
                    action = "STOP"
                elif key == "q":
                    print("\nQUIT")
                    break
                elif key == "\x03":
                    raise KeyboardInterrupt
                else:
                    continue

                if key in "wasd":
                    motion_deadline = now + args.deadman_timeout
                if action != last_action:
                    print(f"\r{action:<40}", end="", flush=True)
                    last_action = action

            if motion_deadline is not None and now >= motion_deadline:
                motors.stop()
                motion_deadline = None
                action = "STOP (dead-man timeout)"
                if action != last_action:
                    print(f"\r{action:<40}", end="", flush=True)
                    last_action = action
        return 0
    except KeyboardInterrupt:
        print("\nInterrupted")
        return 0
    except Exception as exc:
        print(f"\nFAIL: {exc}", file=sys.stderr)
        return 1
    finally:
        motors.stop()
        motors.close()
        if old_terminal is not None:
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, old_terminal)
        print("\nMotors stopped and serial port closed")


if __name__ == "__main__":
    raise SystemExit(main())
