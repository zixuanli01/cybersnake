"""Pure geometry and assignment planning for the three-TurtleBot validation run.

World frame: Car 3's initial centre is (0, 0), its initial camera heading is
+X, and the final queue lies on the X axis.  Car 3 stays in the centre slot;
Cars 1 and 2 are assigned the front/rear slots that minimise total travel.
"""
from __future__ import annotations

from dataclasses import dataclass
import itertools
import math
from typing import Iterable


CAR_LENGTH_M = 0.30
CLEARANCE_M = 0.10
SLOT_SPACING_M = CAR_LENGTH_M + CLEARANCE_M  # 0.40m centre-to-centre
CAMERA_FORWARD_M = 0.15
REAR_TAG_M = -0.15


@dataclass(frozen=True)
class Pose2:
    x: float
    y: float
    yaw: float


@dataclass(frozen=True)
class TagObservation:
    """A planar rear-tag observation from a known scanner pose.

    `range_m` is camera-to-tag planar distance, `bearing_rad` is positive to
    the scanner's right, and `target_yaw` is target vehicle forward heading in
    the world frame (derived from the marker orientation).
    """
    target_id: int
    range_m: float
    bearing_rad: float
    target_yaw: float


@dataclass(frozen=True)
class VehiclePlan:
    car_id: int
    target: Pose2
    travel_m: float


def normalise(angle: float) -> float:
    return math.atan2(math.sin(angle), math.cos(angle))


def tag_to_vehicle_pose(scanner: Pose2, observation: TagObservation) -> Pose2:
    """Convert a rear-marker observation to the observed vehicle centre pose."""
    camera_x = scanner.x + CAMERA_FORWARD_M * math.cos(scanner.yaw)
    camera_y = scanner.y + CAMERA_FORWARD_M * math.sin(scanner.yaw)
    ray = scanner.yaw - observation.bearing_rad  # camera bearing is positive right
    tag_x = camera_x + observation.range_m * math.cos(ray)
    tag_y = camera_y + observation.range_m * math.sin(ray)
    # rear-tag point = vehicle centre + R(yaw) * (-0.15, 0)
    centre_x = tag_x - REAR_TAG_M * math.cos(observation.target_yaw)
    centre_y = tag_y - REAR_TAG_M * math.sin(observation.target_yaw)
    return Pose2(centre_x, centre_y, normalise(observation.target_yaw))


def average_poses(poses: Iterable[Pose2]) -> Pose2:
    values = list(poses)
    if not values:
        raise ValueError("no poses to average")
    sx, sy = sum(p.x for p in values), sum(p.y for p in values)
    cs, sn = sum(math.cos(p.yaw) for p in values), sum(math.sin(p.yaw) for p in values)
    return Pose2(sx / len(values), sy / len(values), math.atan2(sn, cs))


def target_slots() -> dict[int, Pose2]:
    """Fixed anchor slot for Car3 plus the available front/rear slots."""
    return {3: Pose2(0.0, 0.0, 0.0), 1: Pose2(SLOT_SPACING_M, 0.0, 0.0), 2: Pose2(-SLOT_SPACING_M, 0.0, 0.0)}


def plan_car1_car2_assignments(current: dict[int, Pose2]) -> list[VehiclePlan]:
    """Assign Cars 1/2 to +/- 0.40m slots with minimum straight-line travel."""
    if not {1, 2, 3}.issubset(current):
        raise ValueError("poses for Cars 1, 2, and 3 are required")
    slots = [Pose2(SLOT_SPACING_M, 0.0, 0.0), Pose2(-SLOT_SPACING_M, 0.0, 0.0)]
    best: tuple[float, list[VehiclePlan]] | None = None
    for assigned in itertools.permutations(slots):
        plans = [VehiclePlan(car_id, slot, math.hypot(current[car_id].x-slot.x, current[car_id].y-slot.y)) for car_id, slot in zip((1, 2), assigned)]
        score = sum(plan.travel_m for plan in plans)
        if best is None or score < best[0]: best = (score, plans)
    assert best is not None
    # Move longer path first, so the final front/rear approach has the clearest corridor.
    return sorted(best[1], key=lambda item: item.travel_m, reverse=True)


def waypoint_path(start: Pose2, target: Pose2, lateral_clearance_m: float = 0.18) -> list[tuple[float, float]]:
    """A simple collision-aware polyline: clear sideways, align with axis, enter slot."""
    sign = 1.0 if start.y >= 0 else -1.0
    clear_y = sign * max(abs(start.y), lateral_clearance_m)
    return [(start.x, clear_y), (target.x, clear_y), (target.x, target.y)]
