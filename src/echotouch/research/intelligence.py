"""Auditable evidence/eligibility/delivery boundary around existing A/B/C and virtual wrist.

No physical transport. RGB inputs cannot create metric Tracks at this boundary.
"""

import hashlib
import json
import math
from collections import deque
from dataclasses import asdict, dataclass, field, replace
from time import perf_counter_ns

from echotouch.jsonio import read_json
from echotouch.research.events import Snapshot, Track
from echotouch.research.risk import assess
from echotouch.research.scheduling import EventScheduler, SchedulerConfig
from echotouch.tactile import PATTERNS, Preferences, VirtualWrist, dispatch

METHODS = (
    "threshold",
    "fixed",
    "temporal",
    "risk_fixed",
    "risk_no_uncertainty",
    "risk_gated",
    "risk_same_score_no_gate",
    "no_motion_gate",
    "no_dedup",
)


@dataclass(frozen=True)
class Policy:
    schema: int = 1
    revision: str = "phase8-fixed-before-evaluation-v1"
    max_candidates: int = 128
    history_length: int = 32
    retention_s: float = 0.6
    evidence_half_life_s: float = 0.3
    persistence_s: float = 0.4
    minimum_observations: int = 3
    min_confidence: float = 0.6
    max_depth_std_m: float = 0.35
    max_age_s: float = 0.25
    dedup_s: float = 1.2
    intent_ttl_s: float = 0.4
    duty_window_s: float = 2
    duty_limit_s: float = 0.5
    notification_budget: int = 4
    weights: dict = field(default_factory=lambda: dict(SchedulerConfig().risk_weights))
    crowded_weights: dict = field(default_factory=lambda: dict(SchedulerConfig().crowded_weights))

    def __post_init__(self):
        if type(self.schema) is not int or self.schema != 1 or not self.revision:
            raise ValueError("versioned policy required")
        for name, maximum in (
            ("max_candidates", 128),
            ("history_length", 128),
            ("minimum_observations", 100),
            ("notification_budget", 120),
        ):
            if type(getattr(self, name)) is not int or not 1 <= getattr(self, name) <= maximum:
                raise ValueError(f"invalid {name}")
        for name in (
            "retention_s",
            "evidence_half_life_s",
            "persistence_s",
            "min_confidence",
            "max_depth_std_m",
            "max_age_s",
            "dedup_s",
            "intent_ttl_s",
            "duty_window_s",
            "duty_limit_s",
        ):
            v = getattr(self, name)
            if not math.isfinite(v) or not 0 < v <= 60:
                raise ValueError(f"invalid {name}")
        if self.min_confidence > 1 or self.duty_limit_s > self.duty_window_s:
            raise ValueError("invalid confidence/duty ratio")
        if self.intent_ttl_s < 0.15:
            raise ValueError("intent TTL must cover the existing 150ms spatial patterns")
        self.scheduler()

    @classmethod
    def load(cls, path):
        return cls(**read_json(path))

    def scheduler(self, **changes):
        return replace(
            SchedulerConfig(),
            risk_weights=tuple(self.weights.items()),
            crowded_weights=tuple(self.crowded_weights.items()),
            **changes,
        )


@dataclass(frozen=True)
class Candidate:
    track_id: str
    category: str
    observed_s: float
    confidence: float
    track: Track | None = None
    image_motion: dict | None = None
    inconsistencies: tuple[str, ...] = ()
    visible: bool = True

    def __post_init__(self):
        if (
            not self.track_id
            or not self.category
            or not math.isfinite(self.observed_s)
            or self.observed_s < 0
            or not math.isfinite(self.confidence)
            or not 0 <= self.confidence <= 1
            or type(self.visible) is not bool
        ):
            raise ValueError("invalid hazard candidate")
        if self.track and (
            self.track.track_id != self.track_id or self.track.observed_s != self.observed_s
        ):
            raise ValueError("candidate/metric identity or time mismatch")


