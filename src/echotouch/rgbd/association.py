"""Camera-relative ROI estimates; boxes are not independently labeled object surfaces."""

import math
from dataclasses import dataclass

import numpy as np

from echotouch.input import Frame
from echotouch.rgbd.calibration import MountState, align_depth
from echotouch.vision.depth import BoxObservation, estimate_box


@dataclass(frozen=True)
class Association:
    detection: object
    timestamp_s: float
    clock: str
    source_origin: str
    status: str
    reasons: tuple[str, ...]
    axial_m: float | None = None
    distance_m: float | None = None
    position_m: tuple | None = None
    random_std_m: float | None = None
    systematic_std_m: float | None = None
    timing_std_m: float | None = None
    total_std_m: float | None = None
    sample_count: int = 0
    valid_ratio: float = 0
    units: str = "m"
    method: str = "central60_median_MAD_spread"
    uncertainty_interpretation: str = "propagated robust/design proxies, not calibrated probability"

    @property
    def metric_usable(self):
        return self.position_m is not None and self.total_std_m is not None and not self.reasons

    def box_observation(self):
        return BoxObservation(
            self.detection,
            self.position_m if self.metric_usable else None,
            self.total_std_m,
            self.valid_ratio,
            self.sample_count,
            self.status,
        )


def associate(
    pair,
    detection,
    calibration,
    *,
    utc,
    mount=None,
    occluded=False,
    allow_approximate_recorded=False,
    speed_bound_m_s=None,
):
    mount = mount or MountState()
    missing = []
    base = dict(
        detection=detection,
        timestamp_s=pair.measurement_s,
        clock=pair.clock,
        source_origin=pair.rgb.origin,
    )
    if calibration is None:
        return Association(**base, status="unavailable", reasons=("calibration_absent",))
    missing.extend(calibration.check(pair, mount, utc))
    if pair.quality != "synced" and not (
        pair.rgb.origin == "recorded" and allow_approximate_recorded
    ):
        missing.append("pair_not_synchronized")
    if occluded:
        missing.append("occluded_detection")
    c = calibration.rgb.camera
    x1, y1, x2, y2 = detection.box_xyxy
    if x1 <= 0 or y1 <= 0 or x2 >= c.width or y2 >= c.height:
        missing.append("partial_or_outside_image")
    if missing:
        return Association(**base, status="unavailable", reasons=tuple(missing))
    z = align_depth(pair, calibration)
    frame = Frame(pair.measurement_s, pair.rgb.sample.image, z, np.isfinite(z).astype(np.float32))
    box = estimate_box(frame, detection, c)
    if box.position_m is None:
        return Association(
            **base,
            status="unavailable",
            reasons=(box.status,),
            sample_count=box.support_pixels,
            valid_ratio=box.valid_fraction,
        )
    left, top = math.floor(x1 + 0.2 * (x2 - x1)), math.floor(y1 + 0.2 * (y2 - y1))
    right, bottom = math.ceil(x2 - 0.2 * (x2 - x1)), math.ceil(y2 - 0.2 * (y2 - y1))
    roi = z[top:bottom, left:right]
    values = roi[np.isfinite(roi)]
    depth = float(np.median(values))
    spread = float(np.percentile(values, 90) - np.percentile(values, 10))
    if spread > max(0.15, 0.1 * depth):
        return Association(
            **base,
            status="unavailable",
            reasons=("foreground_background_mixture",),
            sample_count=len(values),
            valid_ratio=box.valid_fraction,
        )
    import cv2

    center = np.array([[[0.5 * (x1 + x2), 0.5 * (y1 + y2)]]], float)
    ray = cv2.undistortPoints(
        center, calibration.rgb.matrix(), calibration.rgb.distortion()
    ).ravel()
    position = (float(ray[0] * depth), float(ray[1] * depth), depth)
    distance = float(np.linalg.norm(position))
    quantization_step = (
        float(np.spacing(np.float32(depth)))
        if pair.depth.source.encoding == "f32_meters"
        else pair.depth.source.scale_m
    )
    quant = quantization_step / math.sqrt(12)
    random = max(box.depth_std_m, quant, calibration.noise_floor_m or 0) * distance / depth
    components = (
        calibration.translation_std_m,
        calibration.rotation_std_rad,
        calibration.intrinsics_std_px,
    )
    systematic = (
        None
        if any(v is None for v in components)
        else math.sqrt(
            components[0] ** 2
            + (components[1] * distance) ** 2
            + (components[2] * depth / min(c.fx, c.fy)) ** 2
        )
    )
    mismatch = abs(pair.delta_s) + pair.uncertainty_s
    if speed_bound_m_s is not None and (not math.isfinite(speed_bound_m_s) or speed_bound_m_s < 0):
        raise ValueError("invalid explicit motion bound")
    timing = (
        0.0
        if mismatch == 0
        else (mismatch * speed_bound_m_s if speed_bound_m_s is not None else None)
    )
    if systematic is None:
        missing.append("calibration_uncertainty_unknown")
    if timing is None:
        missing.append("timing_motion_uncertainty_unknown")
    # Publisher declaration permits offline ROI diagnostics, not safety-grade tracks.
    if calibration.qualification == "dataset_declared":
        missing.append("alignment_only_dataset_declared")
    total = (
        math.sqrt(random**2 + systematic**2 + timing**2)
        if systematic is not None and timing is not None
        else None
    )
    return Association(
        **base,
        status="estimated_offline_or_synthetic",
        reasons=tuple(missing),
        axial_m=depth,
        distance_m=distance,
        position_m=position,
        random_std_m=random,
        systematic_std_m=systematic,
        timing_std_m=timing,
        total_std_m=total,
        sample_count=len(values),
        valid_ratio=box.valid_fraction,
    )
