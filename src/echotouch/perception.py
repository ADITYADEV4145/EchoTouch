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
        distance = None
        if coverage >= config.min_valid_fraction:
            # Only compare within this sector; never borrow support across an alert
            # direction. Padding contributes no valid samples, including at edges.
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
            if np.any(supported):
                distance = float(values[supported].min())
        observations.append(Observation(sector, distance, coverage))
    return tuple(observations)
