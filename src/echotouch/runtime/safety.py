"""Central safety state; no configuration can qualify physical guidance."""

from collections import deque
from dataclasses import dataclass
from enum import StrEnum

from echotouch.runtime.contracts import Mode


class State(StrEnum):
    STARTING = "STARTING"
    DIAGNOSTIC = "DIAGNOSTIC"
    READY_FOR_VALIDATION = "READY_FOR_VALIDATION"
    GUIDANCE_ENABLED = "GUIDANCE_ENABLED"
    DEGRADED = "DEGRADED"
    GUIDANCE_UNAVAILABLE = "GUIDANCE_UNAVAILABLE"
    FAULT = "FAULT"
    SHUTDOWN = "SHUTDOWN"


@dataclass(frozen=True)
class Health:
    camera: bool = True
    depth: bool = False
    calibration: bool = False
    inference: bool = True
    tracks: bool = True
    fresh: bool = True
    controller: bool = False
    ack: bool = True
    operator: bool = False
    firmware_watchdog: bool = False
    resources: bool = True

    def __post_init__(self):
        if any(type(v) is not bool for v in self.__dict__.values()):
            raise ValueError("health assertions must be explicit booleans")


class Supervisor:
    def __init__(self, mode):
        self.mode = Mode(mode)
        self.state = State.STARTING
        self.history = deque(maxlen=128)
        self.reasons = ()
        self.latched = False

    def transition(self, state, now, reasons=()):
        if self.state == State.SHUTDOWN:
            return
        if state == State.GUIDANCE_ENABLED:
            raise PermissionError("No qualified physical guidance path exists")
        if self.state != state or self.reasons != tuple(reasons):
            self.history.append(
                {"from": self.state, "to": state, "monotonic_s": now, "reasons": list(reasons)}
            )
        self.state = state
        self.reasons = tuple(reasons)

    def update(self, h, now, *, critical=()):
        if self.state == State.SHUTDOWN:
            return self.state
        if critical:
            self.latched = True
        if self.latched:
            self.transition(State.FAULT, now, critical or self.reasons)
        elif not all((h.camera, h.inference, h.fresh, h.resources)):
            self.transition(
                State.DEGRADED,
                now,
                tuple(
                    k + "_unavailable"
                    for k in ("camera", "inference", "fresh", "resources")
                    if not getattr(h, k)
                ),
            )
        elif not h.depth or not h.calibration:
            self.transition(State.GUIDANCE_UNAVAILABLE, now, ("depth_or_calibration_unqualified",))
        elif not all((h.controller, h.ack, h.tracks, h.firmware_watchdog)):
            self.transition(State.DIAGNOSTIC, now, ("validation_requirements_incomplete",))
        else:
            self.transition(
                State.READY_FOR_VALIDATION, now, ("physical_guidance_still_unqualified",)
            )
        return self.state

    def virtual_allowed(self, h):
        return (
            self.mode in (Mode.SIMULATION, Mode.REPLAY, Mode.INTEGRATED)
            and self.state == State.READY_FOR_VALIDATION
            and h.operator
            and not self.latched
        )
