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
    LIVE_RGB_DIAGNOSTIC = "live_rgb_diagnostic"
    LIVE_RGBD_DIAGNOSTIC = "live_rgbd_diagnostic"
    HAPTIC_BENCH_TEST = "haptic_bench_test"
    INTEGRATED_BENCH_TEST = "integrated_bench_test"
    VALIDATED_GUIDANCE = "validated_guidance"

    @classmethod
    def _missing_(cls, value):
        if isinstance(value, str) and value in cls.__members__:
            return cls.__members__[value]
        return None

    @property
    def live(self):
        return self in (self.LIVE, self.LIVE_RGB_DIAGNOSTIC, self.LIVE_RGBD_DIAGNOSTIC)

    @property
    def bench(self):
        return self in (self.BENCH, self.HAPTIC_BENCH_TEST)

    @property
    def integrated(self):
        return self in (self.INTEGRATED, self.INTEGRATED_BENCH_TEST)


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
