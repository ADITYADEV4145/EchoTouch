"""Interpretable priority terms; score is not a probability or validated risk model."""

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

from echotouch.research.calibration import ReliabilityCalibrator
from echotouch.research.events import Track

if TYPE_CHECKING:
    from echotouch.research.scheduling import SchedulerConfig

CLASS_PRIORITY = {"person": 3, "vehicle": 4, "obstacle": 2, "furniture": 1, "unknown": 1}


def collision_entry_s(
    p: tuple[float, float], v: tuple[float, float], radius: float
) -> float | None:
    """First future intersection of constant-velocity point with a body-envelope circle."""
    if not math.isfinite(radius) or radius <= 0 or not all(map(math.isfinite, (*p, *v))):
        raise ValueError("geometry must be finite with positive radius")
    c = sum(x * x for x in p) - radius * radius
    if c <= 0:
        return 0.0
    a = sum(x * x for x in v)
    b = sum(x * y for x, y in zip(p, v, strict=True))
    if a < 1e-10 or b >= 0:
        return None
    discriminant = b * b - a * c
    if discriminant < 0:
        return None
    return max(0.0, (-b - math.sqrt(discriminant)) / a)


@dataclass(frozen=True)
class Risk:
    score: float
    urgency: int
    usable: bool
    ttc_s: float | None
    closing_m_s: float | None
    closest_approach_m: float | None
    lower_distance_m: float
    reliability: float
    terms: tuple[tuple[str, float], ...]


def assess(
    track: Track,
    context: str,
    density: int,
    config: "SchedulerConfig",
    calibrator: ReliabilityCalibrator | None = None,
) -> Risk:
    disabled = set(config.disabled)
    uncertainty = config.stage >= 3
    contextual = config.stage >= 2 and "context" not in disabled
    q = track.confidence
    if uncertainty and calibrator is not None and "calibration" not in disabled:
        q = calibrator.predict(q)
    if "confidence" in disabled or not uncertainty:
        q = 1.0
    std = track.depth_std_m if uncertainty and "depth_uncertainty" not in disabled else 0.0
    lower = max(0.0, track.distance_m - 2 * std)
    usable = q >= 0.2 and std <= 1.0
    motion_ok = (
        track.motion_reliable
        and track.velocity_m_s is not None
        and "motion" not in disabled
        and std <= 0.35
        and q >= 0.6
        and context != "camera_motion"
    )
    entry, closing, closest = None, None, None
    if motion_ok:
        p, v = track.position_m, track.velocity_m_s
        entry = collision_entry_s(p, v, 0.6)
        dot = sum(x * y for x, y in zip(p, v, strict=True))
        closing = max(0.0, -dot / track.distance_m)
        speed2 = sum(x * x for x in v)
        when = max(0.0, -dot / speed2) if speed2 > 1e-10 else 0.0
        closest = math.hypot(*(x + when * y for x, y in zip(p, v, strict=True)))
    proximity = max(0.0, 1 - lower / 4)
    predicted = max(0.0, 1 - entry / 4) if entry is not None else 0.0
    frontal = max(0.0, 1 - abs(track.position_m[0]) / max(track.position_m[1], 0.1))
    persistence = min(track.persistence_s / 1.0, 1.0)
    category = CLASS_PRIORITY.get(track.category, 1) / 4
    terms = {
        "distance": proximity,
        "motion": predicted,
        "direction": frontal,
        "persistence": persistence,
        "class": category,
    }
    weights = {
        "distance": 0.45,
        "motion": 0.35,
        "direction": 0.08,
        "persistence": 0.07,
        "class": 0.05,
    }
    if contextual and context == "crowded":
        weights.update(distance=0.35, motion=0.45)
    score = sum(weights[name] * value for name, value in terms.items() if name not in disabled)
    if uncertainty:
        score *= 0.5 + 0.5 * q
    if contextual and "density" not in disabled:
        score -= min(max(density - 3, 0) * 0.01, 0.08)
    urgency = (
        2
        if lower <= 0.65 or (entry is not None and entry <= 1)
        else (1 if lower <= 1 or (entry is not None and entry <= 2) else 0)
    )
    return Risk(
        max(0.0, min(score, 1.0)),
        urgency,
        usable,
        entry,
        closing,
        closest,
        lower,
        q,
        tuple(terms.items()),
    )
