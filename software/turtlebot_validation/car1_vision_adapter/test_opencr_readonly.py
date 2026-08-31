#!/usr/bin/env python3
"""Read-only OpenCR communication check: Protocol 2.0 PING only, no writes."""
from __future__ import annotations

import sys
import argparse
from dynamixel_sdk import COMM_SUCCESS, PacketHandler, PortHandler

DEVICE = "/dev/ttyACM0"
BAUD = 1_000_000
CONTROLLER_ID = 200

def main() -> int:
    parser = argparse.ArgumentParser(description="Protocol 2.0 OpenCR PING only")
    parser.add_argument("--device", default=DEVICE)
    parser.add_argument("--baud", type=int, default=BAUD)
    parser.add_argument("--controller-id", type=int, default=CONTROLLER_ID)
    args = parser.parse_args()
    print("OpenCR read-only check")
    print(f"Device: {args.device}\nBaudrate: {args.baud}\nProtocol: 2.0\nController ID: {args.controller_id}")
    print("Operation: PING only (no writes)")
    port = PortHandler(args.device)
    packet = PacketHandler(2.0)
    if not port.openPort():
        print("FAIL: could not open serial port")
        return 2
    try:
        if not port.setBaudRate(args.baud):
            print("FAIL: could not set baudrate")
            return 3
        model, comm, error = packet.ping(port, args.controller_id)
        if comm != COMM_SUCCESS:
            print(f"FAIL: PING failed: {packet.getTxRxResult(comm)}")
            return 4
        if error:
            print(f"FAIL: OpenCR reported error: {packet.getRxPacketError(error)}")
            return 5
        print(f"PASS: OpenCR responded, model=0x{model:04X}")
        return 0
    finally:
        port.closePort()
        print("Serial port closed")

if __name__ == "__main__":
    raise SystemExit(main())
