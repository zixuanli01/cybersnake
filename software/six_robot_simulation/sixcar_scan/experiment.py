"""Run paired V1/V2 experiments on exactly the same scenes."""

from __future__ import annotations

from dataclasses import dataclass
import datetime as dt
import platform
from typing import Any, Dict, List, Sequence

from .model import GeneratorConfig, Scene, SensorConfig, SimulationConfig, SimulationResult
from .simulator import V1_FARTHEST, V2_SCORE, simulate
from .statistics import compare_paired, summarize_method


@dataclass
class ExperimentRun:
    scenes: List[Scene]
    v1_results: List[SimulationResult]
    v2_results: List[SimulationResult]
    summary: Dict[str, Any]


def run_paired_experiment(
    scenes: Sequence[Scene],
    master_seed: int,
    sensor: SensorConfig,
    generator: GeneratorConfig,
    simulation: SimulationConfig,
    bootstrap_samples: int = 2_000,
) -> ExperimentRun:
    """Run both methods from fresh immutable scene state for every scene."""
    if bootstrap_samples < 1:
        raise ValueError("bootstrap_samples must be positive.")
    v1_results = [
        simulate(scene, V1_FARTHEST, sensor, simulation) for scene in scenes
    ]
    v2_results = [simulate(scene, V2_SCORE, sensor, simulation) for scene in scenes]

    summary = {
        "schema_version": "1.1",
        "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "runtime": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "third_party_dependencies": [],
        },
        "design": {
            "paired_scenes": True,
            "master_seed": master_seed,
            "trial_count": len(scenes),
            "bootstrap_samples": bootstrap_samples,
            "failure_aware_horizon_sessions": simulation.max_scan_sessions,
            "failure_aware_rule": "failure receives H + 1 scan sessions",
            "method_order": [V1_FARTHEST, V2_SCORE],
        },
        "config": {
            "sensor": sensor.to_dict(),
            "generator": generator.to_dict(),
            "simulation": simulation.to_dict(),
        },
        "methods": {
            V1_FARTHEST: summarize_method(
                v1_results, simulation.max_scan_sessions
            ),
            V2_SCORE: summarize_method(v2_results, simulation.max_scan_sessions),
        },
        "paired_comparison": compare_paired(
            v1_results=v1_results,
            v2_results=v2_results,
            failure_horizon=simulation.max_scan_sessions,
            bootstrap_samples=bootstrap_samples,
            bootstrap_seed=master_seed ^ 0x5EEDB007,
        ),
    }
    return ExperimentRun(
        scenes=list(scenes),
        v1_results=v1_results,
        v2_results=v2_results,
        summary=summary,
    )