@dataclass(frozen=True)
class EvidenceFrame:
    timestamp_s: float
    frame_id: str
    epoch: int
    source: str
    geometry: str
    calibration_id: str | None
    candidates: tuple[Candidate, ...]
    sensor_available: bool
    context: str = "unknown"
    controller_available: bool = True  # explicitly virtual, not inferred BLE health
    timing_available: bool = True
    shutdown: bool = False
    controller_capabilities: tuple = ("virtual_patterns_v1", "bounded_duration", "cancellation")

    def __post_init__(self):
        if (
            not math.isfinite(self.timestamp_s)
            or self.timestamp_s < 0
            or not self.frame_id
            or type(self.epoch) is not int
            or self.epoch < 0
            or not self.source
            or self.geometry not in ("unavailable", "synthetic_metric", "recorded_validated")
            or self.context not in ("unknown", "sparse", "crowded", "camera_motion")
            or any(
                type(v) is not bool
                for v in (
                    self.sensor_available,
                    self.controller_available,
                    self.timing_available,
                    self.shutdown,
                )
            )
        ):
            raise ValueError("invalid evidence frame")
        ids = [c.track_id for c in self.candidates]
        if len(ids) != len(set(ids)) or len(ids) > 128:
            raise ValueError("duplicate IDs or candidate overload")
        if self.geometry != "unavailable" and not self.calibration_id:
            raise ValueError("metric provenance required")

    @classmethod
    def synthetic(cls, snapshot, frame_id, **kwargs):
        return cls(
            snapshot.timestamp_s,
            str(frame_id),
            1,
            "synthetic",
            "synthetic_metric",
            "simulated-noisy-metric-input-not-ground-truth-or-camera-calibration",
            tuple(
                Candidate(t.track_id, t.category, t.observed_s, t.confidence, t)
                for t in snapshot.tracks
            ),
            snapshot.sensor_ok is True,
            snapshot.context,
            **kwargs,
        )

    @classmethod
    def rgb(cls, value, epoch):
        # Deliberately ignore any claimed monocular metric fields, even if supplied.
        return cls(
            value["frame_timestamp_s"],
            str(value["frame_id"]),
            epoch,
            value["input_source"],
            "unavailable",
            None,
            tuple(
                Candidate(
                    t["track_id"],
                    t["category"],
                    t["last_seen_s"],
                    t["confidence_raw"],
                    image_motion={
                        "relative_image_velocity_px_s": t["relative_image_velocity_px_s"],
                        "camera_quality": value["image_motion"],
                    },
                    visible=t["visible"],
                )
                for t in value["tracks"]
            ),
            value["sensor_available"] and value["inference_available"],
            "camera_motion",
        )


@dataclass(frozen=True)
class HapticIntent:
    intent_id: str
    hazard_ids: tuple[str, ...]
    information: str
    priority: str
    direction: str
    pattern: str
    urgency: int
    max_duration_s: float
    created_s: float
    deadline_s: float
    expires_s: float
    cancellation: str = "cancel_on_sensor_controller_fault_resolution_or_shutdown"
    required_capabilities: tuple[str, ...] = (
        "virtual_patterns_v1",
        "bounded_duration",
        "cancellation",
    )
    physical_output: bool = False

    def __post_init__(self):
        if (
            self.physical_output is not False
            or self.pattern not in PATTERNS
            or self.priority not in ("urgent", "awareness", "context")
            or self.direction not in ("left", "center", "right")
            or not 0 <= self.urgency <= 2
            or not self.created_s <= self.deadline_s <= self.expires_s
            or not 0 < self.max_duration_s <= self.expires_s - self.created_s + 1e-9
        ):
            raise ValueError("invalid virtual haptic intent")


