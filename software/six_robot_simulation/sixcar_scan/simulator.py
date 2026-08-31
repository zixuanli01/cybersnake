"""V1/V2 scan state machines."""

from __future__ import annotations

import math
from typing import Dict, Iterable, List, Sequence, Set, Tuple

from .geometry import scan_all_targets
from .model import (
    Observation,
    RobotPose,
    ScanSession,
    Scene,
    ScoreBreakdown,
    SensorConfig,
    SimulationConfig,
    SimulationResult,
    clamp,
)


V1_FARTHEST = "V1_FARTHEST"
V2_SCORE = "V2_SCORE"
SUPPORTED_METHODS = (V1_FARTHEST, V2_SCORE)


def _distance(a: RobotPose, b: RobotPose) -> float:
    return math.hypot(a.x_m - b.x_m, a.y_m - b.y_m)


def _state_signature(
    scanner_id: int,
    scanned: Set[int],
    known: Set[int],
    headings_deg: Dict[int, float],
) -> Tuple[object, ...]:
    # With identical, opposite left/right Markers, vehicle-level visibility has
    # a 180-degree period. Using modulo 180 prevents two redundant recovery
    # rounds for the default delta=90 degrees.
    normalized_headings = tuple(
        (robot_id, round(headings_deg[robot_id] % 180.0, 9))
        for robot_id in sorted(headings_deg)
    )
    return (
        scanner_id,
        tuple(sorted(scanned)),
        tuple(sorted(known)),
        normalized_headings,
    )


def _confidence_for_target(
    target_id: int,
    quality_by_observer_target: Dict[Tuple[int, int], float],
) -> float:
    """Fuse distinct observers without double-counting repeated retry frames."""
    complement = 1.0
    for (observer_id, observed_id), quality in quality_by_observer_target.items():
        if observed_id == target_id:
            complement *= 1.0 - quality
    return 1.0 - complement


def score_v2_candidates(
    candidate_ids: Sequence[int],
    robots: Dict[int, RobotPose],
    scanned: Set[int],
    known: Set[int],
    confidence_by_robot: Dict[int, float],
    sensor: SensorConfig,
    config: SimulationConfig,
) -> List[ScoreBreakdown]:
    """Compute normalized D/C/F scores using the currently known geometry."""
    centroid_x = sum(robots[robot_id].x_m for robot_id in known) / len(known)
    centroid_y = sum(robots[robot_id].y_m for robot_id in known) / len(known)
    weight_d, weight_c, weight_f = config.normalized_weights
    scores = []
    for candidate_id in sorted(candidate_ids):
        candidate = robots[candidate_id]
        novelty = min(_distance(candidate, robots[robot_id]) for robot_id in scanned)
        frontier = math.hypot(candidate.x_m - centroid_x, candidate.y_m - centroid_y)
        novelty_normalized = clamp(novelty / sensor.max_range_m, 0.0, 1.0)
        frontier_normalized = clamp(frontier / sensor.max_range_m, 0.0, 1.0)
        confidence = clamp(confidence_by_robot.get(candidate_id, 0.0), 0.0, 1.0)
        total = (
            weight_d * novelty_normalized
            + weight_c * confidence
            + weight_f * frontier_normalized
        )
        scores.append(
            ScoreBreakdown(
                candidate_id=candidate_id,
                spatial_novelty_m=novelty,
                spatial_novelty_normalized=novelty_normalized,
                localization_confidence=confidence,
                frontier_distance_m=frontier,
                frontier_normalized=frontier_normalized,
                total_score=total,
            )
        )
    return scores


def _score_v1_candidates(
    candidate_ids: Sequence[int],
    observations: Sequence[Observation],
    sensor: SensorConfig,
) -> List[ScoreBreakdown]:
    observations_by_target = {item.target_id: item for item in observations}
    return [
        ScoreBreakdown(
            candidate_id=candidate_id,
            spatial_novelty_m=observations_by_target[candidate_id].distance_m,
            spatial_novelty_normalized=clamp(
                observations_by_target[candidate_id].distance_m / sensor.max_range_m,
                0.0,
                1.0,
            ),
            localization_confidence=observations_by_target[candidate_id].confidence,
            frontier_distance_m=0.0,
            frontier_normalized=0.0,
            total_score=observations_by_target[candidate_id].distance_m,
        )
        for candidate_id in sorted(candidate_ids)
    ]


def _choose_candidate(
    method: str,
    scores: Sequence[ScoreBreakdown],
) -> int:
    if not scores:
        raise ValueError("Cannot choose from an empty candidate list.")
    # Stable tie-breaking: larger score first, then smaller robot ID.
    return max(scores, key=lambda item: (item.total_score, -item.candidate_id)).candidate_id


