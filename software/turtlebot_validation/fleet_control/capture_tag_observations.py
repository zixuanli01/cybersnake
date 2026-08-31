#!/usr/bin/env python3
"""Capture one frame and emit standard three-car Tag observations as JSON.

No motor API is imported.  Marker normal bearings are intentionally retained
raw; the sign convention is verified during the low-speed mapping calibration.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import cv2
import numpy as np


def detector_for(name: str):
    dictionary = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, name))
    if hasattr(cv2.aruco, "ArucoDetector"):
        return lambda image: cv2.aruco.ArucoDetector(dictionary, cv2.aruco.DetectorParameters()).detectMarkers(image)
    parameters = cv2.aruco.DetectorParameters_create()
    return lambda image: cv2.aruco.detectMarkers(image, dictionary, parameters=parameters)


def observe(frame: np.ndarray, cfg: dict[str, Any]) -> list[dict[str, Any]]:
    intr = cfg["intrinsics"]
    matrix = np.array([[intr["fx"], 0, intr["cx"]], [0, intr["fy"], intr["cy"]], [0, 0, 1]], dtype=np.float64)
    distortion = np.asarray(intr.get("dist_coeffs", [0, 0, 0, 0, 0]), dtype=np.float64).reshape(-1, 1)
    side = float(cfg["marker_size_m"]); half = side / 2
    object_points = np.array([[-half, half, 0], [half, half, 0], [half, -half, 0], [-half, -half, 0]], dtype=np.float32)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    # Improve tag contrast without altering the geometric corner coordinates.
    gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(gray)
    corners, ids, _ = detector_for(cfg["dictionary"])(gray)
    output: list[dict[str, Any]] = []
    if ids is None:
        return output
    allowed = {int(v) for v in cfg["allowed_ids"]}
    for corner, value in zip(corners, ids.reshape(-1)):
        marker_id = int(value)
        if marker_id not in allowed:
            continue
        points = corner.reshape(4, 2).astype(np.float32)
        ok, rvec, tvec = cv2.solvePnP(object_points, points, matrix, distortion, flags=cv2.SOLVEPNP_IPPE_SQUARE)
        if not ok or float(tvec[2, 0]) <= 0:
            continue
        rotation, _ = cv2.Rodrigues(rvec)
        normal = rotation[:, 2]
        x, z = float(tvec[0, 0]), float(tvec[2, 0])
        center = points.mean(axis=0)
        output.append({
            "id": marker_id,
            "range_m": round(float(np.hypot(x, z)), 4),
            "bearing_right_rad": round(float(np.arctan2(x, z)), 5),
            "marker_normal_right_rad": round(float(np.arctan2(normal[0], normal[2])), 5),
            "center_px": {"x": int(center[0]), "y": int(center[1])},
            "corners_px": points.astype(int).tolist(),
            "tvec_m": [round(x, 5), round(float(tvec[1, 0]), 5), round(z, 5)],
        })
    return sorted(output, key=lambda item: item["id"])


def frame_from_picamera(width: int, height: int) -> np.ndarray:
    from picamera2 import Picamera2
    camera = Picamera2()
    try:
        camera.configure(camera.create_video_configuration(main={"size": (width, height), "format": "RGB888"}, buffer_count=3))
        camera.start()
        return cv2.cvtColor(camera.capture_array("main"), cv2.COLOR_RGB2BGR)
    finally:
        try: camera.stop()
        except Exception: pass
        camera.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--camera", choices=("picamera", "raw10"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(); cfg = json.loads(args.config.read_text(encoding="utf-8"))
    width, height = int(cfg["width"]), int(cfg["height"])
    if args.camera == "picamera": frame = frame_from_picamera(width, height)
    else:
        from raw10_camera import Raw10Camera
        frame = Raw10Camera(width, height).capture()
    result = {"schema": 1, "car_id": int(cfg["car_id"]), "camera": args.camera, "detections": observe(frame, cfg)}
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__": raise SystemExit(main())
