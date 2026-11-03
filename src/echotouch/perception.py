"""Spatially supported depth reduction; no detector or calibrated uncertainty."""

from dataclasses import dataclass

import numpy as np

from echotouch.config import Config
from echotouch.input import Frame


@dataclass(frozen=True)
class Observation:
    sector: int
    distance_m: float | None
    valid_fraction: float


def supported_minimum(
    depth: np.ndarray, confidence: np.ndarray, config: Config
) -> tuple[float | None, float]:
    if depth.size == 0:
        return None, 0.0
    valid = np.isfinite(depth) & (depth > 0) & (confidence >= config.min_confidence)
    coverage = float(valid.mean())
    if coverage < config.min_valid_fraction:
        return None, coverage
    values = np.where(valid, depth, np.nan)
    windows = np.lib.stride_tricks.sliding_window_view(
        np.pad(values, 1, constant_values=np.nan), (3, 3)
    )
    tolerance = np.maximum(config.depth_support_tolerance_m, 0.05 * np.abs(values))
    with np.errstate(invalid="ignore"):
        supported = (
            np.sum(
                np.abs(windows - values[..., None, None]) <= tolerance[..., None, None],
                axis=(-2, -1),
            )
            >= config.depth_support_pixels
        ) & valid
    return (float(values[supported].min()) if np.any(supported) else None), coverage


def observe(frame: Frame, config: Config) -> tuple[Observation, ...]:
    if frame.depth_m.shape[1] < 4:
        raise ValueError("four sectors require width >= 4")
    observations = []
    for sector, indices in enumerate(np.array_split(np.arange(frame.depth_m.shape[1]), 4)):
        depth = frame.depth_m[:, indices]
        distance, coverage = supported_minimum(depth, frame.confidence[:, indices], config)
        observations.append(Observation(sector, distance, coverage))
    return tuple(observations)
