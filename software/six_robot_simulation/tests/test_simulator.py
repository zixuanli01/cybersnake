import unittest

from sixcar_scan.model import RobotPose, Scene, SensorConfig, SimulationConfig
from sixcar_scan.simulator import (
    V1_FARTHEST,
    V2_SCORE,
    score_v2_candidates,
    simulate,
)


class SimulatorTests(unittest.TestCase):
    def setUp(self):
        self.sensor = SensorConfig(
            min_range_m=0.1,
            max_range_m=1.0,
            marker_max_incidence_deg=60.0,
        )

    def test_v1_selects_farthest_current_detection(self):
        scene = Scene(
            scene_id=1,
            scene_seed=1,
            robots=(
                RobotPose(1, 0.0, 0.0, 17.0),
                RobotPose(2, 0.4, 0.0, 90.0),
                RobotPose(3, 0.8, 0.0, 90.0),
                RobotPose(4, 5.0, 0.0, 90.0),
                RobotPose(5, 6.0, 0.0, 90.0),
                RobotPose(6, 7.0, 0.0, 90.0),
            ),
        )
        result = simulate(
            scene,
            V1_FARTHEST,
            self.sensor,
            SimulationConfig(max_scan_sessions=1),
        )
        self.assertEqual(result.sessions[0].candidates, [2, 3])
        self.assertEqual(result.sessions[0].selected_next_scanner, 3)
        self.assertEqual(result.scanner_switch_sequence, [1])

    def test_localized_but_unscanned_current_detection_is_candidate(self):
        scene = Scene(
            scene_id=1,
            scene_seed=11,
            robots=(
                RobotPose(1, 0.0, 0.0, 0.0),
                RobotPose(2, 0.4, 0.0, 90.0),
                RobotPose(3, 0.8, 0.0, 90.0),
                RobotPose(4, 5.0, 0.0, 90.0),
            ),
        )
        result = simulate(
            scene,
            V1_FARTHEST,
            self.sensor,
            SimulationConfig(max_scan_sessions=2),
        )
        self.assertEqual(result.sessions[0].selected_next_scanner, 3)
        self.assertIn(2, [item.target_id for item in result.sessions[0].detected])
        self.assertEqual(result.sessions[1].scanner_id, 3)
        self.assertIn(2, result.sessions[1].candidates)

    def test_recovery_keeps_scanner_and_can_reveal_marker(self):
        scene = Scene(
            scene_id=1,
            scene_seed=2,
            robots=(
                RobotPose(1, 0.0, 0.0, 0.0),
                RobotPose(2, 0.5, 0.0, 0.0),
            ),
        )
        result = simulate(
            scene,
            V1_FARTHEST,
            self.sensor,
            SimulationConfig(recovery_delta_deg=90.0),
        )
        self.assertTrue(result.success)
        self.assertEqual(result.scan_sessions, 2)
        self.assertEqual(result.recovery_count, 1)
        self.assertEqual([session.scanner_id for session in result.sessions], [1, 1])
        self.assertEqual(result.sessions[0].recovery_adjustment_order, [2])
        self.assertAlmostEqual(result.total_rotation_deg, 810.0)

    def test_only_scanned_detection_triggers_expansion_failure(self):
        scene = Scene(
            scene_id=1,
            scene_seed=12,
            robots=(
                RobotPose(1, 0.0, 0.0, 90.0),
                RobotPose(2, 0.8, 0.0, 90.0),
                RobotPose(3, 5.0, 0.0, 90.0),
            ),
        )
        result = simulate(
            scene,
            V1_FARTHEST,
            self.sensor,
            SimulationConfig(max_scan_sessions=3),
        )
        self.assertEqual(result.sessions[1].scanner_id, 2)
        self.assertEqual(
            [item.target_id for item in result.sessions[1].detected], [1]
        )
        self.assertEqual(result.sessions[1].candidates, [])
        self.assertEqual(result.sessions[1].outcome, "expansion_failure")
        self.assertTrue(result.sessions[1].recovery_performed)

    def test_direct_completion_has_no_recovery(self):
        scene = Scene(
            scene_id=1,
            scene_seed=13,
            robots=(
                RobotPose(1, 0.0, 0.0, 0.0),
                RobotPose(2, 0.5, 0.0, 90.0),
            ),
        )
        result = simulate(scene, V1_FARTHEST, self.sensor, SimulationConfig())
        self.assertTrue(result.success)
        self.assertEqual(result.scan_sessions, 1)
        self.assertEqual(result.recovery_count, 0)
        self.assertEqual(result.sessions[0].outcome, "complete")

    def test_unreachable_scene_stops_at_visibility_cycle(self):
        scene = Scene(
            scene_id=1,
            scene_seed=3,
            robots=(
                RobotPose(1, 0.0, 0.0, 0.0),
                RobotPose(2, 2.0, 0.0, 0.0),
            ),
        )
        result = simulate(scene, V1_FARTHEST, self.sensor, SimulationConfig())
        self.assertFalse(result.success)
        self.assertEqual(result.termination_reason, "recovery_cycle")
        self.assertEqual(result.scan_sessions, 2)
        self.assertEqual(result.recovery_count, 1)
        self.assertFalse(result.sessions[-1].recovery_performed)

    def test_sixty_degree_recovery_has_three_visibility_phases(self):
        scene = Scene(
            scene_id=1,
            scene_seed=14,
            robots=(
                RobotPose(1, 0.0, 0.0, 0.0),
                RobotPose(2, 2.0, 0.0, 0.0),
            ),
        )
        result = simulate(
            scene,
            V1_FARTHEST,
            self.sensor,
            SimulationConfig(recovery_delta_deg=60.0, max_scan_sessions=6),
        )
        self.assertEqual(result.termination_reason, "recovery_cycle")
        self.assertEqual(result.scan_sessions, 3)
        self.assertEqual(result.recovery_count, 2)
        self.assertAlmostEqual(result.total_rotation_deg, 1200.0)

    def test_v2_score_matches_hand_calculation(self):
        robots = {
            1: RobotPose(1, 0.0, 0.0, 0.0),
            2: RobotPose(2, 0.5, 0.0, 0.0),
            3: RobotPose(3, 1.0, 0.0, 0.0),
        }
        config = SimulationConfig(
            weight_spatial_novelty=0.5,
            weight_confidence=0.3,
            weight_frontier=0.2,
        )
        scores = score_v2_candidates(
            candidate_ids=[2, 3],
            robots=robots,
            scanned={1},
            known={1, 2, 3},
            confidence_by_robot={1: 1.0, 2: 0.4, 3: 0.8},
            sensor=self.sensor,
            config=config,
        )
        score_by_id = {score.candidate_id: score for score in scores}
        # Centroid is x=0.5. Candidate 2 is exactly at it.
        self.assertAlmostEqual(score_by_id[2].total_score, 0.5 * 0.5 + 0.3 * 0.4)
        self.assertAlmostEqual(
            score_by_id[3].total_score,
            0.5 * 1.0 + 0.3 * 0.8 + 0.2 * 0.5,
        )

    def test_method_runs_do_not_mutate_scene(self):
        scene = Scene(
            scene_id=1,
            scene_seed=4,
            robots=(
                RobotPose(1, 0.0, 0.0, 0.0),
                RobotPose(2, 0.5, 0.0, 0.0),
                RobotPose(3, 0.0, 0.5, 0.0),
            ),
        )
        original = scene.to_dict()
        first_v1 = simulate(scene, V1_FARTHEST, self.sensor, SimulationConfig())
        simulate(scene, V2_SCORE, self.sensor, SimulationConfig())
        second_v1 = simulate(scene, V1_FARTHEST, self.sensor, SimulationConfig())
        self.assertEqual(scene.to_dict(), original)
        self.assertEqual(first_v1.to_dict(), second_v1.to_dict())

    def test_invalid_weights_are_rejected(self):
        with self.assertRaises(ValueError):
            SimulationConfig(
                weight_spatial_novelty=0.0,
                weight_confidence=0.0,
                weight_frontier=0.0,
            ).validate(6)
        with self.assertRaises(ValueError):
            SimulationConfig(weight_confidence=float("nan")).validate(6)


if __name__ == "__main__":
    unittest.main()
