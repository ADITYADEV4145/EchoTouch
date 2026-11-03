"""Robust central-box depth with explicit ambiguity, not object ground truth."""

import math
from dataclasses import dataclass

import numpy as np

from echotouch.input import Frame
from echotouch.vision.contracts import CameraModel, Detection


@dataclass(frozen=True)
class BoxObservation:
    detection: Detection
    position_m: tuple[float, float, float] | None
    depth_std_m: float | None
    valid_fraction: float
    support_pixels: int
    status: str


def estimate_box(frame: Frame, detection: Detection, camera: CameraModel) -> BoxObservation:
    """Axial z in meters; use a central 60% ROI, >=6 pixels and >=50% coverage.

    Median/MAD and percentile spread are robust summaries, not calibrated sensor
    covariance. Reject mixed-depth boxes rather than choose a presumed foreground.
    """
    if frame.depth_m.shape != (camera.height, camera.width):
        raise ValueError("frame resolution does not match camera calibration")
    x1, y1, x2, y2 = detection.box_xyxy
    if x2 > camera.width or y2 > camera.height:
        raise ValueError("box outside registered image")
    dx, dy = (x2 - x1) * 0.2, (y2 - y1) * 0.2
    left, top = math.floor(x1 + dx), math.floor(y1 + dy)
    right, bottom = math.ceil(x2 - dx), math.ceil(y2 - dy)
    depth = frame.depth_m[top:bottom, left:right]
    quality = frame.confidence[top:bottom, left:right]
    valid = np.isfinite(depth) & (depth > 0) & (quality >= 0.5)
    count, coverage = int(valid.sum()), float(valid.mean())
    if count < 6 or coverage < 0.5:
        return BoxObservation(detection, None, None, coverage, count, "insufficient_depth")
    values = depth[valid]
    z = float(np.median(values))
    spread = float(np.percentile(values, 90) - np.percentile(values, 10))
    std = max(0.03, float(1.4826 * np.median(np.abs(values - z))), spread / 2)
    if spread > max(0.25, 0.35 * z):
        return BoxObservation(detection, None, std, coverage, count, "ambiguous")
    u, v = (x1 + x2) / 2, (y1 + y2) / 2
    position = ((u - camera.cx) * z / camera.fx, (v - camera.cy) * z / camera.fy, z)
    return BoxObservation(detection, position, std, coverage, count, "measured")
