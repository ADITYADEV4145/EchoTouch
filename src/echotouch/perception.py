"""Interpretable depth reduction only; no detector, tracking or calibrated uncertainty."""

from dataclasses import dataclass

import numpy as np

from echotouch.config import Config
from echotouch.input import Frame


@dataclass(frozen=True)
class Observation:
    sector: int
    distance_m: float | None
    valid_fraction: float


def observe(frame: Frame, config: Config) -> tuple[Observation, ...]:
    if frame.depth_m.shape[1] < 4:
        raise ValueError("four sectors require width >= 4")
    observations = []
    for sector, indices in enumerate(np.array_split(np.arange(frame.depth_m.shape[1]), 4)):
        depth = frame.depth_m[:, indices]
        valid = (
            np.isfinite(depth)
            & (depth > 0)
            & (frame.confidence[:, indices] >= config.min_confidence)
        )
        coverage = float(valid.mean())
        distance = float(depth[valid].min()) if coverage >= config.min_valid_fraction else None
        observations.append(Observation(sector, distance, coverage))
    return tuple(observations)
