#!/usr/bin/env python3
"""One bounded in-place turn for a single fleet vehicle.

Used only for Tag reveal/recovery.  It starts at zero velocity and always
returns to zero velocity before the process exits; it does not use a camera.
"""
from __future__ import annotations

import argparse
import math
import time
from typing import Any


def motors_for(backend: str, device: str | None, baudrate: int | None) -> Any:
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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--backend", choices=("dxl", "rosserial"), required=True)
    parser.add_argument("--device", help="serial device; backend default is used when omitted")
    parser.add_argument("--baudrate", type=int, help="DYNAMIXEL baud rate")
    parser.add_argument("--degrees", type=float, required=True, help="positive is left, negative right; maximum 90")
    parser.add_argument("--confirm-safe", action="store_true")
    args = parser.parse_args()
    if not args.confirm_safe: raise SystemExit("REFUSED: --confirm-safe is required")
    if not 0 < abs(args.degrees) <= 90: raise SystemExit("REFUSED: turn must be within (-90,0) or (0,90] degrees")
    speed = .20
    motors = motors_for(args.backend, args.device, args.baudrate)
    try:
        motors.connect()
        if args.backend == "rosserial": motors.arm()
        motors.stop(); time.sleep(.35)
        if args.backend == "dxl": (motors.turn_left if args.degrees > 0 else motors.turn_right)(speed)
        else: motors.set_velocity(0.0, speed if args.degrees > 0 else -speed)
        try: time.sleep(math.radians(abs(args.degrees)) / speed)
        finally: motors.stop()
        time.sleep(.45)
        print(f"RESULT turn_degrees={args.degrees:.1f} stopped", flush=True)
        return 0
    finally:
        try: motors.stop()
        finally: motors.close()
        print("SAFE_STOP turn_agent", flush=True)


if __name__ == "__main__": raise SystemExit(main())
