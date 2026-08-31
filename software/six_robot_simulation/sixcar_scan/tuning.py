"""Development-only V2 weight sweep with a separate locked validation set."""

from __future__ import annotations

import argparse
import csv
from dataclasses import replace
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys
from typing import Any, Dict, List, Sequence, Tuple

from .experiment import run_paired_experiment
from .model import GeneratorConfig, SensorConfig, SimulationConfig, SimulationResult
from .reporting import prepare_output_directory, terminal_summary, write_experiment_outputs
from .scene import generate_scenes
from .simulator import V1_FARTHEST, V2_SCORE, simulate


def _json_safe(value: Any) -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def _weight_grid(step: float) -> List[Tuple[float, float, float]]:
    if not math.isfinite(step) or step <= 0.0 or step > 1.0:
        raise ValueError("Weight step must be in (0, 1].")
    divisions = round(1.0 / step)
    if not math.isclose(divisions * step, 1.0, abs_tol=1e-9):
        raise ValueError("Weight step must divide 1.0 exactly, e.g. 0.2, 0.1, 0.05.")
    grid = []
    for d_index in range(divisions + 1):
        for c_index in range(divisions - d_index + 1):
            f_index = divisions - d_index - c_index
            grid.append(
                (
                    d_index / divisions,
                    c_index / divisions,
                    f_index / divisions,
                )
            )
    return grid


def _cost(result: SimulationResult, horizon: int) -> float:
    return float(result.scan_sessions if result.success else horizon + 1)


def _evaluate_candidate(
    v1_results: Sequence[SimulationResult],
    v2_results: Sequence[SimulationResult],
    weights: Tuple[float, float, float],
    horizon: int,
) -> Dict[str, Any]:
    v1_success_rate = statistics.fmean(float(result.success) for result in v1_results)
    v2_success_rate = statistics.fmean(float(result.success) for result in v2_results)
    failure_aware_differences = [
        _cost(right, horizon) - _cost(left, horizon)
        for left, right in zip(v1_results, v2_results)
    ]
    recovery_differences = [
        right.recovery_count - left.recovery_count
        for left, right in zip(v1_results, v2_results)
    ]
    both_success_scan_differences = [
        right.scan_sessions - left.scan_sessions
        for left, right in zip(v1_results, v2_results)
        if left.success and right.success
    ]
    return {
        "weight_d": weights[0],
        "weight_c": weights[1],
        "weight_f": weights[2],
        "v1_success_rate": v1_success_rate,
        "v2_success_rate": v2_success_rate,
        "success_rate_delta_v2_minus_v1": v2_success_rate - v1_success_rate,
        "failure_aware_scan_delta_v2_minus_v1": statistics.fmean(
            failure_aware_differences
        ),
        "recovery_delta_v2_minus_v1": statistics.fmean(recovery_differences),
        "both_success_pairs": len(both_success_scan_differences),
        "both_success_scan_delta_v2_minus_v1": (
            statistics.fmean(both_success_scan_differences)
            if both_success_scan_differences
            else float("nan")
        ),
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sixcar-tune",
        description=(
            "Tune V2 weights on a development seed, freeze the winner, then "
            "evaluate it once on an independent validation seed."
        ),
    )
    parser.add_argument("--development-trials", type=int, default=500)
    parser.add_argument("--validation-trials", type=int, default=1000)
    parser.add_argument("--development-seed", type=int, default=20260809)
    parser.add_argument("--validation-seed", type=int, default=20260810)
    parser.add_argument("--weight-step", type=float, default=0.1)
    parser.add_argument("--success-noninferiority-margin", type=float, default=0.02)
    parser.add_argument("--bootstrap-samples", type=int, default=5000)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--overwrite", action="store_true")
    return parser


