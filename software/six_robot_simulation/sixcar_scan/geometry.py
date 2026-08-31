"""Pure-geometry ArUco visibility model for a full 360-degree scan."""

from __future__ import annotations

import math
from typing import Dict, Optional

from .model import Observation, RobotPose, SensorConfig, clamp, wrap_degrees


def observe_target(
    scanner: RobotPose,
    target: RobotPose,
    scanner_heading_deg: float,
    target_heading_deg: float,
    sensor: SensorConfig,
) -> Optional[Observation]:
    """Return one best-side Marker observation, or None when it is invisible.

    The scanner executes a continuous 360-degree turn, so every bearing enters
    the camera FOV. Visibility is therefore determined by range and by whether
    either of the two opposite side Markers faces the scanner closely enough.
    Marker offsets from the vehicle center and occlusion are intentionally not
    part of this phase-one model.
    """
    dx = target.x_m - scanner.x_m
    dy = target.y_m - scanner.y_m
    distance = math.hypot(dx, dy)
    if (
        distance <= 1e-12
        or distance < sensor.min_range_m
        or distance > sensor.max_range_m
    ):
        return None

    # Unit vector from the target toward the scanner.
    toward_scanner_x = -dx / distance
    toward_scanner_y = -dy / distance

    target_heading_rad = math.radians(target_heading_deg)
    left_normal_x = -math.sin(target_heading_rad)
    left_normal_y = math.cos(target_heading_rad)
    left_facing = (
        left_normal_x * toward_scanner_x + left_normal_y * toward_scanner_y
    )
    if left_facing >= 0.0:
        marker_side = "left"
        facing_cosine = left_facing
    else:
        marker_side = "right"
        facing_cosine = -left_facing

    facing_cosine = clamp(facing_cosine, 0.0, 1.0)
    incidence_deg = math.degrees(math.acos(facing_cosine))
    if incidence_deg > sensor.marker_max_incidence_deg:
        return None

    # Convert the world displacement into the scanner's body frame:
    # +X is right, +Y is forward, matching the project's camera convention.
    scanner_heading_rad = math.radians(scanner_heading_deg)
    forward_x = math.cos(scanner_heading_rad)
    forward_y = math.sin(scanner_heading_rad)
    right_x = math.sin(scanner_heading_rad)
    right_y = -math.cos(scanner_heading_rad)
    relative_x_right = dx * right_x + dy * right_y
    relative_y_forward = dx * forward_x + dy * forward_y

    range_span = sensor.max_range_m - sensor.min_range_m
    range_quality = clamp((sensor.max_range_m - distance) / range_span, 0.0, 1.0)
    threshold_cosine = math.cos(math.radians(sensor.marker_max_incidence_deg))
    angle_quality = clamp(
        (facing_cosine - threshold_cosine) / (1.0 - threshold_cosine),
        0.0,
        1.0,
    )
    confidence = math.sqrt(range_quality * angle_quality)

    return Observation(
        scanner_id=scanner.robot_id,
        target_id=target.robot_id,
        distance_m=distance,
        relative_x_right_m=relative_x_right,
        relative_y_forward_m=relative_y_forward,
        relative_heading_deg=wrap_degrees(target_heading_deg - scanner_heading_deg),
        marker_side=marker_side,
        marker_incidence_deg=incidence_deg,
        range_quality=range_quality,
        angle_quality=angle_quality,
        confidence=confidence,
    )


def scan_all_targets(
    scanner_id: int,
    robots: Dict[int, RobotPose],
    headings_deg: Dict[int, float],
    sensor: SensorConfig,
) -> list[Observation]:
    scanner = robots[scanner_id]
    observations = []
    for target_id in sorted(robots):
        if target_id == scanner_id:
            continue
        observation = observe_target(
            scanner=scanner,
            target=robots[target_id],
            scanner_heading_deg=headings_deg[scanner_id],
            target_heading_deg=headings_deg[target_id],
            sensor=sensor,
        )
        if observation is not None:
            observations.append(observation)
    return observations
