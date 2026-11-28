"""Bounded one-use pairing; host-arrival proximity is never exposure synchronization."""

import math
from collections import Counter, deque
from dataclasses import dataclass

import numpy as np

from echotouch.rgbd.contracts import DepthFrame, Origin
from echotouch.sensors.orbbec import Sample


@dataclass(frozen=True)
class ColorFrame:
    frame_id: str
    source_id: str
    origin: Origin
    epoch: int
    sample: Sample
    calibration_ref: str | None = None

    def __post_init__(self):
        if (
            not self.frame_id
            or not self.source_id
            or not isinstance(self.origin, Origin)
            or self.sample.units_m is not None
            or type(self.epoch) is not int
            or self.epoch < 0
        ):
            raise ValueError("invalid RGB frame")

    @property
    def timestamp(self):
        return self.sample.device_s if self.sample.device_s is not None else self.sample.host_s

    @property
    def clock(self):
        return self.sample.clock_domain if self.sample.device_s is not None else "host_receive"


@dataclass(frozen=True)
class ClockMap:
    from_clock: str
    to_clock: str
    offset_s: float
    uncertainty_s: float
    valid_until_host_s: float
    evidence: str
    origin: Origin
    rate_error_ppm: float = 0

    def __post_init__(self):
        if (
            not self.from_clock
            or not self.to_clock
            or not self.evidence
            or not isinstance(self.origin, Origin)
            or not all(
                map(
                    math.isfinite,
                    (
                        self.offset_s,
                        self.uncertainty_s,
                        self.valid_until_host_s,
                        self.rate_error_ppm,
                    ),
                )
            )
            or self.uncertainty_s < 0
            or self.valid_until_host_s < 0
            or not 0 <= self.rate_error_ppm <= 50
        ):
            raise ValueError("invalid/unstable clock mapping")


def estimate_offset(
    from_times,
    to_times,
    *,
    from_clock,
    to_clock,
    uncertainty_s,
    valid_until_host_s,
    evidence,
    origin,
):
    """Known independently matched exposure/trigger times, not nearest-neighbor outputs."""
    a, b = np.asarray(from_times, float), np.asarray(to_times, float)
    if (
        a.ndim != 1
        or b.shape != a.shape
        or len(a) < 5
        or not np.isfinite(a).all()
        or not np.isfinite(b).all()
        or np.any(np.diff(a) <= 0)
        or np.any(np.diff(b) <= 0)
    ):
        raise ValueError("independent ordered clock correspondences required")
    x = a - a[0]
    y = b - b[0]
    slope = float(np.dot(x - x.mean(), y - y.mean()) / np.dot(x - x.mean(), x - x.mean()))
    offsets = b - a
    offset = float(np.median(offsets))
    error = float(np.max(np.abs(offsets - offset)))
    return ClockMap(
        from_clock,
        to_clock,
        offset,
        uncertainty_s + error,
        valid_until_host_s,
        evidence,
        Origin(origin),
        abs(slope - 1) * 1e6,
    )


@dataclass(frozen=True)
class Pair:
    rgb: ColorFrame
    depth: DepthFrame
    quality: str
    delta_s: float
    uncertainty_s: float
    measurement_s: float
    clock: str
    reasons: tuple[str, ...] = ()

    def __post_init__(self):
        if (
            self.quality not in ("synced", "approximate")
            or not self.clock
            or not all(map(math.isfinite, (self.delta_s, self.uncertainty_s, self.measurement_s)))
            or self.uncertainty_s < 0
            or self.measurement_s < 0
            or self.rgb.origin != self.depth.source.origin
        ):
            raise ValueError("invalid paired frame metadata")


