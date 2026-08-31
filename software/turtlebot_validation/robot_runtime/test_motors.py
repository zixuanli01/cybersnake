#!/usr/bin/env python3
"""First-stage physical motor test: very low-speed forward for 0.4 seconds."""

from __future__ import annotations

import argparse
import sys
import time

from motors import Motors


VERY_LOW_SPEED_M_S = 0.03
TEST_DURATION_S = 0.4


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--confirm-safe",
        action="store_true",
        help="confirm drive wheels are lifted or the area is clear",
    )
    parser.add_argument("--speed", type=float, default=VERY_LOW_SPEED_M_S)
    parser.add_argument("--duration", type=float, default=TEST_DURATION_S)
    args = parser.parse_args()
    if not args.confirm_safe:
        print(
            "REFUSED: lift the drive wheels off the ground or clear the area, "
            "then rerun with --confirm-safe",
            file=sys.stderr,
        )
        return 2
    if not 0 < args.speed <= 0.05:
        parser.error("--speed must be greater than 0 and no more than 0.05 m/s")
    if not 0 < args.duration <= 1.0:
        parser.error("--duration must be greater than 0 and no more than 1.0 second")

    motors = Motors()
    try:
        motors.connect()
        print(f"Connected: {motors.device}; base: {motors.base_model}")
        motors.stop()
        # Give the first changing heartbeat time to establish host connection
        # inside OpenCR before the first non-zero velocity command.
        time.sleep(0.2)
        before = motors.get_feedback()
        print("Initial stop: PASS")
        print(f"Before: {before}")
        print(
            f"Moving forward at {args.speed:.2f} m/s "
            f"for {args.duration:.1f} s"
        )
        motors.forward(args.speed)
        time.sleep(args.duration / 2)
        during = motors.get_feedback()
        print(f"During: {during}")
        time.sleep(args.duration / 2)
        motors.stop()
        time.sleep(0.1)
        after = motors.get_feedback()
        print(f"After: {after}")
        print("Final stop: PASS")
        command_seen = abs(during["command_linear_m_s"] - args.speed) < 0.005
        position_changed = (
            during["position_left_raw"] != before["position_left_raw"]
            or during["position_right_raw"] != before["position_right_raw"]
            or after["position_left_raw"] != before["position_left_raw"]
            or after["position_right_raw"] != before["position_right_raw"]
        )
        velocity_seen = (
            during["velocity_left_raw"] != 0 or during["velocity_right_raw"] != 0
        )
        if not command_seen:
            raise RuntimeError("OpenCR did not echo the requested linear velocity")
        if not (position_changed or velocity_seen):
            raise RuntimeError(
                "OpenCR echoed the command, but wheel velocity and position did not change"
            )
        print("PASS")
        return 0
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    finally:
        motors.stop()
        motors.close()
        print("Motors stopped and serial port closed")


if __name__ == "__main__":
    raise SystemExit(main())
