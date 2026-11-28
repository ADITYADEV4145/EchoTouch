"""Background image-flow diagnostics. Never a calibrated 3D ego-motion estimate."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ImageMotion:
    status: str
    shift_px: tuple[float, float] | None = None
    support_fraction: float = 0.0
    residual_px: float | None = None
    quality_heuristic: float = 0.0
    metric_motion_available: bool = False


class RGBMotion:
    def __init__(self):
        self.previous = None

    def update(self, rgb, now, detections=()):
        import cv2

        scale = min(1, 160 / rgb.shape[1])
        grey = cv2.cvtColor(cv2.resize(rgb, None, fx=scale, fy=scale), cv2.COLOR_RGB2GRAY)
        mask = np.full(grey.shape, 255, np.uint8)
        for detection in detections:
            x1, y1, x2, y2 = [int(x * scale) for x in detection.box_xyxy]
            mask[y1:y2, x1:x2] = 0
        prior = self.previous
        self.previous = (grey, now, mask)
        if prior is None:
            return ImageMotion("initializing")
        old, timestamp, old_mask = prior
        if old.shape != grey.shape or not 0 < now - timestamp <= 0.5:
            return ImageMotion("gap_or_shape_change")
        points = cv2.goodFeaturesToTrack(old, 100, 0.02, 5, mask=old_mask)
        if points is None or len(points) < 12:
            return ImageMotion("insufficient_background_texture")
        moved, status, _ = cv2.calcOpticalFlowPyrLK(old, grey, points, None)
        if moved is None or status is None:
            return ImageMotion("flow_unavailable")
        back, back_status, _ = cv2.calcOpticalFlowPyrLK(grey, old, moved, None)
        if back is None or back_status is None:
            return ImageMotion("flow_unavailable")
        valid = (
            (status[:, 0] == 1)
            & (back_status[:, 0] == 1)
            & (np.linalg.norm(back[:, 0] - points[:, 0], axis=1) < 1)
        )
        if valid.sum() < 12:
            return ImageMotion("insufficient_flow_support")
        delta = (moved[:, 0] - points[:, 0])[valid] / scale
        shift = np.median(delta, axis=0)
        residual = np.linalg.norm(delta - shift, axis=1)
        support = float((residual < 2).mean())
        spread = float(np.median(residual))
        quality = support * min(1, int(valid.sum()) / 40)
        if not np.isfinite(delta).all() or support < 0.7 or spread > 2:
            return ImageMotion(
                "nonrigid_or_ambiguous",
                support_fraction=support,
                residual_px=spread,
                quality_heuristic=quality,
            )
        if np.linalg.norm(shift) > 0.1 * rgb.shape[1]:
            return ImageMotion(
                "fast_pan_abstained",
                support_fraction=support,
                residual_px=spread,
                quality_heuristic=quality,
            )
        return ImageMotion(
            "supported_background_translation", tuple(map(float, shift)), support, spread, quality
        )
