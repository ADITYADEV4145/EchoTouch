"""Three deterministic algorithms sharing cue capacity, freshness and health handling."""

import math
from dataclasses import dataclass
from time import perf_counter_ns

from echotouch.research.calibration import ReliabilityCalibrator
from echotouch.research.events import Cue, Decision, Snapshot, StepResult
from echotouch.research.risk import CLASS_PRIORITY, assess


@dataclass(frozen=True)
class SchedulerConfig:
    schema_version: int = 1
    threshold_m: float = 2.0
    capacity: int = 2
    min_gap_s: float = 0.2
    stale_s: float = 0.5
    refresh_s: float = 0.6
    cooldown_s: float = 1.2
    max_defer_s: float = 0.8
    enter_score: float = 0.52
    exit_score: float = 0.38
    stage: int = 3
    disabled: tuple[str, ...] = ()
    risk_weights: tuple = (
        ("distance", 0.45),
        ("motion", 0.35),
        ("direction", 0.08),
        ("persistence", 0.07),
        ("class", 0.05),
    )
    crowded_weights: tuple = (
        ("distance", 0.35),
        ("motion", 0.45),
        ("direction", 0.08),
        ("persistence", 0.07),
        ("class", 0.05),
    )

    def __post_init__(self) -> None:
        for weights in (self.risk_weights, self.crowded_weights):
            if (
                len(weights) != 5
                or set(dict(weights)) != {"distance", "motion", "direction", "persistence", "class"}
                or any(not math.isfinite(v) or v < 0 for _, v in weights)
                or not math.isclose(sum(v for _, v in weights), 1)
            ):
                raise ValueError(
                    "risk weights must be five nonnegative finite terms summing to one"
                )
        if self.schema_version != 1 or self.stage not in (1, 2, 3):
            raise ValueError("unsupported schema or stage")
        if type(self.capacity) is not int or not 1 <= self.capacity <= 4:
            raise ValueError("capacity must be 1..4")
        for name in (
            "threshold_m",
            "min_gap_s",
            "stale_s",
            "refresh_s",
            "cooldown_s",
            "max_defer_s",
            "enter_score",
            "exit_score",
        ):
            value = getattr(self, name)
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be positive finite")
        if not 0 < self.exit_score < self.enter_score <= 1:
            raise ValueError("score thresholds must satisfy 0 < exit < enter <= 1")
        allowed = {
            "confidence",
            "motion",
            "context",
            "cooldown",
            "persistence",
            "class",
            "direction",
            "distance",
            "depth_uncertainty",
            "density",
            "calibration",
        }
        if not set(self.disabled) <= allowed:
            raise ValueError("unknown ablation")


