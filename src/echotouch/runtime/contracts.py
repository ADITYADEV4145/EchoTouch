"""Versioned metadata around existing typed sensor/evidence/intent/wire contracts."""

import math
from dataclasses import asdict, dataclass
from enum import StrEnum


class Mode(StrEnum):
    SIMULATION = "simulation"
    REPLAY = "offline_replay"
    LIVE = "live_perception"
    BENCH = "haptic_bench"
    INTEGRATED = "integrated_diagnostic"
    GUIDANCE = "physical_guidance"


class Stage(StrEnum):
    FRAME = "camera_frame"
    OBSERVATION = "sensor_observation"
    PERCEPTION = "perception"
    SCENE = "tracked_scene"
    EVIDENCE = "hazard_evidence"
    INTENT = "alert_intent"
    COMMAND = "motor_command"
    ACK = "acknowledgment"
    HEALTH = "health"


@dataclass(frozen=True)
class Message:
    identity: str
    parent: str | None
    source: str
    schema: str
    stage: Stage
    monotonic_s: float
    clock_domain: str
    source_s: float
    max_age_s: float
    status: str
    duration_ns: int = 0
    queue_residence_ns: int | None = None
    reasons: tuple[str, ...] = ()
    host_emitted_ns: int = 0

    def __post_init__(self):
        if (
            not isinstance(self.stage, Stage)
            or not self.identity
            or not self.source
            or not self.schema
            or not self.status
            or self.clock_domain not in ("host_monotonic", "simulation", "recorded")
            or not all(
                math.isfinite(x) and x >= 0
                for x in (self.monotonic_s, self.source_s, self.max_age_s)
            )
            or type(self.duration_ns) is not int
            or self.duration_ns < 0
            or (self.queue_residence_ns is not None and self.queue_residence_ns < 0)
        ):
            raise ValueError("invalid runtime message metadata")

    def json(self):
        return asdict(self)
