"""Machine-readable outputs plus dependency-free SVG summaries."""

from __future__ import annotations

import csv
import hashlib
import html
import json
import math
from pathlib import Path
import shutil
from typing import Any, Dict, Iterable, List, Sequence, Tuple

from .experiment import ExperimentRun
from .model import GeneratorConfig, SensorConfig, SimulationConfig, SimulationResult
from .simulator import V1_FARTHEST, V2_SCORE


def _clean_json(value: Any) -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, dict):
        return {str(key): _clean_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean_json(item) for item in value]
    return value


def _canonical_json(value: Any) -> str:
    return json.dumps(
        _clean_json(value), ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )


def _write_json(path: Path, value: Any) -> None:
    path.write_text(
        json.dumps(
            _clean_json(value),
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )


def prepare_output_directory(output_dir: Path, overwrite: bool) -> None:
    if output_dir.exists() and any(output_dir.iterdir()):
        if not overwrite:
            raise FileExistsError(
                f"Output directory is not empty: {output_dir}. Use --overwrite explicitly."
            )
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)


def _trial_row(result: SimulationResult, failure_horizon: int) -> Dict[str, Any]:
    return {
        "scene_id": result.scene_id,
        "scene_seed": result.scene_seed,
        "method": result.method,
        "success": int(result.success),
        "termination_reason": result.termination_reason,
        "localized_count": result.localized_count,
        "scan_sessions": result.scan_sessions,
        "failure_aware_scan_sessions": (
            result.scan_sessions if result.success else failure_horizon + 1
        ),
        "recovery_count": result.recovery_count,
        "total_rotation_deg": result.total_rotation_deg,
        "elapsed_rotation_time_s": result.elapsed_rotation_time_s,
        "observation_count": result.observation_count,
        "unique_observation_edges": result.unique_observation_edges,
        "scanner_count": result.scanner_count,
        "scanner_switch_sequence": "->".join(map(str, result.scanner_switch_sequence)),
        "final_known": ",".join(map(str, result.final_known)),
        "final_scanned": ",".join(map(str, result.final_scanned)),
    }