def simulate(
    scene: Scene,
    method: str,
    sensor: SensorConfig,
    config: SimulationConfig,
) -> SimulationResult:
    """Run one deterministic scan-selection method on one fixed scene."""
    if method not in SUPPORTED_METHODS:
        raise ValueError(f"Unsupported method {method!r}; choose from {SUPPORTED_METHODS}.")
    sensor.validate()
    robots = scene.by_id()
    if sorted(robots) != list(range(1, len(robots) + 1)):
        raise ValueError("Robot IDs must be contiguous and start at 1.")
    config.validate(len(robots))

    current_scanner = config.initial_scanner_id
    headings_deg = {
        robot_id: robot.heading_deg % 360.0 for robot_id, robot in robots.items()
    }
    all_robot_ids = set(robots)
    known: Set[int] = {current_scanner}
    scanned: Set[int] = set()
    confidence_by_robot = {robot_id: 0.0 for robot_id in robots}
    confidence_by_robot[current_scanner] = 1.0
    quality_by_observer_target: Dict[Tuple[int, int], float] = {}
    sessions: List[ScanSession] = []
    observed_edges: Set[Tuple[int, int]] = set()
    scanner_switch_sequence = [current_scanner]
    failure_signatures: Set[Tuple[object, ...]] = set()

    recovery_count = 0
    total_rotation_deg = 0.0
    elapsed_time_s = 0.0
    termination_reason = "max_scan_sessions"

    while len(sessions) < config.max_scan_sessions:
        session_index = len(sessions) + 1
        scanned_before = sorted(scanned)
        scanner_heading_before = headings_deg[current_scanner]
        scanned.add(current_scanner)

        observations = scan_all_targets(
            scanner_id=current_scanner,
            robots=robots,
            headings_deg=headings_deg,
            sensor=sensor,
        )
        total_rotation_deg += 360.0
        elapsed_time_s += 360.0 / config.scan_angular_speed_deg_s

        known_before = set(known)
        for observation in observations:
            known.add(observation.target_id)
            observation_key = (observation.scanner_id, observation.target_id)
            quality_by_observer_target[observation_key] = max(
                quality_by_observer_target.get(observation_key, 0.0),
                observation.confidence,
            )
            if observation.target_id != config.initial_scanner_id:
                confidence_by_robot[observation.target_id] = _confidence_for_target(
                    observation.target_id, quality_by_observer_target
                )
            observed_edges.add(
                tuple(sorted((observation.scanner_id, observation.target_id)))
            )
        newly_localized = sorted(known - known_before)
        candidates = sorted(
            observation.target_id
            for observation in observations
            if observation.target_id not in scanned
        )

        if method == V1_FARTHEST:
            scores = _score_v1_candidates(candidates, observations, sensor)
        else:
            # Pass only localized poses into the policy-facing scoring function;
            # hidden robots are deliberately absent from this view.
            localized_robots = {robot_id: robots[robot_id] for robot_id in known}
            scores = score_v2_candidates(
                candidate_ids=candidates,
                robots=localized_robots,
                scanned=scanned,
                known=known,
                confidence_by_robot=confidence_by_robot,
                sensor=sensor,
                config=config,
            )

        selected_next_scanner = None
        if known == all_robot_ids:
            outcome = "complete"
            termination_reason = "all_robots_localized"
        elif candidates:
            outcome = "expansion_success"
            selected_next_scanner = _choose_candidate(method, scores)
        else:
            outcome = "expansion_failure"

        session = ScanSession(
            session_index=session_index,
            scanner_id=current_scanner,
            scanner_heading_before_deg=scanner_heading_before,
            scanned_before=scanned_before,
            scanned_after=sorted(scanned),
            detected=observations,
            newly_localized=newly_localized,
            known_after=sorted(known),
            candidates=candidates,
            candidate_scores=scores,
            selected_next_scanner=selected_next_scanner,
            outcome=outcome,
            recovery_count_before=recovery_count,
        )

        if outcome == "complete":
            sessions.append(session)
            break

        if outcome == "expansion_success":
            sessions.append(session)
            if session_index >= config.max_scan_sessions:
                session.outcome = "expansion_success_max_sessions"
                termination_reason = "max_scan_sessions"
                break
            current_scanner = int(selected_next_scanner)
            scanner_switch_sequence.append(current_scanner)
            failure_signatures.clear()
            continue

        # Expansion failure: if no further scan can be executed, do not rotate
        # the other vehicles pointlessly.
        if session_index >= config.max_scan_sessions:
            session.outcome = "expansion_failure_max_sessions"
            sessions.append(session)
            termination_reason = "max_scan_sessions"
            break

        failure_signature = _state_signature(
            current_scanner, scanned, known, headings_deg
        )
        if failure_signature in failure_signatures:
            session.outcome = "expansion_failure_repeated_state"
            sessions.append(session)
            termination_reason = "recovery_cycle"
            break
        failure_signatures.add(failure_signature)

        adjustment_order = sorted(all_robot_ids - {current_scanner})
        next_headings = dict(headings_deg)
        for robot_id in adjustment_order:
            next_headings[robot_id] = (
                next_headings[robot_id] + config.recovery_delta_deg
            ) % 360.0
        prospective_signature = _state_signature(
            current_scanner, scanned, known, next_headings
        )
        if prospective_signature in failure_signatures:
            # Do not execute an adjustment already known to return to a failed
            # vehicle-level visibility phase.
            session.outcome = "expansion_failure_recovery_cycle"
            sessions.append(session)
            termination_reason = "recovery_cycle"
            break

        recovery_count += 1
        recovery_rotation = len(adjustment_order) * config.recovery_delta_deg
        total_rotation_deg += recovery_rotation
        elapsed_time_s += recovery_rotation / config.recovery_angular_speed_deg_s

        session.recovery_performed = True
        session.recovery_delta_deg = config.recovery_delta_deg
        session.recovery_adjustment_order = adjustment_order
        session.headings_after_recovery_deg = {
            robot_id: next_headings[robot_id] for robot_id in sorted(next_headings)
        }

        headings_deg = next_headings
        sessions.append(session)

    success = known == all_robot_ids
    return SimulationResult(
        method=method,
        scene_id=scene.scene_id,
        scene_seed=scene.scene_seed,
        success=success,
        termination_reason=termination_reason,
        localized_count=len(known),
        scan_sessions=len(sessions),
        recovery_count=recovery_count,
        total_rotation_deg=total_rotation_deg,
        elapsed_rotation_time_s=elapsed_time_s,
        observation_count=sum(len(session.detected) for session in sessions),
        unique_observation_edges=len(observed_edges),
        scanner_count=len(scanned),
        scanner_switch_sequence=scanner_switch_sequence,
        final_known=sorted(known),
        final_scanned=sorted(scanned),
        sessions=sessions,
    )
