#!/usr/bin/env python3
"""Minimal headless camera API for the Raspberry Pi IMX219."""

from __future__ import annotations

from pathlib import Path
from threading import RLock
from typing import Any

import numpy as np

try:
    from picamera2 import Picamera2
except ImportError as exc:  # pragma: no cover - exercised on systems without Picamera2
    raise RuntimeError(
        "Picamera2 is unavailable. Install the Debian package python3-picamera2 "
        "and create the venv with --system-site-packages."
    ) from exc


class Camera:
    """Capture OpenCV-ready BGR NumPy frames without a GUI."""

    def __init__(self, width: int = 640, height: int = 480):
        if width <= 0 or height <= 0:
            raise ValueError("width and height must be positive")
        self.width = int(width)
        self.height = int(height)
        self._lock = RLock()
        self._started = False
        try:
            self._camera = Picamera2()
            # Picamera2's RGB888 memory layout is B, G, R, which is the channel
            # order expected by OpenCV. See the official Picamera2 manual.
            config = self._camera.create_video_configuration(
                main={"size": (self.width, self.height), "format": "RGB888"},
                buffer_count=4,
            )
            self._camera.configure(config)
        except Exception as exc:
            try:
                self._camera.close()
            except Exception:
                pass
            raise RuntimeError(f"failed to initialize camera: {exc}") from exc

    @property
    def started(self) -> bool:
        return self._started

    def start(self) -> None:
        """Start streaming. Repeated calls are safe."""
        with self._lock:
            if self._started:
                return
            try:
                self._camera.start()
            except Exception as exc:
                raise RuntimeError(f"failed to start camera: {exc}") from exc
            self._started = True

    def get_frame(self) -> np.ndarray:
        """Return one uint8 BGR frame shaped ``(height, width, 3)``."""
        with self._lock:
            if not self._started:
                raise RuntimeError("camera is not started; call start() first")
            try:
                frame = self._camera.capture_array("main")
            except Exception as exc:
                raise RuntimeError(f"failed to capture frame: {exc}") from exc
        if not isinstance(frame, np.ndarray) or frame.ndim != 3 or frame.shape[2] != 3:
            raise RuntimeError(f"unexpected camera frame shape: {getattr(frame, 'shape', None)}")
        return frame

    def capture(self, path: str | Path) -> Path:
        """Capture a still image to *path* and return the resolved path."""
        output = Path(path).expanduser()
        output.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            if not self._started:
                raise RuntimeError("camera is not started; call start() first")
            try:
                self._camera.capture_file(str(output), name="main")
            except Exception as exc:
                raise RuntimeError(f"failed to save image to {output}: {exc}") from exc
        return output.resolve()

    def stop(self) -> None:
        """Stop streaming. Repeated calls are safe."""
        with self._lock:
            if not self._started:
                return
            try:
                self._camera.stop()
            finally:
                self._started = False

    def close(self) -> None:
        """Stop streaming and release the camera device."""
        with self._lock:
            self.stop()
            self._camera.close()

    def __enter__(self) -> "Camera":
        self.start()
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        self.close()

