"""IMX219 still-frame camera for Car 1's legacy Unicam V4L2 pipeline."""
from __future__ import annotations

from pathlib import Path
import os
import subprocess
import tempfile

import cv2
import numpy as np


class Raw10Camera:
    """Capture a full IMX219 RAW10 frame, demosaic it, then downsample to BGR."""

    SENSOR_WIDTH = 3280
    SENSOR_HEIGHT = 2464

    def __init__(self, width: int = 640, height: int = 480, device: str = "/dev/video0") -> None:
        self.width, self.height = int(width), int(height)
        self.device = str(device)

    def capture(self) -> np.ndarray:
        fd, raw_name = tempfile.mkstemp(prefix="car1_imx219_", suffix=".raw")
        os.close(fd)
        raw_path = Path(raw_name)
        try:
            result = subprocess.run(
                [
                    "v4l2-ctl", f"--device={self.device}",
                    "--set-fmt-video=width=3280,height=2464,pixelformat=RG10",
                    "--stream-mmap=1", "--stream-count=1", f"--stream-to={raw_path}",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                timeout=18,
                check=False,
            )
            expected = self.SENSOR_WIDTH * self.SENSOR_HEIGHT * 2
            if result.returncode or raw_path.stat().st_size != expected:
                raise RuntimeError(f"V4L2 capture failed: {result.stderr.strip()}")
            raw = np.fromfile(raw_path, dtype="<u2").reshape(self.SENSOR_HEIGHT, self.SENSOR_WIDTH)
            bgr = cv2.cvtColor((raw >> 2).astype(np.uint8), cv2.COLOR_BayerRG2BGR)
            bgr = cv2.resize(bgr, (self.width, self.height), interpolation=cv2.INTER_AREA)
            # The legacy driver exposes no automatic exposure controls. Normalize
            # each still frame before ArUco thresholding in a dim workspace.
            return cv2.normalize(bgr, None, 0, 255, cv2.NORM_MINMAX)
        finally:
            raw_path.unlink(missing_ok=True)