def _write_trials_csv(
    path: Path, results: Sequence[SimulationResult], failure_horizon: int
) -> None:
    rows = [_trial_row(result, failure_horizon) for result in results]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _write_paired_csv(
    path: Path,
    v1_results: Sequence[SimulationResult],
    v2_results: Sequence[SimulationResult],
    failure_horizon: int,
) -> None:
    rows = []
    for left, right in zip(v1_results, v2_results):
        left_failure_aware = left.scan_sessions if left.success else failure_horizon + 1
        right_failure_aware = right.scan_sessions if right.success else failure_horizon + 1
        rows.append(
            {
                "scene_id": left.scene_id,
                "scene_seed": left.scene_seed,
                "v1_success": int(left.success),
                "v2_success": int(right.success),
                "success_delta_v2_minus_v1": int(right.success) - int(left.success),
                "v1_scan_sessions": left.scan_sessions,
                "v2_scan_sessions": right.scan_sessions,
                "scan_sessions_delta_v2_minus_v1": right.scan_sessions
                - left.scan_sessions,
                "failure_aware_scan_delta_v2_minus_v1": right_failure_aware
                - left_failure_aware,
                "recovery_delta_v2_minus_v1": right.recovery_count
                - left.recovery_count,
                "rotation_delta_deg_v2_minus_v1": right.total_rotation_deg
                - left.total_rotation_deg,
                "v1_termination": left.termination_reason,
                "v2_termination": right.termination_reason,
            }
        )
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _write_summary_csv(path: Path, summary: Dict[str, Any]) -> None:
    rows = []
    for method in (V1_FARTHEST, V2_SCORE):
        method_summary = summary["methods"][method]
        row = {
            "method": method,
            "trials": method_summary["trials"],
            "successes": method_summary["successes"],
            "success_rate": method_summary["success_rate"],
        }
        for metric in (
            "failure_aware_scan_sessions",
            "scan_sessions",
            "recovery_count",
            "total_rotation_deg",
            "elapsed_rotation_time_s",
            "observation_count",
        ):
            all_value = method_summary["metrics_all_scenes"][metric]["mean"]
            successful_value = method_summary["metrics_successful_scenes"][metric][
                "mean"
            ]
            row[f"all_mean_{metric}"] = all_value
            row[f"own_successful_mean_{metric}"] = successful_value
        rows.append(row)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _write_jsonl(path: Path, records: Iterable[Dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(_canonical_json(record) + "\n")


def _svg_text(x: float, y: float, text: str, size: int = 15, **attrs: str) -> str:
    extra = " ".join(f'{key.replace("_", "-")}="{html.escape(str(value))}"' for key, value in attrs.items())
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" {extra}>{html.escape(text)}</text>'


def _format_number(value: Any, digits: int = 2) -> str:
    if value is None or not isinstance(value, (int, float)) or not math.isfinite(value):
        return "n/a"
    return f"{value:.{digits}f}"


def write_summary_svg(path: Path, summary: Dict[str, Any]) -> None:
    width, height = 1120, 760
    colors = {V1_FARTHEST: "#4472C4", V2_SCORE: "#ED7D31"}
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#FAFBFD"/>',
        _svg_text(50, 48, "Six-car paired Monte Carlo: V1 vs V2", 26, font_weight="700", fill="#172033"),
        _svg_text(50, 75, "Pure geometry; identical scenes; lower cost is better", 14, fill="#5B6474"),
    ]

    # Success-rate panel.
    panel_x, panel_y, panel_w, panel_h = 50, 105, 1020, 180
    elements.append(
        f'<rect x="{panel_x}" y="{panel_y}" width="{panel_w}" height="{panel_h}" rx="12" fill="white" stroke="#DDE2EA"/>'
    )
    elements.append(_svg_text(panel_x + 22, panel_y + 32, "Success rate", 18, font_weight="700", fill="#172033"))
    bar_x, max_bar_w = panel_x + 190, 760
    for row, method in enumerate((V1_FARTHEST, V2_SCORE)):
        rate = summary["methods"][method]["success_rate"]
        y = panel_y + 63 + row * 50
        elements.append(_svg_text(panel_x + 22, y + 21, method, 14, fill="#30394A"))
        elements.append(f'<rect x="{bar_x}" y="{y}" width="{max_bar_w}" height="28" rx="5" fill="#EEF1F5"/>')
        elements.append(f'<rect x="{bar_x}" y="{y}" width="{max_bar_w * rate:.1f}" height="28" rx="5" fill="{colors[method]}"/>')
        elements.append(_svg_text(bar_x + max_bar_w + 12, y + 21, f"{100.0 * rate:.1f}%", 14, font_weight="700", fill="#172033"))

    # Four metric cards, successful-only (clearly labelled).
    metrics = [
        ("scan_sessions", "Scan sessions"),
        ("recovery_count", "Recovery rounds"),
        ("total_rotation_deg", "Total rotation (deg)"),
        ("elapsed_rotation_time_s", "Nominal rotation time (s)"),
    ]
    card_y, card_h, gap = 315, 220, 18
    card_w = (1020 - 3 * gap) / 4
    paired = summary["paired_comparison"]
    for index, (metric, label) in enumerate(metrics):
        x = 50 + index * (card_w + gap)
        elements.append(f'<rect x="{x:.1f}" y="{card_y}" width="{card_w:.1f}" height="{card_h}" rx="12" fill="white" stroke="#DDE2EA"/>')
        elements.append(_svg_text(x + 16, card_y + 30, label, 15, font_weight="700", fill="#172033"))
        paired_metric = paired["both_success_metrics"][metric]
        values = {
            V1_FARTHEST: paired_metric["v1_mean"],
            V2_SCORE: paired_metric["v2_mean"],
        }
        finite_values = [value for value in values.values() if isinstance(value, (int, float)) and math.isfinite(value)]
        max_value = max(finite_values) if finite_values else 1.0
        for row, method in enumerate((V1_FARTHEST, V2_SCORE)):
            y = card_y + 62 + row * 64
            value = values[method]
            ratio = value / max_value if max_value and math.isfinite(value) else 0.0
            elements.append(_svg_text(x + 16, y + 14, "V1" if row == 0 else "V2", 13, fill="#4F596B"))
            elements.append(f'<rect x="{x + 52:.1f}" y="{y}" width="{card_w - 70:.1f}" height="20" rx="4" fill="#EEF1F5"/>')
            elements.append(f'<rect x="{x + 52:.1f}" y="{y}" width="{(card_w - 70) * ratio:.1f}" height="20" rx="4" fill="{colors[method]}"/>')
            elements.append(_svg_text(x + 16, y + 42, _format_number(value), 18, font_weight="700", fill=colors[method]))
        elements.append(
            _svg_text(
                x + 16,
                card_y + 202,
                f"same {paired_metric['n_pairs']} both-success pairs",
                11,
                fill="#7B8494",
            )
        )

    scan_delta = paired["all_scene_metrics"]["failure_aware_scan_sessions"]
    recovery_delta = paired["both_success_metrics"]["recovery_count"]
    elements.append(f'<rect x="50" y="565" width="1020" height="145" rx="12" fill="#172033"/>')
    elements.append(_svg_text(72, 598, "Paired differences (V2 - V1)", 18, font_weight="700", fill="white"))
    elements.append(_svg_text(72, 632, f"Failure-aware scan sessions: {_format_number(scan_delta['mean_difference_v2_minus_v1'])}  |  95% bootstrap CI [{_format_number(scan_delta['paired_bootstrap_95_ci'][0])}, {_format_number(scan_delta['paired_bootstrap_95_ci'][1])}]", 14, fill="#E9EDF4"))
    elements.append(_svg_text(72, 660, f"Recovery rounds (both success): {_format_number(recovery_delta['mean_difference_v2_minus_v1'])}  |  V2 better/tie/worse = {recovery_delta['v2_better']}/{recovery_delta['ties']}/{recovery_delta['v2_worse']}", 14, fill="#E9EDF4"))
    contingency = paired["success_contingency"]
    elements.append(_svg_text(72, 688, f"Success pairs: both {contingency['both_success']}, V1-only {contingency['v1_only_success']}, V2-only {contingency['v2_only_success']}, neither {contingency['both_fail']}", 14, fill="#E9EDF4"))
    elements.append(_svg_text(50, 740, "Nominal time uses configured angular speeds; it is not a hardware timing claim.", 12, fill="#6D7686"))
    elements.append("</svg>")
    path.write_text("\n".join(elements) + "\n", encoding="utf-8")


def write_scene_svg(
    path: Path,
    run: ExperimentRun,
    generator: GeneratorConfig,
) -> None:
    scene = run.scenes[0]
    results = (run.v1_results[0], run.v2_results[0])
    width, height = 1120, 580
    panel_size = 430
    panel_origins = ((70, 90), (620, 90))
    colors = ["#4472C4", "#ED7D31", "#70AD47", "#A64D79", "#5B9BD5", "#FFC000"]
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#FAFBFD"/>',
        _svg_text(50, 45, f"Scene {scene.scene_id} replay (seed {scene.scene_seed})", 24, font_weight="700", fill="#172033"),
    ]
    robots = scene.by_id()
    for (origin_x, origin_y), result in zip(panel_origins, results):
        elements.append(f'<rect x="{origin_x}" y="{origin_y}" width="{panel_size}" height="{panel_size}" fill="white" stroke="#AAB2C0"/>')
        elements.append(_svg_text(origin_x, origin_y - 18, result.method, 17, font_weight="700", fill="#172033"))
        scale = panel_size / generator.world_size_m

        first_seen_edges: Dict[Tuple[int, int], int] = {}
        for session in result.sessions:
            for observation in session.detected:
                edge = tuple(sorted((observation.scanner_id, observation.target_id)))
                first_seen_edges.setdefault(edge, session.session_index)
        for (left_id, right_id), session_index in first_seen_edges.items():
            left, right = robots[left_id], robots[right_id]
            x1 = origin_x + left.x_m * scale
            y1 = origin_y + panel_size - left.y_m * scale
            x2 = origin_x + right.x_m * scale
            y2 = origin_y + panel_size - right.y_m * scale
            elements.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#B8C0CC" stroke-width="2"/>')
            elements.append(_svg_text((x1 + x2) / 2, (y1 + y2) / 2 - 4, f"s{session_index}", 10, fill="#697386"))

        for robot_id, robot in robots.items():
            x = origin_x + robot.x_m * scale
            y = origin_y + panel_size - robot.y_m * scale
            heading_rad = math.radians(robot.heading_deg)
            arrow_x = x + 25 * math.cos(heading_rad)
            arrow_y = y - 25 * math.sin(heading_rad)
            elements.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{arrow_x:.1f}" y2="{arrow_y:.1f}" stroke="{colors[robot_id - 1]}" stroke-width="4" stroke-linecap="round"/>')
            elements.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="15" fill="{colors[robot_id - 1]}" stroke="white" stroke-width="2"/>')
            elements.append(_svg_text(x - 5, y + 5, str(robot_id), 14, font_weight="700", fill="white"))
        sequence = " -> ".join(map(str, result.scanner_switch_sequence))
        status = "SUCCESS" if result.success else f"FAIL: {result.termination_reason}"
        elements.append(_svg_text(origin_x, origin_y + panel_size + 28, f"Scanner path: {sequence}", 13, fill="#30394A"))
        elements.append(_svg_text(origin_x, origin_y + panel_size + 50, f"{status}; scans={result.scan_sessions}, recoveries={result.recovery_count}", 13, font_weight="700", fill="#30394A"))
    elements.append("</svg>")
    path.write_text("\n".join(elements) + "\n", encoding="utf-8")


