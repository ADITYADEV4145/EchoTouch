"""Logical pulse transport and deterministic simulator; no physical actuation."""

import math
from dataclasses import dataclass
from typing import Protocol

from echotouch.config import Config
from echotouch.scheduler import Alert


@dataclass(frozen=True)
class Pulse:
    motor: int
    start_s: float
    duration_s: float
    intensity: float


class HapticOutput(Protocol):
    def send(self, pulse: Pulse) -> None: ...


def encode(alert: Alert, config: Config) -> Pulse:
    return Pulse(alert.sector, alert.timestamp_s, config.pulse_s, config.intensity)


class HapticSimulator:
    def __init__(self) -> None:
        self.events: list[Pulse] = []

    def send(self, pulse: Pulse) -> None:
        if not isinstance(pulse.motor, int) or not 0 <= pulse.motor < 4:
            raise ValueError("motor must be 0..3")
        if not all(math.isfinite(v) for v in (pulse.start_s, pulse.duration_s, pulse.intensity)):
            raise ValueError("pulse values must be finite")
        if pulse.start_s < 0 or pulse.duration_s <= 0 or not 0 <= pulse.intensity <= 1:
            raise ValueError("invalid pulse range")
        self.events.append(pulse)

    def state_at(self, timestamp_s: float) -> tuple[float, ...]:
        if not math.isfinite(timestamp_s) or timestamp_s < 0:
            raise ValueError("query timestamp must be finite and nonnegative")
        state = [0.0] * 4
        for event in self.events:
            if event.start_s <= timestamp_s < event.start_s + event.duration_s:
                state[event.motor] = max(state[event.motor], event.intensity)
        return tuple(state)
