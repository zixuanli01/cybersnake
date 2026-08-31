import json
import hashlib
from pathlib import Path
import tempfile
import unittest

from sixcar_scan.cli import main
from sixcar_scan.model import GeneratorConfig, SensorConfig
from sixcar_scan.scene import generate_scenes
from sixcar_scan.tuning import _weight_grid
from sixcar_scan.statistics import _bootstrap_mean_ci


class ExperimentTests(unittest.TestCase):
    def test_weight_grid_is_a_simplex(self):
        grid = _weight_grid(0.1)
        self.assertEqual(len(grid), 66)
        self.assertTrue(all(abs(sum(weights) - 1.0) < 1e-12 for weights in grid))

    def test_zero_bootstrap_is_rejected(self):
        with self.assertRaises(ValueError):
            _bootstrap_mean_ci([0.0, 1.0], 0, 1)

    def test_scene_generation_is_reproducible(self):
        sensor = SensorConfig()
        generator = GeneratorConfig()
        first = generate_scenes(5, 12345, generator, sensor)
        second = generate_scenes(5, 12345, generator, sensor)
        different = generate_scenes(5, 12346, generator, sensor)
        self.assertEqual([scene.to_dict() for scene in first], [scene.to_dict() for scene in second])
        self.assertNotEqual([scene.to_dict() for scene in first], [scene.to_dict() for scene in different])

    def test_cli_writes_replayable_outputs(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir) / "run"
            exit_code = main(
                [
                    "--trials",
                    "4",
                    "--seed",
                    "77",
                    "--bootstrap-samples",
                    "10",
                    "--output-dir",
                    str(output_dir),
                ]
            )
            self.assertEqual(exit_code, 0)
            expected = {
                "manifest.json",
                "summary.json",
                "resolved_config.json",
                "scenes.jsonl",
                "sessions.jsonl",
                "trial_metrics.csv",
                "paired_comparison.csv",
                "summary.csv",
                "summary.svg",
                "scene_0001.svg",
            }
            self.assertTrue(expected.issubset({path.name for path in output_dir.iterdir()}))
            summary = json.loads((output_dir / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["design"]["trial_count"], 4)
            self.assertTrue(summary["design"]["paired_scenes"])
            first_session = json.loads(
                (output_dir / "sessions.jsonl").read_text(encoding="utf-8").splitlines()[0]
            )
            self.assertIn("scanned_after", first_session)
            manifest = json.loads(
                (output_dir / "manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(manifest["session_schema_version"], "1.1")
            summary_hash = hashlib.sha256(
                (output_dir / "summary.json").read_bytes()
            ).hexdigest()
            self.assertEqual(manifest["artifact_sha256"]["summary.json"], summary_hash)

    def test_cli_refuses_silent_overwrite(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir) / "run"
            output_dir.mkdir()
            (output_dir / "keep.txt").write_text("user data", encoding="utf-8")
            exit_code = main(["--trials", "1", "--output-dir", str(output_dir)])
            self.assertEqual(exit_code, 2)
            self.assertEqual((output_dir / "keep.txt").read_text(encoding="utf-8"), "user data")


if __name__ == "__main__":
    unittest.main()