def write_experiment_outputs(
    output_dir: Path,
    run: ExperimentRun,
    sensor: SensorConfig,
    generator: GeneratorConfig,
    simulation: SimulationConfig,
    master_seed: int,
) -> None:
    all_results = run.v1_results + run.v2_results
    _write_json(output_dir / "summary.json", run.summary)
    _write_json(
        output_dir / "resolved_config.json",
        {
            "master_seed": master_seed,
            "sensor": sensor.to_dict(),
            "generator": generator.to_dict(),
            "simulation": simulation.to_dict(),
        },
    )
    _write_jsonl(output_dir / "scenes.jsonl", (scene.to_dict() for scene in run.scenes))
    _write_jsonl(
        output_dir / "sessions.jsonl",
        (
            {
                "scene_id": result.scene_id,
                "scene_seed": result.scene_seed,
                "method": result.method,
                **session.to_dict(),
            }
            for result in all_results
            for session in result.sessions
        ),
    )
    _write_jsonl(
        output_dir / "failures.jsonl",
        (
            result.to_dict(include_sessions=False)
            for result in all_results
            if not result.success
        ),
    )
    _write_trials_csv(
        output_dir / "trial_metrics.csv", all_results, simulation.max_scan_sessions
    )
    _write_paired_csv(
        output_dir / "paired_comparison.csv",
        run.v1_results,
        run.v2_results,
        simulation.max_scan_sessions,
    )
    _write_summary_csv(output_dir / "summary.csv", run.summary)
    write_summary_svg(output_dir / "summary.svg", run.summary)
    write_scene_svg(output_dir / "scene_0001.svg", run, generator)

    config_hash = hashlib.sha256(
        _canonical_json(run.summary["config"]).encode("utf-8")
    ).hexdigest()
    scenes_hash = hashlib.sha256(
        "\n".join(_canonical_json(scene.to_dict()) for scene in run.scenes).encode(
            "utf-8"
        )
    ).hexdigest()
    package_dir = Path(__file__).resolve().parent
    source_hasher = hashlib.sha256()
    for source_path in sorted(package_dir.glob("*.py")):
        source_hasher.update(source_path.name.encode("utf-8"))
        source_hasher.update(source_path.read_bytes())
    source_hash = source_hasher.hexdigest()
    files = sorted(path.name for path in output_dir.iterdir() if path.is_file())
    artifact_hashes = {
        file_name: hashlib.sha256((output_dir / file_name).read_bytes()).hexdigest()
        for file_name in files
    }
    _write_json(
        output_dir / "manifest.json",
        {
            "schema_version": "1.1",
            "session_schema_version": "1.1",
            "complete": True,
            "config_sha256": config_hash,
            "scenes_sha256": scenes_hash,
            "package_source_sha256": source_hash,
            "artifact_sha256": artifact_hashes,
            "files": files + ["manifest.json"],
        },
    )


