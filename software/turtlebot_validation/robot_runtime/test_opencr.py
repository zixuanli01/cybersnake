#!/usr/bin/env python3
"""Read-only identification test for TurtleBot3 OpenCR firmware.

This script sends only DYNAMIXEL Protocol 2.0 PING and READ instructions.
It never writes a control-table item and cannot command wheel movement.

Control-table source:
https://github.com/ROBOTIS-GIT/OpenCR/blob/master/arduino/opencr_arduino/
opencr/libraries/turtlebot3_ros2/src/turtlebot3/turtlebot3.cpp
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass

from dynamixel_sdk import COMM_SUCCESS, PacketHandler, PortHandler
from dynamixel_sdk.protocol2_packet_handler import (
    INST_PING,
    PKT_ID,
    PKT_INSTRUCTION,
    PKT_LENGTH_H,
    PKT_LENGTH_L,
    PKT_PARAMETER0,
)


DEFAULT_DEVICE = "/dev/ttyACM0"
DEFAULT_BAUDRATE = 1_000_000
PROTOCOL_VERSION = 2.0
OPENCR_ID = 200
OPENCR_MODEL_NUMBER = 0x5000


@dataclass(frozen=True)
class Item:
    name: str
    address: int
    length: int
    signed: bool = False


READ_ONLY_ITEMS = (
    Item("model_information", 2, 4),
    Item("millis", 10, 4),
    Item("ros2_connected", 15, 1),
    Item("device_status", 18, 1, signed=True),
    Item("heartbeat", 19, 1),
    Item("battery_voltage_x100", 42, 4),
    Item("present_current_left", 120, 4, signed=True),
    Item("present_current_right", 124, 4, signed=True),
    Item("present_velocity_left", 128, 4, signed=True),
    Item("present_velocity_right", 132, 4, signed=True),
    Item("present_position_left", 136, 4, signed=True),
    Item("present_position_right", 140, 4, signed=True),
    Item("motor_connected", 148, 1),
    Item("motor_torque_enabled", 149, 1),
)

BASE_MODELS = {
    1: "Burger",
    2: "Waffle / Waffle Pi",
    3: "Waffle + OpenManipulator",
}


def _describe_error(packet_handler: PacketHandler, comm_result: int, error: int) -> str:
    if comm_result != COMM_SUCCESS:
        return packet_handler.getTxRxResult(comm_result)
    if error:
        return packet_handler.getRxPacketError(error)
    return "unknown error"


def _read_item(port_handler: PortHandler, packet_handler: PacketHandler, item: Item) -> int:
    readers = {
        1: packet_handler.read1ByteTxRx,
        2: packet_handler.read2ByteTxRx,
        4: packet_handler.read4ByteTxRx,
    }
    value, comm_result, error = readers[item.length](
        port_handler, OPENCR_ID, item.address
    )
    if comm_result != COMM_SUCCESS or error:
        raise RuntimeError(
            f"READ {item.name} failed: "
            f"{_describe_error(packet_handler, comm_result, error)}"
        )
    if item.signed and value >= 1 << (8 * item.length - 1):
        value -= 1 << (8 * item.length)
    return value


def _ping_details(
    port_handler: PortHandler, packet_handler: PacketHandler
) -> tuple[int, int, int, int]:
    """Run the SDK's Protocol 2.0 PING while retaining firmware byte."""
    txpacket = [0] * 10
    txpacket[PKT_ID] = OPENCR_ID
    txpacket[PKT_LENGTH_L] = 3
    txpacket[PKT_LENGTH_H] = 0
    txpacket[PKT_INSTRUCTION] = INST_PING
    rxpacket, comm_result, error = packet_handler.txRxPacket(port_handler, txpacket)
    if comm_result != COMM_SUCCESS or error:
        return 0, 0, comm_result, error
    model_number = rxpacket[PKT_PARAMETER0 + 1] | (
        rxpacket[PKT_PARAMETER0 + 2] << 8
    )
    firmware_version = rxpacket[PKT_PARAMETER0 + 3]
    return model_number, firmware_version, comm_result, error


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default=DEFAULT_DEVICE)
    parser.add_argument("--baudrate", type=int, default=DEFAULT_BAUDRATE)
    args = parser.parse_args()

    print("OpenCR read-only test")
    print(f"Device: {args.device}")
    print(f"Baudrate: {args.baudrate}")
    print(f"Protocol: {PROTOCOL_VERSION}")
    print(f"Controller ID: {OPENCR_ID}")
    print("Operations: PING and READ only (no writes)")

    port_handler = PortHandler(args.device)
    packet_handler = PacketHandler(PROTOCOL_VERSION)
    try:
        if not port_handler.openPort():
            raise RuntimeError(f"could not open {args.device}")
        if not port_handler.setBaudRate(args.baudrate):
            raise RuntimeError(f"could not set baudrate {args.baudrate}")

        model_number, firmware_version, comm_result, error = _ping_details(
            port_handler, packet_handler
        )
        if comm_result != COMM_SUCCESS or error:
            raise RuntimeError(
                "PING failed: "
                + _describe_error(packet_handler, comm_result, error)
            )
        print(f"PING: PASS")
        print(f"Controller model number: {model_number} (0x{model_number:04X})")
        print(
            "Controller model match: "
            + ("TurtleBot3 OpenCR" if model_number == OPENCR_MODEL_NUMBER else "UNKNOWN")
        )

        print(f"Firmware version: {firmware_version}")

        values = {item.name: _read_item(port_handler, packet_handler, item) for item in READ_ONLY_ITEMS}
        for name, value in values.items():
            print(f"{name}: {value}")
        base_model = BASE_MODELS.get(values["model_information"], "Unknown")
        print(f"Detected base model: {base_model}")
        print("PASS: OpenCR responded to official read-only protocol")
        return 0
    except Exception as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    finally:
        port_handler.closePort()
        print("Serial port closed")


if __name__ == "__main__":
    raise SystemExit(main())
