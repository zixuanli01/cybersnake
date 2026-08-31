"""Dependency-free paired Monte Carlo summaries."""

from __future__ import annotations

from collections import Counter
import math
import random
import statistics
from typing import Any, Dict, Iterable, List, Sequence, Tuple

from .model import SimulationResult


LOWER_IS_BETTER_METRICS = (
    "failure_aware_scan_sessions",
    "scan_sessions",
    "recovery_count",
    "total_rotation_deg",
    "elapsed_rotation_time_s",
)


def _percentile(sorted_values: Sequence[float], probability: float) -> float:
    if not sorted_values:
        return float("nan")
    if len(sorted_values) == 1:
        return float(sorted_values[0])
    position = probability * (len(sorted_values) - 1)
    lower = int(math.floor(position))
    upper = int(math.ceil(position))
    fraction = position - lower
    return (
        float(sorted_values[lower]) * (1.0 - fraction)
        + float(sorted_values[upper]) * fraction
    )


def _mean_ci_normal(values: Sequence[float]) -> Tuple[float, float]:
    if not values:
        return (float("nan"), float("nan"))
    mean_value = statistics.fmean(values)
    if len(values) == 1:
        return (mean_value, mean_value)
    standard_error = statistics.stdev(values) / math.sqrt(len(values))
    return (mean_value - 1.96 * standard_error, mean_value + 1.96 * standard_error)


def wilson_interval(successes: int, trials: int) -> Tuple[float, float]:
    if trials == 0:
        return (float("nan"), float("nan"))
    z = 1.96
    proportion = successes / trials
    denominator = 1.0 + z * z / trials
    center = (proportion + z * z / (2.0 * trials)) / denominator
    half_width = (
        z
        * math.sqrt(
            proportion * (1.0 - proportion) / trials
            + z * z / (4.0 * trials * trials)
        )
        / denominator
    )
    return (center - half_width, center + half_width)


def _two_sided_binomial_pvalue(successes: int, trials: int) -> float:
    """Two-sided exact p-value for a Binomial(n, 0.5) sign count."""
    if trials == 0:
        return 1.0
    tail = min(successes, trials - successes)
    probability = sum(math.comb(trials, k) for k in range(tail + 1)) / (2**trials)
    return min(1.0, 2.0 * probability)


def _bootstrap_mean_ci(
    values: Sequence[float], samples: int, seed: int
) -> Tuple[float, float]:
    if samples < 1:
        raise ValueError("Bootstrap sample count must be positive.")
    if not values:
        return (float("nan"), float("nan"))
    if len(values) == 1:
        value = float(values[0])
        return (value, value)
    rng = random.Random(seed)
    count = len(values)
    means = []
    for _ in range(samples):
        total = 0.0
        for _index in range(count):
            total += values[rng.randrange(count)]
        means.append(total / count)
    means.sort()
    return (_percentile(means, 0.025), _percentile(means, 0.975))


def _metric_value(
    result: SimulationResult, metric: str, failure_horizon: int
) -> float:
    if metric == "failure_aware_scan_sessions":
        return float(result.scan_sessions if result.success else failure_horizon + 1)
    return float(getattr(result, metric))


def summarize_method(
    results: Sequence[SimulationResult], failure_horizon: int
) -> Dict[str, Any]:
    successes = [result for result in results if result.success]
    success_count = len(successes)
    success_ci = wilson_interval(success_count, len(results))
    summary: Dict[str, Any] = {
        "trials": len(results),
        "successes": success_count,
        "failures": len(results) - success_count,
        "success_rate": success_count / len(results) if results else float("nan"),
        "success_rate_wilson_95_ci": list(success_ci),
        "termination_reasons": dict(Counter(result.termination_reason for result in results)),
        "metrics_all_scenes": {},
        "metrics_successful_scenes": {},
    }

    all_metrics = (
        "failure_aware_scan_sessions",
        "scan_sessions",
        "recovery_count",
        "total_rotation_deg",
        "elapsed_rotation_time_s",
        "localized_count",
        "observation_count",
        "unique_observation_edges",
        "scanner_count",
    )
    for metric in all_metrics:
        values = [_metric_value(result, metric, failure_horizon) for result in results]
        ci = _mean_ci_normal(values)
        summary["metrics_all_scenes"][metric] = {
            "mean": statistics.fmean(values) if values else float("nan"),
            "median": statistics.median(values) if values else float("nan"),
            "p90": _percentile(sorted(values), 0.90),
            "p95": _percentile(sorted(values), 0.95),
            "standard_deviation": statistics.stdev(values) if len(values) > 1 else 0.0,
            "mean_normal_95_ci": list(ci),
        }

    for metric in all_metrics:
        values = [_metric_value(result, metric, failure_horizon) for result in successes]
        ci = _mean_ci_normal(values)
        summary["metrics_successful_scenes"][metric] = {
            "n": len(values),
            "mean": statistics.fmean(values) if values else float("nan"),
            "median": statistics.median(values) if values else float("nan"),
            "p90": _percentile(sorted(values), 0.90),
            "p95": _percentile(sorted(values), 0.95),
            "standard_deviation": statistics.stdev(values) if len(values) > 1 else 0.0,
            "mean_normal_95_ci": list(ci),
        }
    return summary