def main(argv: List[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.development_trials < 1 or args.validation_trials < 1:
            raise ValueError("Trial counts must be positive.")
        if not 0.0 <= args.success_noninferiority_margin < 1.0:
            raise ValueError("Noninferiority margin must be in [0, 1).")
        if args.bootstrap_samples < 1:
            raise ValueError("Bootstrap samples must be positive.")
        if args.development_seed == args.validation_seed:
            raise ValueError("Development and validation seeds must be different.")
        weights = _weight_grid(args.weight_step)
        prepare_output_directory(args.output_dir, args.overwrite)

        sensor = SensorConfig()
        generator = GeneratorConfig()
        base_simulation = SimulationConfig()
        development_scenes = generate_scenes(
            args.development_trials,
            args.development_seed,
            generator,
            sensor,
        )
        (args.output_dir / "development_scenes.jsonl").write_text(
            "".join(
                json.dumps(scene.to_dict(), ensure_ascii=False, sort_keys=True)
                + "\n"
                for scene in development_scenes
            ),
            encoding="utf-8",
        )
        v1_development = [
            simulate(scene, V1_FARTHEST, sensor, base_simulation)
            for scene in development_scenes
        ]

        rows = []
        for weight_d, weight_c, weight_f in weights:
            candidate_config = replace(
                base_simulation,
                weight_spatial_novelty=weight_d,
                weight_confidence=weight_c,
                weight_frontier=weight_f,
            )
            v2_development = [
                simulate(scene, V2_SCORE, sensor, candidate_config)
                for scene in development_scenes
            ]
            rows.append(
                _evaluate_candidate(
                    v1_development,
                    v2_development,
                    (weight_d, weight_c, weight_f),
                    base_simulation.max_scan_sessions,
                )
            )

        eligible = [
            row
            for row in rows
            if row["success_rate_delta_v2_minus_v1"]
            >= -args.success_noninferiority_margin
        ]
        if not eligible:
            raise RuntimeError("No weight tuple passed the development noninferiority gate.")
        winner = min(
            eligible,
            key=lambda row: (
                row["failure_aware_scan_delta_v2_minus_v1"],
                -row["success_rate_delta_v2_minus_v1"],
                row["recovery_delta_v2_minus_v1"],
                -row["weight_d"],
                -row["weight_c"],
            ),
        )
        for row in rows:
            row["passes_point_success_gate"] = int(row in eligible)
            row["selected"] = int(row is winner)

        with (args.output_dir / "development_weight_sweep.csv").open(
            "w", newline="", encoding="utf-8"
        ) as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

        selected_config = replace(
            base_simulation,
            weight_spatial_novelty=winner["weight_d"],
            weight_confidence=winner["weight_c"],
            weight_frontier=winner["weight_f"],
        )
        validation_scenes = generate_scenes(
            args.validation_trials,
            args.validation_seed,
            generator,
            sensor,
        )
        development_scene_seeds = {scene.scene_seed for scene in development_scenes}
        validation_scene_seeds = {scene.scene_seed for scene in validation_scenes}
        if development_scene_seeds & validation_scene_seeds:
            raise RuntimeError("Development and validation scene seeds overlap.")
        validation_run = run_paired_experiment(
            validation_scenes,
            args.validation_seed,
            sensor,
            generator,
            selected_config,
            args.bootstrap_samples,
        )
        validation_dir = args.output_dir / "locked_validation"
        prepare_output_directory(validation_dir, overwrite=False)
        write_experiment_outputs(
            validation_dir,
            validation_run,
            sensor,
            generator,
            selected_config,
            args.validation_seed,
        )

        tuning_summary = {
            "config": {
                "sensor": sensor.to_dict(),
                "generator": generator.to_dict(),
                "base_simulation": base_simulation.to_dict(),
                "selected_simulation": selected_config.to_dict(),
            },
            "development": {
                "seed": args.development_seed,
                "trials": args.development_trials,
                "grid_size": len(rows),
                "weight_step": args.weight_step,
                "success_noninferiority_margin": args.success_noninferiority_margin,
                "selected_row": winner,
                "selection_rule": (
                    "Pass point-estimate success-rate gate, then minimize mean failure-aware "
                    "scan difference; ties prefer success, recovery, D, C."
                ),
            },
            "locked_validation": validation_run.summary,
        }
        validation_success_ci = validation_run.summary["paired_comparison"][
            "success_rate_difference_paired_bootstrap_95_ci"
        ]
        tuning_summary["locked_validation_gate"] = {
            "noninferiority_margin": args.success_noninferiority_margin,
            "success_rate_difference_ci_lower": validation_success_ci[0],
            "passes_noninferiority": (
                validation_success_ci[0]
                >= -args.success_noninferiority_margin
            ),
            "criterion": "paired bootstrap CI lower bound >= -margin",
        }
        tuning_summary_path = args.output_dir / "tuning_summary.json"
        tuning_summary_path.write_text(
            json.dumps(
                _json_safe(tuning_summary),
                indent=2,
                ensure_ascii=False,
                allow_nan=False,
            )
            + "\n",
            encoding="utf-8",
        )
        root_files = sorted(
            path.name for path in args.output_dir.iterdir() if path.is_file()
        )
        root_artifact_hashes = {
            file_name: hashlib.sha256(
                (args.output_dir / file_name).read_bytes()
            ).hexdigest()
            for file_name in root_files
        }
        locked_manifest_hash = hashlib.sha256(
            (validation_dir / "manifest.json").read_bytes()
        ).hexdigest()
        (args.output_dir / "tuning_manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": "1.1",
                    "complete": True,
                    "artifact_sha256": root_artifact_hashes,
                    "locked_validation_manifest_sha256": locked_manifest_hash,
                    "files": root_files
                    + ["locked_validation/manifest.json", "tuning_manifest.json"],
                },
                indent=2,
                ensure_ascii=False,
                sort_keys=True,
            )
            + "\n",
            encoding="utf-8",
        )
    except (ValueError, RuntimeError, FileExistsError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(
        "Selected development weights: "
        f"D={winner['weight_d']:.2f}, C={winner['weight_c']:.2f}, "
        f"F={winner['weight_f']:.2f}"
    )
    print(terminal_summary(validation_run.summary))
    gate = tuning_summary["locked_validation_gate"]
    print(
        "Validation success noninferiority: "
        f"{'PASS' if gate['passes_noninferiority'] else 'FAIL'} "
        f"(CI lower={gate['success_rate_difference_ci_lower']:.3%}, "
        f"margin=-{gate['noninferiority_margin']:.1%})"
    )
    print(f"\nTuning outputs written to: {args.output_dir.resolve()}")
    return 0