def terminal_summary(summary: Dict[str, Any]) -> str:
    lines = []
    lines.append("Paired six-car Monte Carlo summary")
    lines.append("=" * 38)
    for method in (V1_FARTHEST, V2_SCORE):
        method_summary = summary["methods"][method]
        lines.append(
            f"{method:12s} success={100 * method_summary['success_rate']:6.2f}% "
            f"({method_summary['successes']}/{method_summary['trials']})"
        )
    paired = summary["paired_comparison"]
    both_scan = paired["both_success_metrics"]["scan_sessions"]
    both_recovery = paired["both_success_metrics"]["recovery_count"]
    both_rotation = paired["both_success_metrics"]["total_rotation_deg"]
    lines.append("")
    lines.append(
        f"Same both-success pairs (n={both_scan['n_pairs']}):"
    )
    lines.append(
        f"  scan sessions:       V1={both_scan['v1_mean']:.3f}, "
        f"V2={both_scan['v2_mean']:.3f}, "
        f"delta={both_scan['mean_difference_v2_minus_v1']:.3f}"
    )
    lines.append(
        f"  recovery rounds:     V1={both_recovery['v1_mean']:.3f}, "
        f"V2={both_recovery['v2_mean']:.3f}, "
        f"delta={both_recovery['mean_difference_v2_minus_v1']:.3f}"
    )
    lines.append(
        f"  total rotation:      V1={both_rotation['v1_mean']:.1f}, "
        f"V2={both_rotation['v2_mean']:.1f}, "
        f"delta={both_rotation['mean_difference_v2_minus_v1']:.1f} deg"
    )
    scan = paired["all_scene_metrics"]["failure_aware_scan_sessions"]
    lines.append("")
    lines.append("Paired deltas use V2 - V1 (negative cost is better):")
    lines.append(
        "  failure-aware scans: "
        f"{scan['mean_difference_v2_minus_v1']:.3f} "
        f"95% CI [{scan['paired_bootstrap_95_ci'][0]:.3f}, "
        f"{scan['paired_bootstrap_95_ci'][1]:.3f}]"
    )
    contingency = paired["success_contingency"]
    lines.append(
        "  success pairs:       "
        f"both={contingency['both_success']}, "
        f"V1-only={contingency['v1_only_success']}, "
        f"V2-only={contingency['v2_only_success']}, "
        f"neither={contingency['both_fail']}"
    )
    return "\n".join(lines)
