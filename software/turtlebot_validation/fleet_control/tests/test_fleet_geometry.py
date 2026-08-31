from __future__ import annotations

import math
from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fleet_geometry import (  # noqa: E402
    Pose2,
    TagObservation,
    plan_car1_car2_assignments,
    tag_to_vehicle_pose,
    target_slots,
    waypoint_path,
)


class FleetGeometryTests(unittest.TestCase):
    def setUp(self) -> None:
        self.poses = {
            1: Pose2(-0.5, 0.4, 0.0),
            2: Pose2(0.6, -0.3, 0.0),
            3: Pose2(0.0, 0.0, 0.0),
        }

    def test_slots_and_assignment(self) -> None:
        plans = plan_car1_car2_assignments(self.poses)
        self.assertEqual({plan.car_id for plan in plans}, {1, 2})
        self.assertEqual({round(plan.target.x, 2) for plan in plans}, {-0.4, 0.4})
        self.assertEqual(target_slots()[3], Pose2(0.0, 0.0, 0.0))

    def test_waypoint_ends_at_target(self) -> None:
        target = Pose2(-0.4, 0.0, 0.0)
        self.assertEqual(waypoint_path(self.poses[1], target)[-1], (target.x, target.y))

    def test_rear_tag_is_shifted_to_vehicle_centre(self) -> None:
        scanner = Pose2(0.0, 0.0, 0.0)
        observation = TagObservation(1, range_m=0.5, bearing_rad=0.0, target_yaw=0.0)
        pose = tag_to_vehicle_pose(scanner, observation)
        self.assertTrue(math.isclose(pose.x, 0.8, abs_tol=1e-9))
        self.assertTrue(math.isclose(pose.y, 0.0, abs_tol=1e-9))


if __name__ == "__main__":
    unittest.main()
