"""Offline orchestration; observation and status events remain separate."""

import math
from collections.abc import Iterable
from dataclasses import dataclass, field
from time import perf_counter_ns

from echotouch.config import Config
from echotouch.haptics import HapticSimulator, Pulse, encode
from echotouch.input import Frame
from echotouch.perception import observe
from echotouch.scheduler import Alert, ThresholdScheduler


@dataclass(frozen=True)
class Status:
    timestamp_s: float
    kind: str
    unknown_sectors: tuple[int, ...]


@dataclass
class RunResult:
    alerts: list[Alert] = field(default_factory=list)
    status: list[Status] = field(default_factory=list)
    scheduler_ns: list[int] = field(default_factory=list)
    simulator: HapticSimulator = field(default_factory=HapticSimulator)
    frame_count: int = 0


def run(source: Iterable[Frame], config: Config) -> RunResult:
    result = RunResult()
    scheduler = ThresholdScheduler(config)
    previous_time = -math.inf
    previous_unknown: tuple[int, ...] = ()
    for frame in source:
        if frame.timestamp_s <= previous_time:
            raise ValueError("timestamps must be strictly increasing")
        previous_time = frame.timestamp_s
        observations = observe(frame, config)
        unknown = tuple(o.sector for o in observations if o.distance_m is None)
        if unknown != previous_unknown:
            kind = "sensor_unknown" if unknown else "sensor_recovered"
            result.status.append(Status(frame.timestamp_s, kind, unknown))
            if unknown:
                # Experimental status vocabulary: two low-intensity all-motor pulses.
                for motor in range(4):
                    for offset in (0.0, 0.16):
                        result.simulator.send(Pulse(motor, frame.timestamp_s + offset, 0.08, 0.25))
            previous_unknown = unknown
        start = perf_counter_ns()
        alerts = scheduler.schedule(observations, frame.timestamp_s)
        result.scheduler_ns.append(perf_counter_ns() - start)
        result.alerts.extend(alerts)
        for alert in alerts:
            result.simulator.send(encode(alert, config))
        result.frame_count += 1
    return result
