"""Synthetic metric-track experiments; no RGB images or real detector performance."""

import math
from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from echotouch.research.events import Snapshot, Track

FAMILIES = (
    "stationary",
    "approaching",
    "crossing",
    "crowded",
    "sparse",
    "poor_depth",
    "partial_occlusion",
    "intermittent",
    "camera_motion",
    "sensor_failure",
)


@dataclass(frozen=True)
class Hazard:
    hazard_id: str
    track_id: str
    start_s: float
    end_s: float
    deadline_s: float
    directions: tuple[tuple[float, int], ...] = ()

    def __post_init__(self) -> None:
        if (
            not self.hazard_id
            or not self.track_id
            or not all(map(math.isfinite, (self.start_s, self.end_s, self.deadline_s)))
            or not 0 <= self.start_s <= self.deadline_s <= self.end_s
            or self.start_s == self.end_s
        ):
            raise ValueError("invalid hazard interval/deadline")
        if any(
            not self.start_s <= t < self.end_s or sector not in range(4)
            for t, sector in self.directions
        ):
            raise ValueError("invalid annotated direction")
        times = [t for t, _ in self.directions]
        if times and (times[0] != self.start_s or any(b <= a for a, b in pairwise(times))):
            raise ValueError("directions must cover onset and strictly increase")


@dataclass(frozen=True)
class Sequence:
    sequence_id: str
    family: str
    split: str
    seed: int
    snapshots: tuple[Snapshot, ...]
    hazards: tuple[Hazard, ...]
    calibration_labels: tuple[tuple[float, bool], ...]
    duration_s: float = 8.0


def generate(family: str, seed: int, split: str) -> Sequence:
    if family not in FAMILIES or split not in {"development", "validation", "heldout"}:
        raise ValueError("invalid family or split")
    rng = np.random.default_rng(seed)
    # Actors have constant planar ground-truth velocity. Labels are based on densely
    # sampled FUTURE TRUTH, not noisy inputs, risk scores or scheduler thresholds.
    x_offset = rng.uniform(-0.1, 0.1)
    z_offset = rng.uniform(-0.25, 0.25)
    speed = rng.uniform(0.65, 0.9)
    actors = [("main", (x_offset, 4.5 + z_offset), (0.0, -speed), "person")]
    if family == "stationary":
        actors = [("main", (x_offset, 0.85), (0.0, 0.0), "furniture")]
    if family == "crossing":
        actors = [
            ("main", (-3.0, 0.35 + x_offset), (speed, 0.0), "person"),
            ("passing", (3.0, 1.7), (-speed, 0.0), "person"),
        ]
    if family in {"sparse", "camera_motion"}:
        actors = [("side", (1.4 + x_offset, 1.5), (0.0, 0.0), "furniture")]
    if family == "crowded":
        actors.extend(
            (
                f"distractor{i}",
                ((-1) ** i * rng.uniform(1, 3), rng.uniform(0.8, 3)),
                (0.0, 0.0),
                "person",
            )
            for i in range(8)
        )
    snapshots, calibration = [], []
    hazard_ticks: dict[str, list[tuple[float, bool]]] = {a[0]: [] for a in actors}
    direction_ticks = {a[0]: [] for a in actors}
    for index in range(40):
        now = round(index * 0.2, 8)
        sensor_ok = not (family == "sensor_failure" and 2.0 <= now < 4.2)
        tracks = []
        for key, start, velocity, category in actors:
            position = np.array(start) + now * np.array(velocity)
            forward = position[1] > 0
            if forward:
                angle = math.degrees(math.atan2(*position))
                direction_ticks[key].append((now, sum(angle >= b for b in (-30, 0, 30))))
            future = position + np.arange(0, 3.0001, 0.02)[:, None] * np.array(velocity)
            collision = bool(np.any(np.linalg.norm(future, axis=1) <= 0.6))
            near_corridor = abs(position[0]) <= 0.6 and 0 < position[1] <= 1.0
            hazard_ticks[key].append((now, forward and (collision or near_corridor)))
            if not forward or not sensor_ok:
                continue
            if family == "partial_occlusion" and 1.6 <= now < 3.4:
                continue
            if family == "intermittent" and rng.random() < 0.4:
                continue
            noise = 0.5 if family == "poor_depth" else 0.035
            measured = position + rng.normal(0, noise, 2)
            reliable = family != "camera_motion"
            if not reliable:
                measured[0] += 1.2 * math.sin(now * 2)
            measured[1] = max(0.05, measured[1])
            confidence = float(rng.uniform(0.65, 0.99))
            track = Track(
                key,
                tuple(measured),
                now,
                tuple(np.array(velocity) + rng.normal(0, 0.04, 2)),
                confidence,
                noise,
                min(now + 0.2, 2.0),
                category,
                reliable,
            )
            tracks.append(track)
            calibration.append((confidence, bool(np.linalg.norm(measured - position) <= 0.25)))
        if sensor_ok and rng.random() < 0.08:
            # Inject a spurious detection. Its correctness label is false by construction.
            confidence = float(rng.uniform(0.3, 0.95))
            tracks.append(
                Track(
                    f"false{index}",
                    (rng.uniform(-1, 1), rng.uniform(0.5, 2)),
                    now,
                    None,
                    confidence,
                    0.3,
                    0.2,
                    "unknown",
                    False,
                )
            )
            calibration.append((confidence, False))
        context = (
            "crowded"
            if family == "crowded"
            else "camera_motion"
            if family == "camera_motion"
            else "sparse"
        )
        snapshots.append(Snapshot(now, tuple(tracks), context, sensor_ok))
    hazards = []
    for key, ticks in hazard_ticks.items():
        onset = None
        for now, active in [*ticks, (8.0, False)]:
            if active and onset is None:
                onset = now
            if not active and onset is not None:
                hazards.append(
                    Hazard(
                        f"{key}@{onset:.1f}",
                        key,
                        onset,
                        now,
                        min(now, onset + 0.8),
                        tuple((t, s) for t, s in direction_ticks[key] if onset <= t < now),
                    )
                )
                onset = None
    return Sequence(
        f"{split}-{family}-{seed}",
        family,
        split,
        seed,
        tuple(snapshots),
        tuple(hazards),
        tuple(calibration),
    )
