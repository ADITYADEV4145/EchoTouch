"""Versioned, deliberately small configuration with explicit validation."""

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    schema_version: int = 1
    threshold_m: float = 2.0
    min_confidence: float = 0.5
    min_valid_fraction: float = 0.5
    depth_support_pixels: int = 3
    depth_support_tolerance_m: float = 0.05
    pulse_s: float = 0.2
    intensity: float = 0.7

    def __post_init__(self) -> None:
        if self.schema_version != 1:
            raise ValueError("unsupported configuration schema")
        if type(self.depth_support_pixels) is not int or not 3 <= self.depth_support_pixels <= 9:
            raise ValueError("depth_support_pixels must be an integer in 3..9")
        for name in ("threshold_m", "pulse_s", "depth_support_tolerance_m"):
            value = getattr(self, name)
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be finite and positive")
        for name in ("min_confidence", "min_valid_fraction", "intensity"):
            value = getattr(self, name)
            if not math.isfinite(value) or not 0 < value <= 1:
                raise ValueError(f"{name} must be in (0, 1]")

    @classmethod
    def load(cls, path: Path) -> "Config":
        return cls(**json.loads(path.read_text()))

    def to_dict(self) -> dict:
        return asdict(self)
