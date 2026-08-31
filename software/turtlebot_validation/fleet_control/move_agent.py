#!/usr/bin/env python3
"""Bounded turn/drive primitive. Refuses motion without --confirm-safe."""
from __future__ import annotations
import argparse, math, os, time
from typing import Any

# Faster than the earlier mapping calibration values while remaining below the
# base adapter's 0.10 m/s and 1.00 rad/s safety clamps.
LINEAR_SPEED_M_S = float(os.environ.get("MOVE_LINEAR_SPEED_M_S", "0.06"))
ANGULAR_SPEED_RAD_S = 0.35
TURN_TIME_SCALE = float(os.environ.get("MOVE_TURN_TIME_SCALE", "1.0"))

def make(backend: str, device: str | None, baudrate: int | None) -> Any:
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

def safe_stop(m: Any) -> Exception | None:
    """Attempt a zero command without skipping serial-port cleanup on failure."""
    try:
        m.stop()
    except Exception as exc:
        return exc
    return None

def main() -> int:
    p=argparse.ArgumentParser(); p.add_argument("--backend",choices=("dxl","rosserial"),required=True)
    p.add_argument("--device",help="serial device; backend default is used when omitted")
    p.add_argument("--baudrate",type=int,help="DYNAMIXEL baud rate")
    p.add_argument("--turn-deg",type=float,default=0.0); p.add_argument("--drive-m",type=float,default=0.0)
    p.add_argument("--confirm-safe",action="store_true"); a=p.parse_args()
    if not a.confirm_safe: raise SystemExit("REFUSED: --confirm-safe required")
    if abs(a.turn_deg)>180 or abs(a.drive_m)>1.2: raise SystemExit("REFUSED: motion bound exceeded")
    if not 0.01 <= LINEAR_SPEED_M_S <= 0.10: raise SystemExit("REFUSED: linear speed must be within 0.01..0.10 m/s")
    if not 0.25 <= TURN_TIME_SCALE <= 3.0: raise SystemExit("REFUSED: turn time scale must be within 0.25..3.0")
    speed, angular=LINEAR_SPEED_M_S, ANGULAR_SPEED_RAD_S; m=make(a.backend,a.device,a.baudrate)
    try:
        m.connect()
        if a.backend=="rosserial": m.arm()
        m.stop(); time.sleep(.35)
        if a.turn_deg:
            if a.backend=="dxl": (m.turn_left if a.turn_deg>0 else m.turn_right)(angular)
            else: m.set_velocity(0, angular if a.turn_deg>0 else -angular)
            try: time.sleep(math.radians(abs(a.turn_deg))/angular * TURN_TIME_SCALE)
            finally:
                stop_error = safe_stop(m)
            if stop_error is not None:
                raise RuntimeError(f"zero-speed confirmation failed after turn: {stop_error}")
            time.sleep(.25)
        if a.drive_m:
            if a.backend=="dxl": (m.forward if a.drive_m>0 else m.backward)(speed)
            else: m.set_velocity(speed if a.drive_m>0 else -speed,0)
            try: time.sleep(abs(a.drive_m)/speed)
            finally:
                stop_error = safe_stop(m)
            if stop_error is not None:
                raise RuntimeError(f"zero-speed confirmation failed after drive: {stop_error}")
            time.sleep(.35)
        print(f"RESULT turn={a.turn_deg:.2f} drive={a.drive_m:.3f}",flush=True); return 0
    finally:
        stop_error = safe_stop(m)
        m.close()
        if stop_error is not None:
            print(f"STOP_WARNING {stop_error}", flush=True)
        print("SAFE_STOP move_agent",flush=True)
if __name__=="__main__": raise SystemExit(main())
