"""Explicit registered axial-depth camera and image-detection contracts."""

import math
from dataclasses import dataclass
from enum import Enum


class CameraMotion(Enum):
    UNKNOWN = "unknown"
    STATIONARY_VERIFIED = "stationary_verified"


@dataclass(frozen=True)
class CameraModel:
    width: int
    height: int
    fx: float
    fy: float
    cx: float
    cy: float
    calibration_id: str

    def __post_init__(self) -> None:
        if any(type(v) is not int or v <= 0 for v in (self.width, self.height)):
            raise ValueError("camera dimensions must be positive integers")
        if not all(math.isfinite(v) for v in (self.fx, self.fy, self.cx, self.cy)):
            raise ValueError("camera intrinsics must be finite")
        if (
            self.fx <= 0
            or self.fy <= 0
            or not (0 <= self.cx < self.width and 0 <= self.cy < self.height)
        ):
            raise ValueError("invalid focal lengths or principal point")
        if not isinstance(self.calibration_id, str) or not self.calibration_id:
            raise ValueError("calibration provenance is required")


@dataclass(frozen=True)
class Detection:
    # Half-open pixel edges in the original registered RGB image.
    box_xyxy: tuple[float, float, float, float]
    category: str
    confidence: float

    def __post_init__(self) -> None:
        if len(self.box_xyxy) != 4 or not all(map(math.isfinite, self.box_xyxy)):
            raise ValueError("box must have four finite edges")
        x1, y1, x2, y2 = self.box_xyxy
        if not (0 <= x1 < x2 and 0 <= y1 < y2):
            raise ValueError("box must be nonempty and nonnegative")
        if not isinstance(self.category, str) or not self.category:
            raise ValueError("category must be a nonempty string")
        if not math.isfinite(self.confidence) or not 0 <= self.confidence <= 1:
            raise ValueError("detection confidence must be in [0,1]")
