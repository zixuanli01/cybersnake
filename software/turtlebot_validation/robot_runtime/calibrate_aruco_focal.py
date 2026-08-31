#!/usr/bin/env python3
"""Calibrate focal length from one fronto-parallel ArUco marker at a known distance."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import statistics
import time

import cv2
import numpy as np
from picamera2 import Picamera2


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--known-distance-m", type=float, required=True, help="Measured camera-to-marker distance in metres")
    parser.add_argument("--marker-id", type=int, default=1)
    parser.add_argument("--samples", type=int, default=50)
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("aruco_config.json"))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.known_distance_m <= 0 or args.samples < 10:
        raise SystemExit("known distance must be positive and samples must be at least 10")
    config_path = args.config.expanduser().resolve()
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if args.marker_id not in {int(value) for value in config["allowed_ids"]}:
        raise SystemExit(f"marker ID {args.marker_id} is not in allowed_ids")
    dictionary = cv2.aruco.getPredefinedDictionary(getattr(cv2.aruco, config["dictionary"]))
    detector = cv2.aruco.ArucoDetector(dictionary, cv2.aruco.DetectorParameters())
    camera_cfg = config["camera"]
    width, height = int(camera_cfg["width"]), int(camera_cfg["height"])
    camera = Picamera2()
    camera.configure(camera.create_video_configuration(
        main={"size": (width, height), "format": "RGB888"},
        raw={"size": (int(camera_cfg["sensor_width"]), int(camera_cfg["sensor_height"]))},
        controls={"FrameRate": float(camera_cfg["fps"])},
        buffer_count=4,
    ))
    samples: list[float] = []
    camera.start()
    time.sleep(1.0)
    print(f"Hold ID {args.marker_id} centred, flat to the camera, exactly {args.known_distance_m:.3f} m away.")
    try:
        deadline = time.monotonic() + 90.0
        while len(samples) < args.samples and time.monotonic() < deadline:
            frame = camera.capture_array("main")
            corners, ids, _ = detector.detectMarkers(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
            if ids is None:
                continue
            for marker_corners, marker_id in zip(corners, ids.reshape(-1)):
                if int(marker_id) != args.marker_id:
                    continue
                points = marker_corners.reshape(4, 2)
                center = points.mean(axis=0)
                sides = [float(np.linalg.norm(points[(i + 1) % 4] - points[i])) for i in range(4)]
                # Reject strong perspective views and markers far from the optical centre.
                if max(sides) / min(sides) > 1.12:
                    continue
                if abs(center[0] - width / 2) > width * 0.18 or abs(center[1] - height / 2) > height * 0.18:
                    continue
                samples.append(statistics.fmean(sides))
                print(f"sample {len(samples)}/{args.samples}", end="\r", flush=True)
                break
    finally:
        camera.stop()
        camera.close()
    if len(samples) < args.samples:
        raise SystemExit(f"Only collected {len(samples)} valid samples; no calibration file written")
    median_pixels = statistics.median(samples)
    focal_pixels = median_pixels * args.known_distance_m / float(config["marker_size_m"])
    result = {
        "source": f"single_marker_id_{args.marker_id}_known_distance_{args.known_distance_m:.4f}m",
        "image_width": width,
        "image_height": height,
        "camera_matrix": [[focal_pixels, 0.0, width / 2], [0.0, focal_pixels, height / 2], [0.0, 0.0, 1.0]],
        "dist_coeffs": [0.0, 0.0, 0.0, 0.0, 0.0],
        "marker_size_m": float(config["marker_size_m"]),
        "samples": len(samples),
        "median_marker_side_pixels": median_pixels,
        "note": "Single-distance focal calibration; use a multi-view calibration board for lens distortion calibration.",
    }
    output = config_path.parent / config["calibration_file"]
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"\nSaved {output}; focal length = {focal_pixels:.2f} px")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
