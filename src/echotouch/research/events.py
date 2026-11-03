"""Validated runtime messages. These types deliberately contain no hazard labels."""

import math
from dataclasses import dataclass


def finite(value: float, name: str, lower: float = 0) -> None:
    if not math.isfinite(value) or value < lower:
        raise ValueError(f"{name} must be finite and >= {lower}")


@dataclass(frozen=True)
class Track:
    track_id: str
    position_m: tuple[float, float]
    observed_s: float
    velocity_m_s: tuple[float, float] | None = None
    confidence: float = 0.9
    depth_std_m: float = 0.05
    persistence_s: float = 1.0
    category: str = "obstacle"
    motion_reliable: bool = True

    def __post_init__(self) -> None:
        if not all(isinstance(value, str) and value for value in (self.track_id, self.category)):
            raise ValueError("track ID and category must be nonempty strings")
        if type(self.motion_reliable) is not bool:
            raise ValueError("motion_reliable must be an explicit boolean")
        if len(self.position_m) != 2 or not all(map(math.isfinite, self.position_m)):
            raise ValueError("position must be finite (right, forward) meters")
        if self.position_m[1] <= 0:
            raise ValueError("only forward-facing observations are supported")
        if self.velocity_m_s is not None and (
            len(self.velocity_m_s) != 2 or not all(map(math.isfinite, self.velocity_m_s))
        ):
            raise ValueError("velocity must be finite (right, forward) m/s")
        for name in ("observed_s", "depth_std_m", "persistence_s", "confidence"):
            finite(getattr(self, name), name)
        if self.confidence > 1:
            raise ValueError("confidence must be in [0,1]")

    @property
    def distance_m(self) -> float:
        return math.hypot(*self.position_m)

    @property
    def sector(self) -> int:
        degrees = math.degrees(math.atan2(*self.position_m))
        return sum(degrees >= boundary for boundary in (-30, 0, 30))


@dataclass(frozen=True)
class Snapshot:
    timestamp_s: float
    tracks: tuple[Track, ...]
    context: str = "unknown"
    # None means no independent health assertion, not confirmed recovery. A true
    # value must come from the acquisition/quality boundary for this timestamp.
    sensor_ok: bool | None = None

    def __post_init__(self) -> None:
        finite(self.timestamp_s, "timestamp")
        if self.sensor_ok is not None and type(self.sensor_ok) is not bool:
            raise ValueError("sensor_ok must be an explicit boolean or None (unverified)")
        if self.context not in {"unknown", "sparse", "crowded", "camera_motion"}:
            raise ValueError("unsupported context")
        ids = [t.track_id for t in self.tracks]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate track IDs in snapshot")
        if any(t.observed_s > self.timestamp_s for t in self.tracks):
            raise ValueError("future observation")


@dataclass(frozen=True)
class Cue:
    timestamp_s: float
    sector: int
    track_ids: tuple[str, ...]
    score: float
    urgency: int
    duration_s: float = 0.15

    def __post_init__(self) -> None:
        finite(self.timestamp_s, "cue timestamp")
        finite(self.score, "cue score")
        if (
            type(self.sector) is not int
            or self.sector not in range(4)
            or type(self.urgency) is not int
            or self.urgency not in range(3)
            or not self.track_ids
            or len(self.track_ids) != len(set(self.track_ids))
            or not all(isinstance(key, str) and key for key in self.track_ids)
        ):
            raise ValueError("invalid cue sector, IDs or urgency")
        if not math.isfinite(self.duration_s) or self.duration_s <= 0:
            raise ValueError("cue duration must be positive finite")


@dataclass(frozen=True)
class Decision:
    timestamp_s: float
    track_id: str
    reason: str
    score: float | None = None


@dataclass(frozen=True)
class StepResult:
    cues: tuple[Cue, ...]
    decisions: tuple[Decision, ...]
    health: str | None = None