class HazardEngine:
    def __init__(self, policy=None, method="risk_gated", *, auto_ack=True):
        if method not in METHODS:
            raise ValueError("unknown comparison method")
        self.policy = policy or Policy()
        self.method = method
        self.policy_digest = hashlib.sha256(
            json.dumps(asdict(self.policy), sort_keys=True).encode()
        ).hexdigest()
        self.auto_ack = auto_ack
        self.algorithm = (
            "A" if method in ("threshold", "temporal") else ("B" if method == "fixed" else "C")
        )
        stage = 1 if method == "risk_fixed" else (2 if method == "risk_no_uncertainty" else 3)
        disabled = ("cooldown",) if method == "no_dedup" else ()
        self.scheduler = EventScheduler(
            self.algorithm, self.policy.scheduler(stage=stage, disabled=disabled)
        )
        self.wrist = VirtualWrist(
            Preferences(notifications_per_minute=self.policy.notification_budget)
        )
        self.states = {}
        self.epoch = None
        self.signature = None
        self.last_delivery = -math.inf
        self.previous = -math.inf
        self.duty = deque()
        self.delivery = {}
        self.delivered = {}

    @staticmethod
    def hazard_id(frame, track_id):
        return "hazard:" + json.dumps(
            [frame.source, frame.calibration_id, frame.epoch, track_id], separators=(",", ":")
        )

    @staticmethod
    def intent_id(frame, sector):
        return "intent:" + json.dumps(
            [frame.source, frame.calibration_id, frame.epoch, frame.frame_id, sector],
            separators=(",", ":"),
        )

    def feedback(self, intent_id, now, accepted=True):
        if not math.isfinite(now) or now < self.previous or type(accepted) is not bool:
            raise ValueError(
                "feedback timestamp must follow source watermark and acceptance is boolean"
            )
        self.previous = now
        entry = self.delivery.get(intent_id)
        if entry is None:
            return {"intent_id": intent_id, "state": "unknown_or_expired_ack"}
        if entry["state"] != "virtual_accepted":
            return {"intent_id": intent_id, "state": "duplicate_or_terminal_ack"}
        if now > entry["expires_s"]:
            entry["state"] = "expired"
        else:
            entry["state"] = "acknowledged" if accepted else "controller_rejected"
        cancellations = (
            self._cancel(now, "cancelled_negative_or_late_ack")
            if entry["state"] != "acknowledged"
            else []
        )
        for key in entry.get("hazard_ids", ()):
            if key in self.states:
                self.states[key]["delivery_state"] = entry["state"]
        return {
            "intent_id": intent_id,
            "state": entry["state"],
            "physical_output": False,
            "cancellations": cancellations,
        }

    def _cancel(self, now, reason):
        self.wrist.cancel(max(now, self.wrist.now))
        cancelled = []
        for key, entry in self.delivery.items():
            if entry["state"] == "virtual_accepted":
                entry["state"] = reason
                cancelled.append({"intent_id": key, "state": reason})
        return cancelled

    def _duty_ok(self, pattern, now):
        window = self.policy.duty_window_s
        while self.duty and self.duty[0][1] <= now - window:
            self.duty.popleft()
        # Conservatively count full prospective pattern, not just elapsed pulses.
        for motor in range(4):
            used = sum(
                max(0, end - max(start, now - window)) for start, end, m in self.duty if m == motor
            )
            added = sum(duration for _, duration, motors in PATTERNS[pattern][1] if motor in motors)
            if used + added > self.policy.duty_limit_s + 1e-9:
                return False
        return True

    def step(self, frame):
        started = perf_counter_ns()
        now = frame.timestamp_s
        fault = []
        if now <= self.previous:
            fault.append("out_of_order_or_duplicate_frame")
        if not frame.sensor_available:
            fault.append("sensor_unavailable")
        if not frame.controller_available:
            fault.append("controller_unavailable")
        if not {"virtual_patterns_v1", "bounded_duration", "cancellation"} <= set(
            frame.controller_capabilities
        ):
            fault.append("controller_capabilities_missing")
        if not frame.timing_available:
            fault.append("timing_budget_exceeded")
        if frame.shutdown:
            fault.append("emergency_shutdown")
        trace = {
            "schema": "echotouch.hazard.v1",
            "source_frame": frame.frame_id,
            "timestamp_s": now,
            "epoch": frame.epoch,
            "source": frame.source,
            "geometry": frame.geometry,
            "calibration_id": frame.calibration_id,
            "method": self.method,
            "algorithm": self.algorithm,
            "input_candidates": [asdict(c) for c in frame.candidates],
            "availability": {
                "sensor": frame.sensor_available,
                "controller": frame.controller_available,
                "timing": frame.timing_available,
                "shutdown": frame.shutdown,
            },
            "policy_revision": self.policy.revision,
            "policy_payload_sha256": self.policy_digest,
            "delivery_mode": "virtual_auto_ack" if self.auto_ack else "virtual_external_ack",
            "faults": fault,
            "hazards": [],
            "input_refusals": [
                {"track_id": c.track_id, "reason": "input_capacity"}
                for c in frame.candidates[self.policy.max_candidates :]
            ],
            "intents": [],
            "delivery": [],
            "physical_output": False,
            "guidance": "unavailable",
            "queue": {},
            "calibrated_risk_probability": None,
            "abstention_reasons": list(fault)
            + (["depth_unavailable"] if frame.geometry == "unavailable" else []),
        }
        if now <= self.previous:
            trace["delivery"].extend(self._cancel(self.previous, "cancelled_time_discontinuity"))
            self.states.clear()
            self.scheduler = EventScheduler(self.algorithm, self.scheduler.config)
            self.signature = None
            trace["processing_ns"] = perf_counter_ns() - started
            trace["queue"] = {
                "pending": 0,
                "capacity": self.policy.max_candidates,
                "ack_pending": 0,
            }
            trace["status"] = "abstained"
            return trace
        self.previous = now
        for key, entry in list(self.delivery.items()):
            if now > entry["expires_s"] and entry["state"] == "virtual_accepted":
                entry["state"] = "expired"
                trace["delivery"].append({"intent_id": key, "state": "ack_timeout"})
                trace["delivery"].extend(self._cancel(now, "cancelled_ack_timeout"))
                fault.append("output_ack_expired")
            if now - entry["created_s"] > 60:
                self.delivery.pop(key)
        while len(self.delivery) > 128:
            self.delivery.pop(next(iter(self.delivery)))
        self.delivered = {k: v for k, v in self.delivered.items() if now - v <= self.policy.dedup_s}
        signature = (frame.epoch, frame.source, frame.geometry, frame.calibration_id)
        if signature != self.signature or fault:
            trace["delivery"].extend(self._cancel(now, "cancelled_source_or_controller_change"))
            trace["hazards"].extend(
                {
                    "hazard_id": key,
                    "state": "cancelled",
                    "reason": list(fault) or ["source_signature_changed"],
                }
                for key in sorted(self.states)
            )
            self.states.clear()
            self.scheduler = EventScheduler(self.algorithm, self.scheduler.config)
            self.epoch = frame.epoch
            self.signature = signature
        for key, state in list(self.states.items()):
            if now - state["observed_s"] > self.policy.retention_s:
                trace["hazards"].append(
                    {"hazard_id": key, "state": "resolved", "reason": "track_expired"}
                )
                self.states.pop(key)
        eligible = []
        for candidate in frame.candidates[: self.policy.max_candidates]:
            key = self.hazard_id(frame, candidate.track_id)
            prior = self.states.get(key)
            history = deque(prior["history"] if prior else (), maxlen=self.policy.history_length)
            if (
                not fault
                and candidate.visible
                and not candidate.inconsistencies
                and 0 <= now - candidate.observed_s <= self.policy.max_age_s
                and (not prior or candidate.observed_s > prior["observed_s"])
            ):
                history.append((candidate.observed_s, candidate.confidence))
            first = prior["first_s"] if prior else candidate.observed_s
            contradictions = list(candidate.inconsistencies)
            if prior and prior["category"] != candidate.category:
                contradictions.append("semantic_change")
            age = now - candidate.observed_s
            missing = list(fault)
            if frame.geometry == "unavailable" or candidate.track is None:
                missing.append("depth_or_metric_geometry_unavailable")
            if not 0 <= age <= self.policy.max_age_s:
                missing.append("stale_or_future_observation")
            if not candidate.visible:
                missing.append("occluded_or_not_currently_observed")
            if contradictions:
                missing.append("inconsistent_evidence")
                history.clear()
                first = candidate.observed_s
            if prior and candidate.observed_s < prior["observed_s"]:
                missing.append("track_time_regressed")
            temporal = self.method not in ("threshold", "fixed")
            if temporal and (
                len(history) < self.policy.minimum_observations
                or candidate.observed_s - first + 1e-9 < self.policy.persistence_s
            ):
                missing.append("insufficient_temporal_support")
            gated = self.method in ("risk_gated", "no_motion_gate", "no_dedup")
            if gated and (
                candidate.confidence < self.policy.min_confidence
                or (
                    candidate.track is not None
                    and candidate.track.depth_std_m > self.policy.max_depth_std_m
                )
            ):
                missing.append("uncertainty_gate")
            if (
                self.method in ("risk_gated", "no_dedup", "risk_same_score_no_gate")
                and frame.context == "camera_motion"
            ):
                missing.append("camera_motion_unverified")
            if self.method != "no_dedup" and key in self.delivered:
                missing.append("delivered_repeat_suppressed")
            anchor = history[-1][0] if history else now
            evidence_confidence = (
                (
                    sum(
                        q * math.exp(-math.log(2) * (anchor - t) / self.policy.evidence_half_life_s)
                        for t, q in history
                    )
                    / sum(
                        math.exp(-math.log(2) * (anchor - t) / self.policy.evidence_half_life_s)
                        for t, _ in history
                    )
                )
                if history
                else 0.0
            )
            state = {
                "first_s": first,
                "observed_s": candidate.observed_s,
                "category": candidate.category,
                "history": history,
                "delivery_state": prior.get("delivery_state", "not_delivered")
                if prior
                else "not_delivered",
            }
            if (
                not fault
                and 0 <= age <= self.policy.max_age_s
                and (not prior or candidate.observed_s >= prior["observed_s"])
            ):
                self.states[key] = state
            risk = None
            if candidate.track is not None and frame.geometry != "unavailable":
                track = replace(candidate.track, persistence_s=max(0, candidate.observed_s - first))
                context = (
                    "unknown"
                    if self.method == "no_motion_gate" and frame.context == "camera_motion"
                    else frame.context
                )
                risk = assess(track, context, len(frame.candidates), self.scheduler.config)
                if not missing:
                    eligible.append(track)
            trace["hazards"].append(
                {
                    "hazard_id": key,
                    "track_ids": [candidate.track_id],
                    "category": candidate.category,
                    "observation_age_s": age,
                    "confidence_raw": candidate.confidence,
                    "evidence_confidence_decayed_heuristic": evidence_confidence
                    * math.exp(-math.log(2) * max(0, age) / self.policy.evidence_half_life_s),
                    "evidence_confidence_mean_heuristic": sum(q for _, q in history) / len(history)
                    if history
                    else None,
                    "history": list(history),
                    "inconsistencies": contradictions,
                    "relative_image_motion": candidate.image_motion,
                    "metric_track": asdict(candidate.track)
                    if frame.geometry != "unavailable" and candidate.track
                    else None,
                    "missing_evidence": missing,
                    "risk": asdict(risk) if risk else None,
                    "risk_score_kind": "heuristic_not_probability",
                    "state": "evidence_supported_spatial_hazard"
                    if not missing
                    and risk is not None
                    and (risk.score >= self.scheduler.config.enter_score or risk.urgency >= 1)
                    else ("potentially_relevant" if len(history) > 1 else "object_detected"),
                    "alert_state": "not_eligible",
                }
            )
        # Retain at most policy capacity, deterministically newest evidence first.
        self.states = dict(
            sorted(self.states.items(), key=lambda x: (-x[1]["observed_s"], x[0]))[
                : self.policy.max_candidates
            ]
        )
        for key in list(self.scheduler.pending):
            if (
                now - self.scheduler.pending[key]
                > self.scheduler.config.max_defer_s + self.policy.intent_ttl_s
            ):
                trace["delivery"].append({"track_id": key, "state": "pending_expired"})
                self.scheduler.pending.pop(key)
        context = (
            "unknown"
            if self.method == "no_motion_gate" and frame.context == "camera_motion"
            else frame.context
        )
        step = self.scheduler.step(
            Snapshot(now, tuple(eligible), context, not fault and frame.geometry != "unavailable")
        )
        trace["scheduler"] = asdict(step)
        decision_map = {d.track_id: d for d in step.decisions}
        for item in trace["hazards"]:
            if "track_ids" in item:
                decision = decision_map.get(item["track_ids"][0])
                item["scheduler_reason"] = decision.reason if decision else "evidence_gate"
                if decision and decision.reason == "emitted":
                    item["state"] = "evidence_supported_spatial_hazard"
                    item["alert_state"] = "alert_eligible"
                item["priority"] = ("context", "awareness", "urgent")[
                    next((c.urgency for c in step.cues if item["track_ids"][0] in c.track_ids), 0)
                ]
        allowed = []
        from echotouch.tactile import obstacle_pattern

        for cue in step.cues:
            pattern = obstacle_pattern(cue.sector)
            ids = tuple(self.hazard_id(frame, key) for key in cue.track_ids)
            intent = HapticIntent(
                self.intent_id(frame, cue.sector),
                ids,
                "spatial_awareness",
                ("context", "awareness", "urgent")[cue.urgency],
                ("left", "center", "center", "right")[cue.sector],
                pattern,
                cue.urgency,
                max(o + d for o, d, _ in PATTERNS[pattern][1]),
                now,
                now + self.policy.intent_ttl_s,
                now + self.policy.intent_ttl_s,
            )
            trace["intents"].append(asdict(intent))
            if self._duty_ok(pattern, now):
                allowed.append(cue)
            else:
                trace["delivery"].append(
                    {"intent_id": intent.intent_id, "state": "duty_limit_refused"}
                )
        if allowed and now - self.last_delivery + 1e-9 < self.scheduler.config.min_gap_s:
            trace["delivery"].append({"state": "global_minimum_spacing"})
            allowed = []
        if sum(e["state"] == "virtual_accepted" for e in self.delivery.values()) >= 128:
            trace["delivery"].append({"state": "ack_queue_full"})
            allowed = []
        messages = dispatch(self.wrist, tuple(allowed), now) if not fault else []
        for message in messages:
            cue = message["cue"]
            intent_id = self.intent_id(frame, cue["sector"])
            accepted = message["reason"] == "emitted"
            trace["delivery"].append(
                {
                    "intent_id": intent_id,
                    "state": "virtual_accepted" if accepted else message["reason"],
                    "pattern": message["pattern"],
                    "cue": cue,
                    "physical_output": False,
                }
            )
            if accepted:
                self.last_delivery = now
                while len(self.delivery) >= 128:
                    old_key = next(
                        k for k, v in self.delivery.items() if v["state"] != "virtual_accepted"
                    )
                    self.delivery.pop(old_key)
                    trace["delivery"].append({"intent_id": old_key, "state": "ack_history_evicted"})
                self.delivery[intent_id] = {
                    "state": "virtual_accepted",
                    "created_s": now,
                    "expires_s": now + self.policy.intent_ttl_s,
                    "hazard_ids": tuple(self.hazard_id(frame, key) for key in cue["track_ids"]),
                }
                for key in cue["track_ids"]:
                    hazard_key = self.hazard_id(frame, key)
                    self.delivered[hazard_key] = now
                    if hazard_key in self.states:
                        self.states[hazard_key]["delivery_state"] = "virtual_accepted"
                for offset, duration, motors in PATTERNS[message["pattern"]][1]:
                    self.duty.extend(
                        (now + offset, now + offset + duration, motor) for motor in motors
                    )
                if self.auto_ack:
                    trace["delivery"].append(self.feedback(intent_id, now))
        for item in trace["hazards"]:
            if item["hazard_id"] in self.states:
                item["last_delivery_state"] = self.states[item["hazard_id"]].get(
                    "delivery_state", "not_delivered"
                )
        trace["duty"] = {
            "window_s": self.policy.duty_window_s,
            "limit_s": self.policy.duty_limit_s,
            "reserved_per_motor_s": [
                sum(
                    max(0, end - max(start, now - self.policy.duty_window_s))
                    for start, end, m in self.duty
                    if m == motor
                )
                for motor in range(4)
            ],
        }
        trace["queue"] = {
            "pending": len(self.scheduler.pending),
            "input_overflow": max(0, len(frame.candidates) - self.policy.max_candidates),
            "capacity": self.policy.max_candidates,
            "ack_pending": sum(e["state"] == "virtual_accepted" for e in self.delivery.values()),
        }
        trace["status"] = (
            "abstained" if fault or frame.geometry == "unavailable" else "virtual_research_only"
        )
        trace["processing_ns"] = perf_counter_ns() - started
        return trace
