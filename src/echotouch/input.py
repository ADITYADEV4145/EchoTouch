"""Registered RGB-D boundary. Depth in meters; invalid depth is unknown."""

import math
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class Frame:
    timestamp_s: float
    rgb: NDArray[np.uint8]
    depth_m: NDArray[np.floating]
    confidence: NDArray[np.floating]

    def __post_init__(self) -> None:
        if not math.isfinite(self.timestamp_s) or self.timestamp_s < 0:
            raise ValueError("timestamp must be finite, nonnegative seconds")
        if self.depth_m.ndim != 2 or min(self.depth_m.shape) < 1:
            raise ValueError("depth must be a nonempty H x W array")
        if self.rgb.shape != (*self.depth_m.shape, 3) or self.rgb.dtype != np.uint8:
            raise ValueError("RGB must be registered H x W x 3 uint8")
        if self.confidence.shape != self.depth_m.shape:
            raise ValueError("confidence must match depth shape")
        if not np.issubdtype(self.depth_m.dtype, np.floating):
            raise ValueError("depth must use floating point meters")
        if not np.all(np.isfinite(self.confidence)) or np.any(
            (self.confidence < 0) | (self.confidence > 1)
        ):
            raise ValueError("confidence must be finite and in [0, 1]")


class RGBDSource(Protocol):
    def __iter__(self) -> Iterator[Frame]: ...


def save_recording(path: Path, frames: Iterable[Frame]) -> None:
    """Store fixed-resolution registered frames; no pickle or synthetic truth."""
    rows = list(frames)
    if not rows:
        raise ValueError("cannot save an empty recording")
    np.savez_compressed(
        path,
        schema_version=np.array(1),
        timestamps=np.array([f.timestamp_s for f in rows]),
        rgb=np.stack([f.rgb for f in rows]),
        depth_m=np.stack([f.depth_m for f in rows]),
        confidence=np.stack([f.confidence for f in rows]),
    )


def load_recording(path: Path) -> Iterator[Frame]:
    """Replay the local NPZ research format, rejecting malformed/time-reversed data."""
    with np.load(path, allow_pickle=False) as data:
        if data["schema_version"].item() != 1:
            raise ValueError("unsupported recording schema")
        timestamps, rgb, depth, confidence = (
            data[key] for key in ("timestamps", "rgb", "depth_m", "confidence")
        )
        if timestamps.ndim != 1 or not len(timestamps):
            raise ValueError("recording must contain a nonempty timestamp vector")
        if not (len(timestamps) == len(rgb) == len(depth) == len(confidence)):
            raise ValueError("recording stream lengths differ")
        previous = -math.inf
        for t, color, d, c in zip(timestamps, rgb, depth, confidence, strict=True):
            if t <= previous:
                raise ValueError("timestamps must be strictly increasing")
            yield Frame(float(t), color, d, c)
            previous = t