class EventScheduler:
    def __init__(
        self,
        algorithm: str,
        config: SchedulerConfig,
        calibrator: ReliabilityCalibrator | None = None,
    ) -> None:
        if algorithm not in {"A", "B", "C"}:
            raise ValueError("algorithm must be A, B, C")
        self.algorithm = algorithm
        self.config = config
        self.calibrator = calibrator
        self.previous_s = -math.inf
        self.last_output_s = -math.inf
        self.previous_health = True
        self.active: dict[str, float] = {}
        self.history: dict[str, tuple[float, int]] = {}
        self.pending: dict[str, float] = {}
        self.last_risk_ns = 0

    def step(self, snapshot: Snapshot) -> StepResult:
        now = snapshot.timestamp_s
        if now <= self.previous_s:
            raise ValueError("snapshot times must strictly increase")
        self.previous_s = now
        fresh = tuple(t for t in snapshot.tracks if now - t.observed_s <= self.config.stale_s)
        decisions = [Decision(now, t.track_id, "stale") for t in snapshot.tracks if t not in fresh]
        risk_start = perf_counter_ns()
        risks = (
            {
                t.track_id: assess(t, snapshot.context, len(fresh), self.config, self.calibrator)
                for t in fresh
            }
            if self.algorithm == "C"
            else {}
        )
        self.last_risk_ns = perf_counter_ns() - risk_start if self.algorithm == "C" else 0
        healthy = (
            snapshot.sensor_ok is not False
            and (bool(fresh) or not snapshot.tracks)
            and all(r.usable for r in risks.values())
        )
        # Object quality can invalidate health, but disappearance or good detections
        # cannot establish source recovery. Only an independent assertion can clear
        # the unknown latch; a validated healthy empty scene is a legitimate recovery.
        if not self.previous_health and snapshot.sensor_ok is not True:
            healthy = False
        health = None
        if healthy != self.previous_health:
            health = "sensor_recovered" if healthy else "sensor_unknown"
        self.previous_health = healthy
        if snapshot.sensor_ok is False:
            self.pending.clear()
            self.active.clear()
            decisions.extend(Decision(now, t.track_id, "sensor_unreliable") for t in fresh)
            return StepResult((), tuple(decisions), health)
        present = {t.track_id for t in fresh}
        self.active = {k: v for k, v in self.active.items() if now - v <= self.config.stale_s}
        self.pending = {k: v for k, v in self.pending.items() if k in present}
        self.history = {
            k: v
            for k, v in self.history.items()
            if now - v[0] <= self.config.cooldown_s + self.config.stale_s
        }
        candidates = []
        for track in fresh:
            key = track.track_id
            urgency = 0
            if self.algorithm == "C":
                risk = risks[key]
                score, urgency = risk.score, risk.urgency
                threshold = (
                    self.config.exit_score if key in self.active else self.config.enter_score
                )
                if self.config.stage >= 2 and "context" not in self.config.disabled:
                    threshold += {"crowded": 0.06, "sparse": -0.03}.get(snapshot.context, 0)
                eligible = risk.usable and (score >= threshold or urgency >= 1)
                if not eligible:
                    self.active.pop(key, None)
                    self.pending.pop(key, None)
                    decisions.append(
                        Decision(
                            now,
                            key,
                            "uncertain" if not risk.usable else "risk_below_threshold",
                            score,
                        )
                    )
                    continue
                self.active[key] = now
                last, last_urgency = self.history.get(key, (-math.inf, -1))
                if (
                    "cooldown" not in self.config.disabled
                    and now - last + 1e-9 < self.config.cooldown_s
                    and urgency <= last_urgency
                ):
                    decisions.append(Decision(now, key, "cooldown", score))
                    continue
            else:
                if track.distance_m > self.config.threshold_m:
                    decisions.append(Decision(now, key, "distance"))
                    continue
                score = (
                    1 / (1 + track.distance_m)
                    if self.algorithm == "A"
                    else 2 * CLASS_PRIORITY.get(track.category, 1)
                    + (2 if track.distance_m <= 1 else 1)
                )
            self.pending.setdefault(key, now)
            candidates.append((track, score, urgency))
        gap = self.config.min_gap_s
        if self.algorithm == "B":
            gap = max(gap, self.config.refresh_s)
        if now - self.last_output_s + 1e-9 < gap:
            decisions.extend(Decision(now, t.track_id, "output_gap", s) for t, s, _ in candidates)
            return StepResult((), tuple(decisions), health)
        groups = {}

        def order(candidate):
            track, score, urgency = candidate
            overdue = (
                self.algorithm == "C"
                and now - self.pending[track.track_id] >= self.config.max_defer_s
            )
            return (-urgency, -int(overdue), -score, track.distance_m, track.track_id)

        for candidate in sorted(candidates, key=order):
            groups.setdefault(candidate[0].sector, []).append(candidate)
        cues = []
        for sector, tracks in groups.items():
            if len(cues) >= self.config.capacity:
                decisions.extend(Decision(now, t.track_id, "capacity", s) for t, s, _ in tracks)
                continue
            ids = tuple(sorted(t.track_id for t, _, _ in tracks))
            cues.append(
                Cue(now, sector, ids, max(s for _, s, _ in tracks), max(u for _, _, u in tracks))
            )
            decisions.extend(Decision(now, t.track_id, "emitted", s) for t, s, _ in tracks)
            for track, _, urgency in tracks:
                self.history[track.track_id] = (now, urgency)
                self.pending.pop(track.track_id, None)
        if cues:
            self.last_output_s = now
        return StepResult(tuple(cues), tuple(decisions), health)
