"""Seeded sector-depth fixtures, not physically realistic rendered scenes."""

import math
from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np

from echotouch.input import Frame


@dataclass(frozen=True)
class Obstacle:
    sector: int = 0
    initial_distance_m: float = 3.0
    velocity_m_s: float = -0.5


@dataclass(frozen=True)
class Truth:
    sector: int
    distance_m: float


@dataclass(frozen=True)
class Scene:
    frames: int = 60
    dt_s: float = 0.1
    seed: int = 7
    noise_std_m: float = 0.0
    dropout_probability: float = 0.0
    obstacles: tuple[Obstacle, ...] = (Obstacle(),)

    def __post_init__(self) -> None:
        if not isinstance(self.frames, int) or self.frames <= 0:
            raise ValueError("frames must be a positive integer")
        if not math.isfinite(self.dt_s) or self.dt_s <= 0:
            raise ValueError("dt_s must be positive")
        if not math.isfinite(self.noise_std_m) or self.noise_std_m < 0:
            raise ValueError("noise must be nonnegative")
        if not math.isfinite(self.dropout_probability) or not 0 <= self.dropout_probability <= 1:
            raise ValueError("dropout_probability must be in [0, 1]")
        for obstacle in self.obstacles:
            if not isinstance(obstacle.sector, int) or not 0 <= obstacle.sector < 4:
                raise ValueError("sector must be 0..3")
            if not math.isfinite(obstacle.initial_distance_m) or obstacle.initial_distance_m <= 0:
                raise ValueError("initial distance must be positive")
            if not math.isfinite(obstacle.velocity_m_s):
                raise ValueError("velocity must be finite")


class SyntheticSource:
    def __init__(self, scene: Scene) -> None:
        self.scene = scene

    def truth(self, timestamp_s: float) -> tuple[Truth, ...]:
        """Evaluation-only metadata; clamped at 5cm, no collision physics."""
        return tuple(
            Truth(o.sector, max(0.05, o.initial_distance_m + o.velocity_m_s * timestamp_s))
            for o in self.scene.obstacles
        )

    def __iter__(self) -> Iterator[Frame]:
        rng = np.random.default_rng(self.scene.seed)
        for index in range(self.scene.frames):
            timestamp = index * self.scene.dt_s
            depth = np.full((12, 16), 8.0, dtype=np.float32)
            rgb = np.zeros((12, 16, 3), dtype=np.uint8)
            for truth in self.truth(timestamp):
                region = slice(truth.sector * 4, (truth.sector + 1) * 4)
                depth[:, region] = np.minimum(depth[:, region], truth.distance_m)
                rgb[:, region, 0] = 180
            depth += rng.normal(0, self.scene.noise_std_m, depth.shape).astype(np.float32)
            missing = rng.random(depth.shape) < self.scene.dropout_probability
            depth[missing] = np.nan
            confidence = np.where(missing, 0.0, 1.0).astype(np.float32)
            yield Frame(timestamp, rgb, depth, confidence)
