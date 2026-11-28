"""Bounded filtering: close discontinuities are surfaced, not averaged away."""

import math
from collections import deque
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class DistanceState:
    timestamp_s: float
    distance_m: float | None
    std_m: float | None
    status: str
    radial_velocity_m_s: float | None = None
    velocity_std_m_s: float | None = None
    interval_s: float | None = None
    ttc_s: float | None = None
    reasons: tuple[str, ...] = ()


class DistanceFilter:
    def __init__(self, *, capacity=8, retention_s=0.6, max_gap_s=0.25, max_age_s=0.25):
        if (
            type(capacity) is not int
            or not 3 <= capacity <= 64
            or not 0 < max_gap_s <= retention_s <= 5
            or not 0 < max_age_s <= 1
        ):
            raise ValueError("invalid distance history limits")
        self.history = deque(maxlen=capacity)
        self.retention = retention_s
        self.gap = max_gap_s
        self.age = max_age_s
        self.previous = None
        self.binding = None
        self.pending_far = None

    def reset(self):
        self.history.clear()
        self.previous = self.binding = self.pending_far = None

    def missing(self, now, reason="depth_unavailable"):
        self.history.clear()
        self.pending_far = None
        return DistanceState(now, None, None, "unavailable", reasons=(reason,))

    def update(
        self,
        measurement,
        now,
        *,
        binding,
        motion="unknown",
        same_ray_verified=False,
        constant_velocity_verified=False,
    ):
        t = measurement.timestamp_s
        if self.previous is not None and t <= self.previous:
            self.history.clear()
            return DistanceState(
                t, None, None, "unavailable", reasons=("measurement_time_disorder",)
            )
        self.previous = t
        if not 0 <= now - t <= self.age:
            return self.missing(t, "stale_distance")
        if self.binding is not None and self.binding != binding:
            self.history.clear()
            self.pending_far = None
        self.binding = binding
        if not measurement.metric_usable:
            return self.missing(t, "association_unqualified")
        d = measurement.distance_m
        s = measurement.total_std_m
        if self.history and t - self.history[-1][0] > self.gap:
            self.history.clear()
            self.pending_far = None
        while self.history and t - self.history[0][0] > self.retention:
            self.history.popleft()
        status = "filtered"
        discontinuity = False
        if self.history:
            old = self.history[-1][1]
            limit = max(0.3, 4 * math.hypot(s, self.history[-1][2]))
            if abs(d - old) > limit:
                discontinuity = True
                if d < old:
                    self.history.clear()
                    self.pending_far = None
                    status = "sudden_near_unfiltered"
                elif self.pending_far is None or abs(d - self.pending_far) > limit:
                    self.pending_far = d
                    return DistanceState(
                        t, None, None, "unavailable", reasons=("isolated_far_jump",)
                    )
                else:
                    self.history.clear()
                    self.pending_far = None
                    status = "confirmed_far_discontinuity"
        if not discontinuity:
            self.pending_far = None
        self.history.append((t, d, s))
        arr = np.asarray(self.history)
        weights = 1 / np.maximum(arr[:, 2] ** 2, 1e-8)
        filtered = min(d, float(np.average(arr[:, 1], weights=weights)))
        # Do not reduce systematic/ROI proxy uncertainty by counting correlated frames.
        std = max(s, float(np.max(arr[:, 2])))
        velocity = velocity_std = interval = ttc = None
        reasons = []
        if motion != "stationary_verified":
            reasons.append("camera_motion_unqualified")
        elif not discontinuity and len(arr) >= 3 and arr[-1, 0] - arr[0, 0] >= 0.4:
            x = arr[:, 0] - arr[0, 0]
            y = arr[:, 1]
            xm = float(np.average(x, weights=weights))
            ym = float(np.average(y, weights=weights))
            denom = float(np.sum(weights * (x - xm) ** 2))
            velocity = float(np.sum(weights * (x - xm) * (y - ym)) / denom)
            residual = y - (ym + velocity * (x - xm))
            rms = float(np.sqrt(np.mean(residual**2)))
            velocity_std = max(math.sqrt(1 / denom), rms / max(float(np.ptp(x)), 1e-6))
            interval = float(np.ptp(x))
            if rms > 0.1:
                velocity = velocity_std = None
                reasons.append("nonconstant_range_history")
            if (
                velocity is not None
                and same_ray_verified
                and constant_velocity_verified
                and velocity + 2 * velocity_std < 0
            ):
                ttc = filtered / -velocity
        else:
            reasons.append("insufficient_motion_history")
        if ttc is None:
            reasons.append("ttc_assumptions_unqualified")
        return DistanceState(
            t, filtered, std, status, velocity, velocity_std, interval, ttc, tuple(reasons)
        )
