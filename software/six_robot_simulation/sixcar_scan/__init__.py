"""Six-car active scanner-selection simulation."""

from .model import (
    GeneratorConfig,
    RobotPose,
    Scene,
    SensorConfig,
    SimulationConfig,
    SimulationResult,
)
from .scene import generate_scenes
from .simulator import simulate

__all__ = [
    "GeneratorConfig",
    "RobotPose",
    "Scene",
    "SensorConfig",
    "SimulationConfig",
    "SimulationResult",
    "generate_scenes",
    "simulate",
]

__version__ = "0.1.0"
