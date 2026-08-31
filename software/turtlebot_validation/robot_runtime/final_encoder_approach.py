#!/usr/bin/env python3
"""One-off bounded encoder approach after the close marker leaves the image."""

from __future__ import annotations

import argparse
import math
import time

from motors import Motors


WHEEL_RADIUS_M = 0.033
ENCODER_TICKS_PER_REV = 4096
MAX_DISTANCE_M = 0.12
SPEED_M_S = 0.02
TIMEOUT_S = 10.0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--distance-m", type=float, required=True)
    parser.add_argument("--confirm-safe", action="store_true")
    args = parser.parse_args()
    if not args.confirm_safe:
        raise SystemExit("REFUSED: --confirm-safe is required")
    if not 0 < args.distance_m <= MAX_DISTANCE_M:
        raise SystemExit(f"distance must be in (0, {MAX_DISTANCE_M}] m")
    ticks_per_m = ENCODER_TICKS_PER_REV / (2.0 * math.pi * WHEEL_RADIUS_M)
    target_ticks = args.distance_m * ticks_per_m
    motors = Motors()
    try:
        motors.connect()
        motors.stop()
        time.sleep(0.3)
        start = motors.get_feedback()
        start_left = int(start["position_left_raw"])
        start_right = int(start["position_right_raw"])
        print(f"START distance={args.distance_m:.4f}m target_ticks={target_ticks:.0f} feedback={start}", flush=True)
        motors.forward(SPEED_M_S)
        deadline = time.monotonic() + TIMEOUT_S
        last_report = 0.0
        while True:
            if time.monotonic() >= deadline:
                raise RuntimeError("encoder approach timeout")
            time.sleep(0.05)
            feedback = motors.get_feedback()
            delta_left = abs(int(feedback["position_left_raw"]) - start_left)
            delta_right = abs(int(feedback["position_right_raw"]) - start_right)
            progress = (delta_left + delta_right) / 2.0
            now = time.monotonic()
            if now - last_report >= 0.5:
                print(f"PROGRESS ticks={progress:.0f}/{target_ticks:.0f} left={delta_left} right={delta_right}", flush=True)
                last_report = now
            if progress >= target_ticks:
                break
            if progress > 400 and min(delta_left, delta_right) < progress * 0.55:
                raise RuntimeError(f"wheel encoder mismatch: left={delta_left}, right={delta_right}")
        motors.stop()
        time.sleep(0.5)
        final = motors.get_feedback()
        if final["velocity_left_raw"] != 0 or final["velocity_right_raw"] != 0:
            raise RuntimeError(f"wheels did not stop: {final}")
        print(f"RESULT reached encoder distance={args.distance_m:.4f}m", flush=True)
        print(f"FINAL_FEEDBACK {final}", flush=True)
        return 0
    finally:
        motors.stop()
        motors.close()
        print("SAFE_STOP motors=0", flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
