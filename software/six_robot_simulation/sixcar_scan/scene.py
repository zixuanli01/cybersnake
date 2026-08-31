"""Random paired-scene generation."""

from __future__ import annotations

import math
import random
from typing import List, Sequence, Tuple

from .model import GeneratorConfig, RobotPose, Scene, SensorConfig


def _range_graph_connected(
    positions: Sequence[Tuple[float, float]], max_range_m: float
) -> bool:
    visited = {0}
    frontier = [0]
    while frontier:
        source = frontier.pop()
        source_x, source_y = positions[source]
        for target, (target_x, target_y) in enumerate(positions):
            if target in visited:
                continue
            if math.hypot(target_x - source_x, target_y - source_y) <= max_range_m:
                visited.add(target)
                frontier.append(target)
    return len(visited) == len(positions)


def _sample_positions(
    rng: random.Random,
    generator: GeneratorConfig,
    sensor: SensorConfig,
) -> List[Tuple[float, float]]:
    lower = generator.boundary_margin_m
    upper = generator.world_size_m - generator.boundary_margin_m

    for _layout_attempt in range(generator.max_layout_attempts):
        positions: List[Tuple[float, float]] = []
        placement_failed = False
        for _robot_index in range(generator.n_robots):
            for _placement_attempt in range(2_000):
                candidate = (rng.uniform(lower, upper), rng.uniform(lower, upper))
                if all(
                    math.hypot(candidate[0] - x_m, candidate[1] - y_m)
                    >= generator.min_separation_m
                    for x_m, y_m in positions
                ):
                    positions.append(candidate)
                    break
            else:
                placement_failed = True
                break
        if placement_failed:
            continue
        if generator.require_range_connected and not _range_graph_connected(
            positions, sensor.max_range_m
        ):
            continue
        return positions

    raise RuntimeError(
        "Could not generate a valid layout. Relax min separation/connectivity "
        "or enlarge the sensing range."
    )


def generate_scene(
    scene_id: int,
    scene_seed: int,
    generator: GeneratorConfig,
    sensor: SensorConfig,
) -> Scene:
    sensor.validate()
    generator.validate(sensor)
    rng = random.Random(scene_seed)
    positions = _sample_positions(rng, generator, sensor)
    # Decouple robot ID from rejection-sampling insertion order.
    rng.shuffle(positions)
    robots = tuple(
        RobotPose(
            robot_id=index + 1,
            x_m=position[0],
            y_m=position[1],
            heading_deg=rng.uniform(0.0, 360.0),
        )
        for index, position in enumerate(positions)
    )
    return Scene(scene_id=scene_id, scene_seed=scene_seed, robots=robots)


def generate_scenes(
    count: int,
    master_seed: int,
    generator: GeneratorConfig,
    sensor: SensorConfig,
) -> List[Scene]:
    if count < 1:
        raise ValueError("Scene count must be positive.")
    master_rng = random.Random(master_seed)
    scenes = []
    for scene_id in range(1, count + 1):
        scene_seed = master_rng.randrange(0, 2**63)
        scenes.append(
            generate_scene(
                scene_id=scene_id,
                scene_seed=scene_seed,
                generator=generator,
                sensor=sensor,
            )
        )
    return scenes
