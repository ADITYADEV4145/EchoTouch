"""Bounded greedy IoU tracking; identity ambiguity disables identity reuse."""

import math
from dataclasses import dataclass

from echotouch.research.events import Track
from echotouch.vision.contracts import CameraMotion
from echotouch.vision.depth import BoxObservation


def iou(a: tuple, b: tuple) -> float:
    left, top = max(a[0], b[0]), max(a[1], b[1])
    right, bottom = min(a[2], b[2]), min(a[3], b[3])
    intersection = max(0, right - left) * max(0, bottom - top)
    return intersection / (
        (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - intersection
    )


@dataclass
class State:
    observation: BoxObservation
    first_s: float
    last_s: float
    stationary: bool
    velocity: tuple[float, float] | None = None


class Tracker:
    def __init__(self, max_tracks: int = 128) -> None:
        if type(max_tracks) is not int or max_tracks < 1:
            raise ValueError("track capacity must be positive")
        self.capacity = max_tracks
        self.states: dict[str, State] = {}
        self.counter = 0
        self.previous_s = -math.inf

    def update(
        self, now: float, observations: tuple[BoxObservation, ...], motion: CameraMotion
    ) -> tuple[Track, ...]:
        if not math.isfinite(now) or now < 0 or now <= self.previous_s:
            raise ValueError("tracking times must be finite and strictly increasing")
        if not isinstance(motion, CameraMotion):
            raise ValueError("camera motion must be explicit")
        if len(observations) > self.capacity:
            raise ValueError("detection count exceeds tracker capacity")
        # Validate all preconditions before mutating state.
        self.previous_s = now
        self.states = {k: s for k, s in self.states.items() if now - s.last_s <= 0.6}
        stationary = motion == CameraMotion.STATIONARY_VERIFIED
        matches = {}
        for index, obs in enumerate(observations):
            candidates = sorted(
                (
                    (iou(obs.detection.box_xyxy, s.observation.detection.box_xyxy), key)
                    for key, s in self.states.items()
                    if obs.detection.category == s.observation.detection.category
                ),
                reverse=True,
            )
            if candidates and candidates[0][0] >= 0.3:
                if len(candidates) < 2 or candidates[0][0] - candidates[1][0] >= 0.1:
                    matches[index] = candidates[0][1]
        # If two new detections compete for one identity, neither inherits it.
        competing = {key for key in matches.values() if list(matches.values()).count(key) > 1}
        tracks = []
        current = {}
        for index, obs in enumerate(observations):
            key = matches.get(index)
            prior = self.states.get(key) if key not in competing else None
            if prior is None:
                self.counter += 1
                key = f"vision-{self.counter}"
            first = prior.first_s if prior else now
            velocity = None
            reliable = False
            if (
                prior is not None
                and stationary
                and prior.stationary
                and obs.position_m is not None
                and prior.observation.position_m is not None
                and 0 < now - prior.last_s <= 0.25
            ):
                dt = now - prior.last_s
                x, _, z = obs.position_m
                px, _, pz = prior.observation.position_m
                estimate = ((x - px) / dt, (z - pz) / dt)
                if (
                    math.hypot(*estimate) <= 10
                    and max(obs.depth_std_m, prior.observation.depth_std_m) <= 0.15
                ):
                    velocity = estimate
                    reliable = (
                        prior.velocity is not None
                        and math.hypot(
                            *(a - b for a, b in zip(estimate, prior.velocity, strict=True))
                        )
                        <= 0.5
                    )
            current[key] = State(obs, first, now, stationary, velocity)
            if obs.position_m is not None:
                x, _, z = obs.position_m
                tracks.append(
                    Track(
                        key,
                        (x, z),
                        now,
                        velocity_m_s=velocity if reliable else None,
                        confidence=obs.detection.confidence,
                        depth_std_m=obs.depth_std_m * math.hypot(x / z, 1),
                        persistence_s=now - first,
                        category=obs.detection.category,
                        motion_reliable=reliable,
                    )
                )
        # Visible identities win; retain most recent unmatched tracks only up to
        # capacity. Missing tracks are never emitted or extrapolated into hazards.
        retained = sorted(self.states.items(), key=lambda item: item[1].last_s, reverse=True)
        for key, state in retained:
            if len(current) >= self.capacity:
                break
            if key not in current:
                state.velocity = None
                state.stationary = False
                current[key] = state
        self.states = current
        return tuple(tracks)
