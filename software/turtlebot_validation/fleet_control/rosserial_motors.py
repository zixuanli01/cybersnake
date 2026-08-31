"""Safety-oriented base-only adapter for Car 2's existing OpenCR ROS Serial firmware.

This is intentionally not a DYNAMIXEL client and has no arm topics or IDs.
It uses the same 115200-baud frame format as Car 2's existing teleop_key.py.
"""
from __future__ import annotations

import atexit
import glob
import os
import select
import struct
import termios
import threading
import time


class MotorError(RuntimeError):
    pass


class RosserialMotors:
    CMD_VEL_TOPIC = 100
    MOTOR_POWER_TOPIC = 102
    MAX_LINEAR_SPEED = 0.05
    MAX_ANGULAR_SPEED = 0.35
    REFRESH_S = 0.10

    def __init__(self, port: str | None = None) -> None:
        self.port = port
        self.fd: int | None = None
        self.armed = False
        self.linear = 0.0
        self.angular = 0.0
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._lock = threading.RLock()
        atexit.register(self.close)

    @staticmethod
    def _find_port() -> str:
        candidates = sorted(glob.glob("/dev/ttyACM*"), key=os.path.getmtime)
        if not candidates:
            raise MotorError("no /dev/ttyACM* device found")
        return candidates[-1]

    @staticmethod
    def _frame(topic_id: int, payload: bytes) -> bytes:
        length = struct.pack("<H", len(payload))
        length_checksum = 255 - (sum(length) % 256)
        topic = struct.pack("<H", int(topic_id))
        checksum = 255 - ((sum(topic) + sum(payload)) % 256)
        return b"\xff\xfe" + length + bytes([length_checksum]) + topic + payload + bytes([checksum])

    @staticmethod
    def _twist(linear_x: float, angular_z: float) -> bytes:
        return struct.pack("<6d", linear_x, 0.0, 0.0, 0.0, 0.0, angular_z)

    def _write(self, topic: int, payload: bytes) -> None:
        if self.fd is None:
            raise MotorError("base is not connected")
        os.write(self.fd, self._frame(topic, payload))

    def connect(self) -> None:
        """Open and negotiate only. This does not enable base motor power."""
        with self._lock:
            if self.fd is not None:
                return
            port = self.port or self._find_port()
            fd = os.open(port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
            attrs = termios.tcgetattr(fd)
            attrs[0] = termios.IGNPAR; attrs[1] = 0; attrs[2] = termios.B115200 | termios.CS8 | termios.CLOCAL | termios.CREAD; attrs[3] = 0
            attrs[6][termios.VMIN] = 0; attrs[6][termios.VTIME] = 0
            termios.tcflush(fd, termios.TCIFLUSH)
            termios.tcsetattr(fd, termios.TCSANOW, attrs)
            self.fd = fd
            # Standard ROS Serial negotiation. It carries no velocity or power command.
            os.write(fd, b"\xff\xfe\x00\x00\xff\x00\x00\xff")
            # The installed OpenCR ROS-Serial firmware needs roughly 1.2 s to
            # finish topic negotiation.  Sending power/cmd_vel earlier is
            # silently ignored even though os.write() succeeds.
            time.sleep(1.2)
            self._drain()

    def arm(self) -> None:
        """Enable only the mobile-base power, command zero velocity, then start refresh."""
        with self._lock:
            self.connect()
            # Match the known-working local teleop's power-on sequence.
            for _ in range(4):
                self._write(self.MOTOR_POWER_TOPIC, b"\x01")
                time.sleep(0.15)
            time.sleep(0.8)
            self._drain()
            self.linear = self.angular = 0.0
            self._write(self.CMD_VEL_TOPIC, self._twist(0.0, 0.0))
            self.armed = True
            self._stop.clear()
            self._thread = threading.Thread(target=self._watchdog, daemon=True, name="car2-rosserial-watchdog")
            self._thread.start()

    def _watchdog(self) -> None:
        while not self._stop.wait(self.REFRESH_S):
            try:
                with self._lock:
                    if not self.armed:
                        return
                    self._write(self.CMD_VEL_TOPIC, self._twist(self.linear, self.angular))
                    self._drain()
            except OSError:
                self.linear = self.angular = 0.0
                return

    def _drain(self) -> None:
        if self.fd is None:
            return
        while select.select([self.fd], [], [], 0)[0]:
            try:
                if not os.read(self.fd, 4096):
                    return
            except BlockingIOError:
                return

    def set_velocity(self, linear_x: float, angular_z: float) -> None:
        with self._lock:
            if not self.armed:
                raise MotorError("base is not armed")
            self.linear = max(-self.MAX_LINEAR_SPEED, min(self.MAX_LINEAR_SPEED, float(linear_x)))
            self.angular = max(-self.MAX_ANGULAR_SPEED, min(self.MAX_ANGULAR_SPEED, float(angular_z)))
            self._write(self.CMD_VEL_TOPIC, self._twist(self.linear, self.angular))

    def stop(self) -> None:
        with self._lock:
            self.linear = self.angular = 0.0
            if self.fd is not None and self.armed:
                self._write(self.CMD_VEL_TOPIC, self._twist(0.0, 0.0))

    def close(self) -> None:
        with self._lock:
            self._stop.set()
            if self.fd is not None:
                try:
                    self.stop()
                    time.sleep(0.10)
                    if self.armed:
                        for _ in range(3):
                            self._write(self.MOTOR_POWER_TOPIC, b"\x00")
                            time.sleep(0.05)
                except OSError:
                    pass
                finally:
                    os.close(self.fd)
            self.fd = None; self.armed = False; self._thread = None

    def __enter__(self) -> "RosserialMotors":
        self.connect(); return self

    def __exit__(self, *_args: object) -> None:
        self.close()
