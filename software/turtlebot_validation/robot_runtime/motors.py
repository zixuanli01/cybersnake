#!/usr/bin/env python3
"""Minimal, watchdog-backed TurtleBot3 OpenCR motor API.

The application-facing methods use SI units (m/s and rad/s). All DYNAMIXEL
control-table details remain private to this module.
"""

from __future__ import annotations

import atexit
import os
import struct
import threading
from contextlib import suppress

from dynamixel_sdk import COMM_SUCCESS, PacketHandler, PortHandler


class MotorError(RuntimeError):
    """Base class for motor-control failures."""


class MotorUnavailableError(MotorError):
    """OpenCR is present, but its wheel motors are not ready."""


class Motors:
    """Control TurtleBot3 wheel motion through the stock OpenCR firmware."""

    # Verified against ROBOTIS OpenCR turtlebot3_ros2 firmware and the attached
    # OpenCR hardware. DYNAMIXEL Protocol 2.0; controller model is 0x5000.
    _DEVICE = "/dev/ttyACM0"
    _BAUDRATE = 1_000_000
    _PROTOCOL_VERSION = 2.0
    _OPENCR_ID = 200
    _OPENCR_MODEL = 0x5000

    # Private OpenCR control-table items from ROBOTIS turtlebot3.cpp.
    _ADDR_MODEL_INFO = 2
    _ADDR_HEARTBEAT = 19
    _ADDR_PRESENT_VELOCITY_LEFT = 128
    _ADDR_PRESENT_VELOCITY_RIGHT = 132
    _ADDR_PRESENT_POSITION_LEFT = 136
    _ADDR_PRESENT_POSITION_RIGHT = 140
    _ADDR_MOTOR_CONNECTED = 148
    _ADDR_MOTOR_TORQUE = 149
    _ADDR_CMD_VELOCITY = 150
    _ADDR_CMD_ANGULAR_Z = 170

    # Host writes six little-endian int32 fields, scaled by 100:
    # linear x/y/z followed by angular x/y/z. OpenCR converts with * 0.01.
    _VELOCITY_FIELD_COUNT = 6
    _VELOCITY_SCALE = 100.0

    # OpenCR's firmware watchdog is 500 ms. Refresh well inside that window.
    _HEARTBEAT_INTERVAL_S = 0.10

    # Conservative application clamps, intentionally below Waffle limits.
    MAX_LINEAR_SPEED = 0.10
    MAX_ANGULAR_SPEED = 1.00

    def __init__(self, device: str | None = None, baudrate: int | None = None):
        self.device = device or os.environ.get("TURTLEBOT_OPENCR_DEVICE", self._DEVICE)
        self.baudrate = int(
            baudrate
            if baudrate is not None
            else os.environ.get("TURTLEBOT_OPENCR_BAUDRATE", self._BAUDRATE)
        )
        self.base_model: str | None = None
        self._port: PortHandler | None = None
        self._packet = PacketHandler(self._PROTOCOL_VERSION)
        self._io_lock = threading.RLock()
        self._heartbeat_stop = threading.Event()
        self._heartbeat_thread: threading.Thread | None = None
        self._heartbeat_value = 0
        self._heartbeat_error: Exception | None = None
        self._connected = False
        self._closed = False
        atexit.register(self._emergency_close)

    @property
    def connected(self) -> bool:
        return self._connected

    def _communication_error(self, comm_result: int, error: int) -> str:
        if comm_result != COMM_SUCCESS:
            return self._packet.getTxRxResult(comm_result)
        if error:
            return self._packet.getRxPacketError(error)
        return "unknown communication error"

    def _read_u8_locked(self, address: int) -> int:
        assert self._port is not None
        value, comm_result, error = self._packet.read1ByteTxRx(
            self._port, self._OPENCR_ID, address
        )
        if comm_result != COMM_SUCCESS or error:
            raise MotorError(self._communication_error(comm_result, error))
        return value

    def _read_u32_locked(self, address: int) -> int:
        assert self._port is not None
        value, comm_result, error = self._packet.read4ByteTxRx(
            self._port, self._OPENCR_ID, address
        )
        if comm_result != COMM_SUCCESS or error:
            raise MotorError(self._communication_error(comm_result, error))
        return value

    def _read_i32_locked(self, address: int) -> int:
        value = self._read_u32_locked(address)
        return value - (1 << 32) if value >= (1 << 31) else value

    def _write_u8_locked(self, address: int, value: int) -> None:
        assert self._port is not None
        comm_result, error = self._packet.write1ByteTxRx(
            self._port, self._OPENCR_ID, address, value & 0xFF
        )
        if comm_result != COMM_SUCCESS or error:
            raise MotorError(self._communication_error(comm_result, error))

    def _write_velocity_locked(self, linear_x: float, angular_z: float) -> None:
        assert self._port is not None
        raw_linear = int(round(linear_x * self._VELOCITY_SCALE))
        raw_angular = int(round(angular_z * self._VELOCITY_SCALE))
        payload = list(struct.pack("<6i", raw_linear, 0, 0, 0, 0, raw_angular))
        comm_result, error = self._packet.writeTxRx(
            self._port,
            self._OPENCR_ID,
            self._ADDR_CMD_VELOCITY,
            len(payload),
            payload,
        )
        if comm_result != COMM_SUCCESS or error:
            raise MotorError(self._communication_error(comm_result, error))

    def _heartbeat_loop(self) -> None:
        while not self._heartbeat_stop.wait(self._HEARTBEAT_INTERVAL_S):
            try:
                with self._io_lock:
                    if not self._connected or self._port is None:
                        return
                    self._heartbeat_value = (self._heartbeat_value + 1) & 0xFF
                    self._write_u8_locked(self._ADDR_HEARTBEAT, self._heartbeat_value)
            except Exception as exc:
                # OpenCR's unchanged-heartbeat watchdog independently clears the
                # command velocity within 500 ms if this loop stops succeeding.
                self._heartbeat_error = exc
                return

    def connect(self) -> None:
        """Open and verify OpenCR, then send an initial zero-speed command."""
        with self._io_lock:
            if self._connected:
                return
            self._closed = False
            port = PortHandler(self.device)
            self._port = port
            try:
                if not port.openPort():
                    raise MotorError(f"could not open {self.device}")
                if not port.setBaudRate(self.baudrate):
                    raise MotorError(f"could not set baudrate {self.baudrate}")
                model, comm_result, error = self._packet.ping(port, self._OPENCR_ID)
                if comm_result != COMM_SUCCESS or error:
                    raise MotorError(
                        "OpenCR PING failed: "
                        + self._communication_error(comm_result, error)
                    )
                if model != self._OPENCR_MODEL:
                    raise MotorError(
                        f"unexpected controller model 0x{model:04X}; expected OpenCR 0x5000"
                    )

                model_info = self._read_u32_locked(self._ADDR_MODEL_INFO)
                self.base_model = {
                    1: "Burger",
                    2: "Waffle / Waffle Pi",
                    3: "Waffle + OpenManipulator",
                }.get(model_info, f"unknown ({model_info})")
                motor_connected = self._read_u8_locked(self._ADDR_MOTOR_CONNECTED)
                torque_enabled = self._read_u8_locked(self._ADDR_MOTOR_TORQUE)
                if motor_connected != 1:
                    raise MotorUnavailableError(
                        "OpenCR reports motor_connected=0; turn on/check the base power "
                        "and wheel-motor bus before attempting motion"
                    )

                # Queue a zero command before enabling the base motor bus so
                # an old velocity command can never resume.  Address 149 is
                # the OpenCR wheel-base torque flag only; it is not an arm
                # power control.
                self._write_velocity_locked(0.0, 0.0)
                if torque_enabled != 1:
                    self._write_u8_locked(self._ADDR_MOTOR_TORQUE, 1)
                    torque_enabled = self._read_u8_locked(self._ADDR_MOTOR_TORQUE)
                if torque_enabled != 1:
                    raise MotorUnavailableError(
                        "OpenCR did not enable base motor torque; check base power and wheel-motor bus"
                    )

                self._heartbeat_stop.clear()
                self._heartbeat_error = None
                self._heartbeat_value = (self._heartbeat_value + 1) & 0xFF
                self._write_u8_locked(self._ADDR_HEARTBEAT, self._heartbeat_value)
                self._connected = True
                self._write_velocity_locked(0.0, 0.0)
                self._heartbeat_thread = threading.Thread(
                    target=self._heartbeat_loop,
                    name="opencr-heartbeat",
                    daemon=True,
                )
                self._heartbeat_thread.start()
            except Exception:
                with suppress(Exception):
                    port.closePort()
                self._port = None
                self._connected = False
                raise

    @staticmethod
    def _clamp(value: float, limit: float) -> float:
        value = float(value)
        return max(-limit, min(limit, value))

    def set_velocity(self, linear_x: float, angular_z: float) -> None:
        """Set linear m/s and angular rad/s after conservative clamping."""
        with self._io_lock:
            if not self._connected or self._port is None:
                raise MotorError("motors are not connected; call connect() first")
            if self._heartbeat_error is not None:
                raise MotorError(f"heartbeat failed: {self._heartbeat_error}")
            linear_x = self._clamp(linear_x, self.MAX_LINEAR_SPEED)
            angular_z = self._clamp(angular_z, self.MAX_ANGULAR_SPEED)
            self._write_velocity_locked(linear_x, angular_z)

    def forward(self, speed: float) -> None:
        self.set_velocity(abs(float(speed)), 0.0)

    def backward(self, speed: float) -> None:
        self.set_velocity(-abs(float(speed)), 0.0)

    def turn_left(self, speed: float) -> None:
        self.set_velocity(0.0, abs(float(speed)))

    def turn_right(self, speed: float) -> None:
        self.set_velocity(0.0, -abs(float(speed)))

    def stop(self) -> None:
        """Command zero linear and angular velocity. Safe to call repeatedly."""
        with self._io_lock:
            if not self._connected or self._port is None:
                return
            self._write_velocity_locked(0.0, 0.0)

    def get_feedback(self) -> dict[str, int | float]:
        """Return command echo and wheel feedback without exposing addresses."""
        with self._io_lock:
            if not self._connected or self._port is None:
                raise MotorError("motors are not connected; call connect() first")
            raw_linear = self._read_i32_locked(self._ADDR_CMD_VELOCITY)
            raw_angular = self._read_i32_locked(self._ADDR_CMD_ANGULAR_Z)
            return {
                "command_linear_m_s": raw_linear / self._VELOCITY_SCALE,
                "command_angular_rad_s": raw_angular / self._VELOCITY_SCALE,
                "velocity_left_raw": self._read_i32_locked(
                    self._ADDR_PRESENT_VELOCITY_LEFT
                ),
                "velocity_right_raw": self._read_i32_locked(
                    self._ADDR_PRESENT_VELOCITY_RIGHT
                ),
                "position_left_raw": self._read_i32_locked(
                    self._ADDR_PRESENT_POSITION_LEFT
                ),
                "position_right_raw": self._read_i32_locked(
                    self._ADDR_PRESENT_POSITION_RIGHT
                ),
            }

    def close(self) -> None:
        """Stop, end heartbeat, and close the serial port."""
        if self._closed:
            return
        with suppress(Exception):
            self.stop()
        self._heartbeat_stop.set()
        thread = self._heartbeat_thread
        if thread is not None and thread.is_alive():
            thread.join(timeout=0.5)
        with self._io_lock:
            if self._port is not None:
                with suppress(Exception):
                    if self._connected:
                        self._write_velocity_locked(0.0, 0.0)
                        # Return the wheel base to its firmware safe idle state.
                        self._write_u8_locked(self._ADDR_MOTOR_TORQUE, 0)
                with suppress(Exception):
                    self._port.closePort()
            self._port = None
            self._connected = False
            self._heartbeat_thread = None
            self._closed = True

    def _emergency_close(self) -> None:
        with suppress(Exception):
            self.close()

    def __enter__(self) -> "Motors":
        self.connect()
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()