class Synchronizer:
    def __init__(
        self,
        clock_map=None,
        *,
        capacity=4,
        pair_tolerance_s=0.02,
        synced_tolerance_s=0.005,
        max_age_s=0.25,
    ):
        if (
            type(capacity) is not int
            or not 1 <= capacity <= 16
            or not 0 < synced_tolerance_s <= pair_tolerance_s <= 0.1
            or not 0 < max_age_s <= 1
        ):
            raise ValueError("invalid sync limits")
        self.map = clock_map
        self.capacity = capacity
        self.tolerance = pair_tolerance_s
        self.synced_tolerance = synced_tolerance_s
        self.max_age = max_age_s
        self.rgb = deque()
        self.depth = deque()
        self.counts = Counter()
        self.last = {}
        self.binding = {}
        self.emitted = {}

    def reset(self):
        self.counts["unpaired_rgb_reset"] += len(self.rgb)
        self.counts["unpaired_depth_reset"] += len(self.depth)
        self.rgb.clear()
        self.depth.clear()
        self.last.clear()
        self.binding.clear()
        self.emitted.clear()

    def _put(self, kind, frame):
        t = frame.timestamp
        key = (kind, frame.source_id if kind == "rgb" else frame.source.source_id, frame.epoch)
        binding = (
            key[1:],
            frame.origin if kind == "rgb" else frame.source,
            frame.clock if kind == "rgb" else frame.source.sensor_clock,
        )
        if kind in self.binding and self.binding[kind] != binding:
            self.reset()
        self.binding[kind] = binding
        prior = self.last.get(key)
        if prior is not None and (t <= prior[0] or frame.frame_id == prior[1]):
            self.counts[kind + "_time_or_id_disorder"] += 1
            return False
        if len(self.last) >= 8 and key not in self.last:
            self.reset()
        self.last[key] = (t, frame.frame_id)
        q = self.rgb if kind == "rgb" else self.depth
        if len(q) >= self.capacity:
            q.popleft()
            self.counts["unpaired_" + kind + "_capacity"] += 1
        q.append(frame)
        return True

    def add_rgb(self, frame):
        return self._put("rgb", frame)

    def add_depth(self, frame):
        return self._put("depth", frame)

    def _relation(self, r, d, now):
        if r.origin != d.source.origin:
            return None
        if r.sample.device_s is not None and d.sensor_s is not None:
            m = self.map
            if (
                m
                and m.origin == r.origin
                and m.from_clock == d.source.sensor_clock
                and m.to_clock == r.clock
                and now <= m.valid_until_host_s
            ):
                return (
                    d.sensor_s + m.offset_s - r.timestamp,
                    m.uncertainty_s,
                    "exposure_mapping",
                    d.sensor_s + m.offset_s,
                    r.clock,
                )
            if r.clock == d.source.sensor_clock and r.origin != Origin.LIVE:
                return (
                    d.sensor_s - r.timestamp,
                    0,
                    "recorded_or_synthetic_common_clock",
                    d.sensor_s,
                    r.clock,
                )
        # No inferred device clock offset from neighboring image pairs.
        return d.host_s - r.sample.host_s, 0, "host_arrival_only", d.host_s, "host_receive"

    def pop(self, now):
        if not math.isfinite(now):
            raise ValueError("invalid synchronization time")
        for name, q in (("rgb", self.rgb), ("depth", self.depth)):
            retained = []
            for f in q:
                host = f.sample.host_s if name == "rgb" else f.host_s
                if not 0 <= now - host <= self.max_age:
                    self.counts["unpaired_" + name + "_stale"] += 1
                else:
                    retained.append(f)
            q.clear()
            q.extend(retained)
        candidates = []
        for i, r in enumerate(self.rgb):
            for j, d in enumerate(self.depth):
                relation = self._relation(r, d, now)
                if relation is None:
                    continue
                delta, u, reason, stamp, clock = relation
                if stamp <= self.emitted.get(clock, -math.inf):
                    continue
                if abs(delta) + u <= self.tolerance:
                    candidates.append((abs(delta) + u, i, j, relation))
        if not candidates:
            return None
        _, i, j, relation = min(candidates, key=lambda x: x[:3])
        r = self.rgb[i]
        d = self.depth[j]
        del self.rgb[i]
        del self.depth[j]
        delta, u, reason, stamp, clock = relation
        self.emitted[clock] = stamp
        quality = (
            "synced"
            if reason != "host_arrival_only" and abs(delta) + u <= self.synced_tolerance
            else "approximate"
        )
        self.counts[quality] += 1
        return Pair(r, d, quality, delta, u, stamp, clock, (reason,))

    def snapshot(self):
        return {
            "rgb_pending": len(self.rgb),
            "depth_pending": len(self.depth),
            "capacity_each": self.capacity,
            "counts": dict(self.counts),
        }
