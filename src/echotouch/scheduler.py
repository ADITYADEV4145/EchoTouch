"""System A: one event per near sector per input frame. Deliberately no suppression."""

import math
from dataclasses import dataclass

from echotouch.config import Config
from echotouch.perception import Observation


@dataclass(frozen=True)
class Alert:
    timestamp_s: float
    sector: int
    distance_m: float
    kind: str = "proximity"


class ThresholdScheduler:
    def __init__(self, config: Config) -> None:
        self.config = config

    def schedule(self, observations: tuple[Observation, ...], timestamp_s: float) -> list[Alert]:
        if not math.isfinite(timestamp_s) or timestamp_s < 0:
            raise ValueError("invalid scheduling timestamp")
        return [
            Alert(timestamp_s, o.sector, o.distance_m)
            for o in observations
            if o.distance_m is not None and 0 < o.distance_m <= self.config.threshold_m
        ]
