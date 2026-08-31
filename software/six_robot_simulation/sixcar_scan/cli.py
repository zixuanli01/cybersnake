"""Command-line entry point for paired Monte Carlo runs."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .experiment import run_paired_experiment
from .model import GeneratorConfig, SensorConfig, SimulationConfig
from .reporting import (
    prepare_output_directory,
    terminal_summary,
    write_experiment_outputs,
)
from .scene import generate_scenes


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sixcar-scan",
        description=(
            "Run a dependency-free, paired 2D Monte Carlo comparison of "
            "V1 farthest-first and V2 D/C/F scanner scoring."
        ),
    )
    parser.add_argument("--trials", type=int, default=500)
    parser.add_argument("--seed", type=int, default=20260808)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--bootstrap-samples", type=int, default=2000)

    scene_group = parser.add_argument_group("scene generation")
    scene_group.add_argument("--robots", type=int, default=6)
    scene_group.add_argument("--world-size-m", type=float, default=2.0)
    scene_group.add_argument("--boundary-margin-m", type=float, default=0.10)
    scene_group.add_argument("--min-separation-m", type=float, default=0.22)
    scene_group.add_argument(
        "--allow-range-disconnected",
        action="store_true",
        help="Do not condition layouts on connectivity of the distance-only graph.",
    )

    sensor_group = parser.add_argument_group("pure-geometry sensing")
    sensor_group.add_argument("--min-range-m", type=float, default=0.10)
    sensor_group.add_argument("--max-range-m", type=float, default=1.05)
    sensor_group.add_argument("--max-incidence-deg", type=float, default=65.0)

    state_group = parser.add_argument_group("scan state machine")
    state_group.add_argument("--initial-scanner", type=int, default=1)
    state_group.add_argument("--recovery-delta-deg", type=float, default=90.0)
    state_group.add_argument("--max-scan-sessions", type=int, default=12)
    state_group.add_argument("--scan-speed-deg-s", type=float, default=30.0)
    state_group.add_argument("--recovery-speed-deg-s", type=float, default=45.0)

    score_group = parser.add_argument_group("V2 score")
    score_group.add_argument("--weight-d", type=float, default=0.5)
    score_group.add_argument("--weight-c", type=float, default=0.3)
    score_group.add_argument("--weight-f", type=float, default=0.2)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.trials < 1:
        parser.error("--trials must be positive")
    if args.bootstrap_samples < 1:
        parser.error("--bootstrap-samples must be positive")

    sensor = SensorConfig(
        min_range_m=args.min_range_m,
        max_range_m=args.max_range_m,
        marker_max_incidence_deg=args.max_incidence_deg,
    )
    generator = GeneratorConfig(
        n_robots=args.robots,
        world_size_m=args.world_size_m,
        boundary_margin_m=args.boundary_margin_m,
        min_separation_m=args.min_separation_m,
        require_range_connected=not args.allow_range_disconnected,
    )
    simulation = SimulationConfig(
        initial_scanner_id=args.initial_scanner,
        recovery_delta_deg=args.recovery_delta_deg,
        max_scan_sessions=args.max_scan_sessions,
        scan_angular_speed_deg_s=args.scan_speed_deg_s,
        recovery_angular_speed_deg_s=args.recovery_speed_deg_s,
        weight_spatial_novelty=args.weight_d,
        weight_confidence=args.weight_c,
        weight_frontier=args.weight_f,
    )

    try:
        sensor.validate()
        generator.validate(sensor)
        simulation.validate(generator.n_robots)
        prepare_output_directory(args.output_dir, args.overwrite)
        scenes = generate_scenes(
            count=args.trials,
            master_seed=args.seed,
            generator=generator,
            sensor=sensor,
        )
        run = run_paired_experiment(
            scenes=scenes,
            master_seed=args.seed,
            sensor=sensor,
            generator=generator,
            simulation=simulation,
            bootstrap_samples=args.bootstrap_samples,
        )
        write_experiment_outputs(
            output_dir=args.output_dir,
            run=run,
            sensor=sensor,
            generator=generator,
            simulation=simulation,
            master_seed=args.seed,
        )
    except (ValueError, RuntimeError, FileExistsError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(terminal_summary(run.summary))
    print(f"\nResults written to: {args.output_dir.resolve()}")
    return 0
