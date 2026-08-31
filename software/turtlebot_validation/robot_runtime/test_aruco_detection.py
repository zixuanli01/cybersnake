#!/usr/bin/env python3
"""Offline smoke test for the configured ArUco dictionary and pose solver."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np


def main() -> int:
    base = Path(__file__).resolve().parent
    config = json.loads((base / "aruco_config.example.json").read_text(encoding="utf-8"))
    dictionary = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, config["dictionary"]))
    marker = cv2.aruco.generateImageMarker(dictionary, 1, 200)
    image = np.full((480, 640), 255, dtype=np.uint8)
    image[140:340, 220:420] = marker
    detector = cv2.aruco.ArucoDetector(dictionary, cv2.aruco.DetectorParameters())
    corners, ids, _ = detector.detectMarkers(image)
    assert ids is not None and ids.reshape(-1).tolist() == [1], ids

    fallback = config["fallback_intrinsics"]
    matrix = np.array(
        [[fallback["fx"], 0.0, fallback["cx"]], [0.0, fallback["fy"], fallback["cy"]], [0.0, 0.0, 1.0]],
        dtype=np.float64,
    )
    size = float(config["marker_size_m"])
    half = size / 2.0
    object_points = np.array(
        [[-half, half, 0.0], [half, half, 0.0], [half, -half, 0.0], [-half, -half, 0.0]],
        dtype=np.float32,
    )
    ok, _rvec, tvec = cv2.solvePnP(
        object_points,
        corners[0].reshape(4, 2).astype(np.float32),
        matrix,
        np.zeros((5, 1)),
        flags=cv2.SOLVEPNP_IPPE_SQUARE,
    )
    assert ok
    distance = float(np.linalg.norm(tvec))
    assert 0.13 < distance < 0.20, distance
    print(f"PASS: detected ID 1, synthetic distance={distance:.4f} m")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
