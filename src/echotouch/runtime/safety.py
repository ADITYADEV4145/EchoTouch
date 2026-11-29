"""Central safety state; no configuration can qualify physical guidance."""

from collections import deque
from dataclasses import dataclass
from enum import StrEnum

from echotouch.runtime.contracts import Mode


class State(StrEnum):
    STARTING = "STARTING"
    DIAGNOSTIC = "DIAGNOSTIC"
    READY_FOR_VALIDATION = "READY_FOR_VALIDATION"
    READY_FOR_BENCH = "READY_FOR_BENCH"
    BENCH_ACTIVE = "BENCH_ACTIVE"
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
    emergency: bool = False
    power_warning: bool = False
    thermal_warning: bool = False
    bench_capable: bool = False
    evidence: bool = False

    def __post_init__(self):
        if any(type(v) is not bool for v in self.__dict__.values()):
            raise ValueError("health assertions must be explicit booleans")


class Supervisor:
    def __init__(self, mode, *, integration=False):
        self.integration = integration
        self.mode = Mode(mode)
        self.state = State.STARTING
        self.history = deque(maxlen=128)
        self.reasons = ()
        self.latched = False

    def transition(self, state, now, reasons=()):
        if self.state == State.SHUTDOWN:
            return
        if (
            self.integration
            and self.state == State.FAULT
            and state not in (State.FAULT, State.SHUTDOWN)
        ):
            raise PermissionError("Fault recovery requires a new runtime session")
        if (
            self.integration
            and state == State.BENCH_ACTIVE
            and self.state not in (State.READY_FOR_BENCH, State.BENCH_ACTIVE)
        ):
            raise PermissionError("Bench output requires the explicit ready state first")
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
        if self.integration and (h.emergency or h.power_warning or h.thermal_warning):
            critical = (
                *critical,
                *(
                    name
                    for name in ("emergency", "power_warning", "thermal_warning")
                    if getattr(h, name)
                ),
            )
        if critical:
            self.latched = True
        if self.latched:
            self.transition(State.FAULT, now, critical or self.reasons)
        elif self.integration and self.mode.bench:
            if h.controller and h.ack and h.firmware_watchdog and h.bench_capable and h.resources:
                self.transition(
                    State.BENCH_ACTIVE if h.operator else State.READY_FOR_BENCH,
                    now,
                    ("virtual_bench_only" if h.operator else "read_only_bench",),
                )
            else:
                self.transition(State.DIAGNOSTIC, now, ("bench_handshake_incomplete",))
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
            self.mode in (Mode.SIMULATION, Mode.REPLAY, Mode.INTEGRATED, Mode.INTEGRATED_BENCH_TEST)
            and self.state == State.READY_FOR_VALIDATION
            and h.operator
            and not self.latched
        )

    def bench_allowed(self, health):
        return (
            self.integration
            and self.mode.bench
            and self.state == State.BENCH_ACTIVE
            and health.operator
            and health.bench_capable
            and health.controller
            and health.ack
            and not self.latched
            and not health.emergency
        )
