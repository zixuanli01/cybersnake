import math
import unittest

from sixcar_scan.geometry import observe_target
from sixcar_scan.model import RobotPose, SensorConfig, wrap_degrees


class GeometryTests(unittest.TestCase):
    def setUp(self):
        self.sensor = SensorConfig(
            min_range_m=0.1,
            max_range_m=1.0,
            marker_max_incidence_deg=60.0,
        )
        self.scanner = RobotPose(1, 0.0, 0.0, 0.0)

    def test_wrap_degrees_boundaries(self):
        self.assertEqual(wrap_degrees(180.0), -180.0)
        self.assertEqual(wrap_degrees(360.0), 0.0)
        self.assertEqual(wrap_degrees(-181.0), 179.0)

    def test_side_marker_face_on_and_edge_on(self):
        face_on = RobotPose(2, 0.5, 0.0, 90.0)
        edge_on = RobotPose(2, 0.5, 0.0, 0.0)
        self.assertIsNotNone(
            observe_target(self.scanner, face_on, 0.0, 90.0, self.sensor)
        )
        self.assertIsNone(
            observe_target(self.scanner, edge_on, 0.0, 0.0, self.sensor)
        )

    def test_camera_coordinate_is_x_right_y_forward(self):
        target = RobotPose(2, 0.5, -0.2, 90.0)
        observation = observe_target(
            self.scanner, target, 0.0, 90.0, self.sensor
        )
        self.assertIsNotNone(observation)
        self.assertAlmostEqual(observation.relative_x_right_m, 0.2)
        self.assertAlmostEqual(observation.relative_y_forward_m, 0.5)

    def test_scanner_heading_does_not_change_visibility(self):
        target = RobotPose(2, 0.5, 0.0, 90.0)
        visible_at_zero = observe_target(
            self.scanner, target, 0.0, 90.0, self.sensor
        )
        visible_at_123 = observe_target(
            self.scanner, target, 123.0, 90.0, self.sensor
        )
        self.assertIsNotNone(visible_at_zero)
        self.assertIsNotNone(visible_at_123)
        self.assertAlmostEqual(visible_at_zero.distance_m, visible_at_123.distance_m)
        self.assertAlmostEqual(
            visible_at_zero.marker_incidence_deg,
            visible_at_123.marker_incidence_deg,
        )

    def test_range_boundaries_are_inclusive(self):
        near = RobotPose(2, 0.1, 0.0, 90.0)
        far = RobotPose(2, 1.0, 0.0, 90.0)
        self.assertIsNotNone(observe_target(self.scanner, near, 0.0, 90.0, self.sensor))
        self.assertIsNotNone(observe_target(self.scanner, far, 0.0, 90.0, self.sensor))


if __name__ == "__main__":
    unittest.main()
