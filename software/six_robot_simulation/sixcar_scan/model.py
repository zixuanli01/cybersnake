"""Data models and small numerical helpers for the scan simulation."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import math
from typing import Any, Dict, List, Optional, Tuple


def clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def wrap_degrees(angle_deg: float) -> float:
    """Wrap an angle to [-180, 180)."""
    return (angle_deg + 180.0) % 360.0 - 180.0


@dataclass(frozen=True)
class RobotPose:
    robot_id: int
    x_m: float
    y_m: float
    heading_deg: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Scene:
    scene_id: int
    scene_seed: int
    robots: Tuple[RobotPose, ...]

    def by_id(self) -> Dict[int, RobotPose]:
        return {robot.robot_id: robot for robot in self.robots}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "scene_id": self.scene_id,
            "scene_seed": self.scene_seed,
            "robots": [robot.to_dict() for robot in self.robots],
        }


@dataclass(frozen=True)
class SensorConfig:
    min_range_m: float = 0.10
    max_range_m: float = 1.05
    marker_max_incidence_deg: float = 65.0

    def validate(self) -> None:
        if not all(
            math.isfinite(value)
            for value in (
                self.min_range_m,
                self.max_range_m,
                self.marker_max_incidence_deg,
            )
        ):
            raise ValueError("Sensor parameters must be finite.")
        if not 0.0 < self.min_range_m < self.max_range_m:
            raise ValueError("Require 0 < min_range_m < max_range_m.")
        if not 0.0 < self.marker_max_incidence_deg < 90.0:
            raise ValueError("marker_max_incidence_deg must be in (0, 90).")

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class GeneratorConfig:
    n_robots: int = 6
    world_size_m: float = 2.0
    boundary_margin_m: float = 0.10
    min_separation_m: float = 0.22
    require_range_connected: bool = True
    max_layout_attempts: int = 20_000

    def validate(self, sensor: SensorConfig) -> None:
        if not all(
            math.isfinite(value)
            for value in (
                self.world_size_m,
                self.boundary_margin_m,
                self.min_separation_m,
            )
        ):
            raise ValueError("Generator parameters must be finite.")
        if self.n_robots < 2:
            raise ValueError("n_robots must be at least 2.")
        if self.world_size_m <= 0.0:
            raise ValueError("world_size_m must be positive.")
        if not 0.0 <= self.boundary_margin_m < self.world_size_m / 2.0:
            raise ValueError("boundary_margin_m leaves no usable world area.")
        if self.min_separation_m <= 0.0:
            raise ValueError("min_separation_m must be positive.")
        if self.min_separation_m < sensor.min_range_m:
            raise ValueError("min_separation_m should be >= sensor.min_range_m.")
        if self.max_layout_attempts < 1:
            raise ValueError("max_layout_attempts must be positive.")

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SimulationConfig:
    initial_scanner_id: int = 1
    recovery_delta_deg: float = 90.0
    # For six robots, symmetric side Markers and delta=90 deg, each Scanner has
    # two distinct visibility phases, so 6 * 2 = 12 is a physical safety budget.
    max_scan_sessions: int = 12
    scan_angular_speed_deg_s: float = 30.0
    recovery_angular_speed_deg_s: float = 45.0
    weight_spatial_novelty: float = 0.5
    weight_confidence: float = 0.3
    weight_frontier: float = 0.2

    def validate(self, n_robots: int) -> None:
        numeric_values = (
            self.recovery_delta_deg,
            self.scan_angular_speed_deg_s,
            self.recovery_angular_speed_deg_s,
            self.weight_spatial_novelty,
            self.weight_confidence,
            self.weight_frontier,
        )
        if not all(math.isfinite(value) for value in numeric_values):
            raise ValueError("Simulation parameters and V2 weights must be finite.")
        if not 1 <= self.initial_scanner_id <= n_robots:
            raise ValueError("initial_scanner_id is outside the robot ID range.")
        if self.recovery_delta_deg <= 0.0:
            raise ValueError("recovery_delta_deg must be positive.")
        if self.max_scan_sessions < 1:
            raise ValueError("max_scan_sessions must be positive.")
        if self.scan_angular_speed_deg_s <= 0.0:
            raise ValueError("scan_angular_speed_deg_s must be positive.")
        if self.recovery_angular_speed_deg_s <= 0.0:
            raise ValueError("recovery_angular_speed_deg_s must be positive.")
        weights = (
            self.weight_spatial_novelty,
            self.weight_confidence,
            self.weight_frontier,
        )
        if any(weight < 0.0 for weight in weights) or sum(weights) <= 0.0:
            raise ValueError("V2 weights must be non-negative with a positive sum.")

    @property
    def normalized_weights(self) -> Tuple[float, float, float]:
        total = (
            self.weight_spatial_novelty
            + self.weight_confidence
            + self.weight_frontier
        )
        return (
            self.weight_spatial_novelty / total,
            self.weight_confidence / total,
            self.weight_frontier / total,
        )

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result["normalized_weights"] = list(self.normalized_weights)
        return result


@dataclass(frozen=True)
class Observation:
    scanner_id: int
    target_id: int
    distance_m: float
    relative_x_right_m: float
    relative_y_forward_m: float
    relative_heading_deg: float
    marker_side: str
    marker_incidence_deg: float
    range_quality: float
    angle_quality: float
    confidence: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ScoreBreakdown:
    candidate_id: int
    spatial_novelty_m: float
    spatial_novelty_normalized: float
    localization_confidence: float
    frontier_distance_m: float
    frontier_normalized: float
    total_score: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ScanSession:
    session_index: int
    scanner_id: int
    scanner_heading_before_deg: float
    scanned_before: List[int]
    scanned_after: List[int]
    detected: List[Observation]
    newly_localized: List[int]
    known_after: List[int]
    candidates: List[int]
    candidate_scores: List[ScoreBreakdown]
    selected_next_scanner: Optional[int]
    outcome: str
    recovery_count_before: int
    recovery_performed: bool = False
    recovery_delta_deg: float = 0.0
    recovery_adjustment_order: List[int] = field(default_factory=list)
    headings_after_recovery_deg: Dict[int, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_index": self.session_index,
            "scanner_id": self.scanner_id,
            "scanner_heading_before_deg": self.scanner_heading_before_deg,
            "scanned_before": self.scanned_before,
            "scanned_after": self.scanned_after,
            "detected": [observation.to_dict() for observation in self.detected],
            "newly_localized": self.newly_localized,
            "known_after": self.known_after,
            "candidates": self.candidates,
            "candidate_scores": [score.to_dict() for score in self.candidate_scores],
            "selected_next_scanner": self.selected_next_scanner,
            "outcome": self.outcome,
            "recovery_count_before": self.recovery_count_before,
            "recovery_performed": self.recovery_performed,
            "recovery_delta_deg": self.recovery_delta_deg,
            "recovery_adjustment_order": self.recovery_adjustment_order,
            "headings_after_recovery_deg": self.headings_after_recovery_deg,
        }


@dataclass
class SimulationResult:
    method: str
    scene_id: int
    scene_seed: int
    success: bool
    termination_reason: str
    localized_count: int
    scan_sessions: int
    recovery_count: int
    total_rotation_deg: float
    elapsed_rotation_time_s: float
    observation_count: int
    unique_observation_edges: int
    scanner_count: int
    scanner_switch_sequence: List[int]
    final_known: List[int]
    final_scanned: List[int]
    sessions: List[ScanSession]

    def to_dict(self, include_sessions: bool = True) -> Dict[str, Any]:
        result: Dict[str, Any] = {
            "method": self.method,
            "scene_id": self.scene_id,
            "scene_seed": self.scene_seed,
            "success": self.success,
            "termination_reason": self.termination_reason,
            "localized_count": self.localized_count,
            "scan_sessions": self.scan_sessions,
            "recovery_count": self.recovery_count,
            "total_rotation_deg": self.total_rotation_deg,
            "elapsed_rotation_time_s": self.elapsed_rotation_time_s,
            "observation_count": self.observation_count,
            "unique_observation_edges": self.unique_observation_edges,
            "scanner_count": self.scanner_count,
            "scanner_switch_sequence": self.scanner_switch_sequence,
            "final_known": self.final_known,
            "final_scanned": self.final_scanned,
        }
        if include_sessions:
            result["sessions"] = [session.to_dict() for session in self.sessions]
        return result


def euclidean_distance(a: RobotPose, b: RobotPose) -> float:
    return math.hypot(a.x_m - b.x_m, a.y_m - b.y_m)
