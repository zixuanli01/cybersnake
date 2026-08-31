#!/usr/bin/env python3
"""Convert a stationary scanner's Tag observations into vehicle-center estimates.

Coordinate system: origin is scanner vehicle center at scan start, +X is its
initial camera-forward direction, +Y is its initial left direction.  The
scanner must rotate in place.  A Tag is mounted 0.15 m behind each target
vehicle center and faces rearward.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path


def wrap(angle: float) -> float:
    return (angle + math.pi) % (2 * math.pi) - math.pi


def mean_angle(values: list[float]) -> float:
    return math.atan2(sum(math.sin(v) for v in values), sum(math.cos(v) for v in values))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("scan", type=Path)
    ap.add_argument("--camera-forward-m", type=float, default=0.15)
    ap.add_argument("--rear-tag-from-center-m", type=float, default=0.15)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    scan = json.loads(args.scan.read_text(encoding="utf-8"))
    clockwise = bool(scan.get("clockwise", False))
    groups: dict[int, list[dict]] = defaultdict(list)

    for record in scan["records"]:
        yaw = float(record["commanded_yaw_rad"])
        scanner_heading = -yaw if clockwise else yaw
        forward = (math.cos(scanner_heading), math.sin(scanner_heading))
        right = (math.sin(scanner_heading), -math.cos(scanner_heading))
        camera = (args.camera_forward_m * forward[0], args.camera_forward_m * forward[1])
        for det in record["detections"]:
            x_right, _y_down, z_forward = (float(v) for v in det["tvec_m"])
            tag = (camera[0] + z_forward * forward[0] + x_right * right[0],
                   camera[1] + z_forward * forward[1] + x_right * right[1])
            # solvePnP plane normal points from the marker toward the observing
            # camera.  Since the marker is rear-facing, vehicle forward is the
            # opposite direction from that normal.
            normal = wrap(scanner_heading + float(det["marker_normal_right_rad"]))
            target_heading = wrap(normal + math.pi)
            center = (tag[0] + args.rear_tag_from_center_m * math.cos(target_heading),
                      tag[1] + args.rear_tag_from_center_m * math.sin(target_heading))
            groups[int(det["id"])].append({
                "stop_index": int(record["direction_index"]),
                "scanner_heading_deg": round(math.degrees(scanner_heading), 2),
                "tag_position_m": [round(tag[0], 4), round(tag[1], 4)],
                "vehicle_center_m": [round(center[0], 4), round(center[1], 4)],
                "vehicle_heading_deg": round(math.degrees(target_heading), 2),
                "range_m": det["range_m"],
            })

    scanner_id = scan.get("scanner_car_id", "unknown")
    vehicles = []
    for marker_id, obs in sorted(groups.items()):
        centers = [item["vehicle_center_m"] for item in obs]
        headings = [math.radians(item["vehicle_heading_deg"]) for item in obs]
        cx = sum(x for x, _ in centers) / len(centers)
        cy = sum(y for _, y in centers) / len(centers)
        rms = math.sqrt(sum((x-cx)**2 + (y-cy)**2 for x, y in centers) / len(centers))
        heading = mean_angle(headings)
        vehicles.append({
            "tag_id": marker_id,
            "observation_count": len(obs),
            "estimated_center_relative_to_scanner_start_m": [round(cx, 4), round(cy, 4)],
            "center_spread_rms_m": round(rms, 4),
            "estimated_heading_relative_to_car3_start_deg": round(math.degrees(heading), 1),
            "observations": obs,
        })

    result = {
        "schema": 1,
        "scanner_car_id": scanner_id,
        "coordinate_frame": {"origin": f"Car {scanner_id} vehicle center at scan start", "x": "scanner initial camera forward", "y": "scanner initial left"},
        "scan_clockwise": clockwise,
        "assumptions_m": {"camera_forward_from_scanner_center": args.camera_forward_m, "target_rear_tag_to_center": args.rear_tag_from_center_m},
        "vehicles": vehicles,
        "limitations": ["scanner yaw uses commanded timed turns rather than wheel-encoder yaw", "single observation cannot provide a repeatability estimate", "target heading comes from planar Tag pose and should be treated as approximate"],
    }
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