def _paired_metric(
    v1: Sequence[SimulationResult],
    v2: Sequence[SimulationResult],
    metric: str,
    failure_horizon: int,
    bootstrap_samples: int,
    bootstrap_seed: int,
    both_success_only: bool,
) -> Dict[str, Any]:
    pairs = [
        (left, right)
        for left, right in zip(v1, v2)
        if not both_success_only or (left.success and right.success)
    ]
    left_values = [_metric_value(left, metric, failure_horizon) for left, _ in pairs]
    right_values = [_metric_value(right, metric, failure_horizon) for _, right in pairs]
    differences = [right - left for left, right in zip(left_values, right_values)]
    negative = sum(value < -1e-12 for value in differences)
    ties = sum(abs(value) <= 1e-12 for value in differences)
    positive = sum(value > 1e-12 for value in differences)
    non_ties = negative + positive
    ci = _bootstrap_mean_ci(differences, bootstrap_samples, bootstrap_seed)
    left_mean = statistics.fmean(left_values) if left_values else float("nan")
    right_mean = statistics.fmean(right_values) if right_values else float("nan")
    delta_mean = statistics.fmean(differences) if differences else float("nan")
    return {
        "n_pairs": len(pairs),
        "scope": "both_success" if both_success_only else "all_scenes",
        "v1_mean": left_mean,
        "v1_median": statistics.median(left_values) if left_values else float("nan"),
        "v2_mean": right_mean,
        "v2_median": statistics.median(right_values) if right_values else float("nan"),
        "mean_difference_v2_minus_v1": delta_mean,
        "relative_mean_change": delta_mean / left_mean if left_mean else float("nan"),
        "paired_bootstrap_95_ci": list(ci),
        "v2_better": negative,
        "ties": ties,
        "v2_worse": positive,
        "sign_test_two_sided_p": _two_sided_binomial_pvalue(negative, non_ties),
    }


def compare_paired(
    v1_results: Sequence[SimulationResult],
    v2_results: Sequence[SimulationResult],
    failure_horizon: int,
    bootstrap_samples: int,
    bootstrap_seed: int,
) -> Dict[str, Any]:
    if len(v1_results) != len(v2_results):
        raise ValueError("Paired methods have different numbers of results.")
    for left, right in zip(v1_results, v2_results):
        if (left.scene_id, left.scene_seed) != (right.scene_id, right.scene_seed):
            raise ValueError("Paired methods are not aligned to the same scenes.")

    both_success = sum(left.success and right.success for left, right in zip(v1_results, v2_results))
    v1_only = sum(left.success and not right.success for left, right in zip(v1_results, v2_results))
    v2_only = sum(not left.success and right.success for left, right in zip(v1_results, v2_results))
    both_fail = len(v1_results) - both_success - v1_only - v2_only
    success_differences = [
        float(right.success) - float(left.success)
        for left, right in zip(v1_results, v2_results)
    ]
    success_ci = _bootstrap_mean_ci(
        success_differences, bootstrap_samples, bootstrap_seed + 10_000
    )

    paired: Dict[str, Any] = {
        "difference_convention": "V2 minus V1; negative is better for cost metrics.",
        "success_contingency": {
            "both_success": both_success,
            "v1_only_success": v1_only,
            "v2_only_success": v2_only,
            "both_fail": both_fail,
        },
        "success_rate_difference_v2_minus_v1": statistics.fmean(success_differences),
        "success_rate_difference_paired_bootstrap_95_ci": list(success_ci),
        "mcnemar_exact_two_sided_p": _two_sided_binomial_pvalue(
            v2_only, v1_only + v2_only
        ),
        "all_scene_metrics": {},
        "both_success_metrics": {},
        "failure_penalty_sensitivity": [],
    }

    observed_max_sessions = max(
        (result.scan_sessions for result in list(v1_results) + list(v2_results)),
        default=1,
    )
    sensitivity_horizons = sorted(
        {
            horizon
            for horizon in (
                observed_max_sessions,
                10,
                12,
                20,
                40,
                failure_horizon,
            )
            if observed_max_sessions <= horizon <= failure_horizon
        }
    )
    for horizon in sensitivity_horizons:
        differences = [
            _metric_value(right, "failure_aware_scan_sessions", horizon)
            - _metric_value(left, "failure_aware_scan_sessions", horizon)
            for left, right in zip(v1_results, v2_results)
        ]
        paired["failure_penalty_sensitivity"].append(
            {
                "failure_horizon_sessions": horizon,
                "mean_difference_v2_minus_v1": statistics.fmean(differences),
            }
        )

    all_scene_metrics = (
        "failure_aware_scan_sessions",
        "scan_sessions",
        "recovery_count",
        "total_rotation_deg",
        "elapsed_rotation_time_s",
    )
    for index, metric in enumerate(all_scene_metrics):
        paired["all_scene_metrics"][metric] = _paired_metric(
            v1_results,
            v2_results,
            metric,
            failure_horizon,
            bootstrap_samples,
            bootstrap_seed + index,
            both_success_only=False,
        )

    both_success_metrics = (
        "scan_sessions",
        "recovery_count",
        "total_rotation_deg",
        "elapsed_rotation_time_s",
        "observation_count",
        "unique_observation_edges",
        "scanner_count",
    )
    for index, metric in enumerate(both_success_metrics):
        paired["both_success_metrics"][metric] = _paired_metric(
            v1_results,
            v2_results,
            metric,
            failure_horizon,
            bootstrap_samples,
            bootstrap_seed + 100 + index,
            both_success_only=True,
        )
    return paired
