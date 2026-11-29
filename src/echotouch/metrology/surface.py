"""Masked surface measurements and conditional engineering error envelopes."""

import math
from dataclasses import asdict, dataclass

import numpy as np

from echotouch.metrology.profile import Profile, nonnegative
from echotouch.rgbd.calibration import Calibration
from echotouch.rgbd.contracts import DepthFrame


@dataclass(frozen=True)
class ErrorBudget:
    """Declared worst-case domain bounds, never SDs or calibrated probabilities."""

    sensor_m: float | None = None
    calibration_m: float | None = None
    alignment_m: float | None = None
    tracking_m: float | None = None
    clock_s: float | None = None
    relative_speed_m_s: float | None = None
    angular_speed_rad_s: float | None = None
    ray_angle_rad: float | None = None
    provenance: str = "unknown"

    def __post_init__(self):
        if not self.provenance or any(
            v is not None and not nonnegative(v)
            for k, v in asdict(self).items()
            if k != "provenance"
        ):
            raise ValueError("invalid engineering bound")
        if self.ray_angle_rad is not None and self.ray_angle_rad > math.pi:
            raise ValueError("invalid ray angle bound")

    def envelope(self, radius, pair_delta_s):
        values = asdict(self)
        if self.provenance == "unknown" or any(v is None for v in values.values()):
            return None
        if not nonnegative(radius) or not math.isfinite(pair_delta_s):
            raise ValueError("finite range and timing required")
        dt = abs(pair_delta_s) + self.clock_s
        angle = min(math.pi, self.ray_angle_rad + self.angular_speed_rad_s * dt)
        base = (
            self.sensor_m
            + self.calibration_m
            + self.alignment_m
            + self.tracking_m
            + self.relative_speed_m_s * dt
        )
        return base + 2 * (radius + base) * math.sin(angle / 2)


@dataclass(frozen=True)
class SurfaceResult:
    timestamp_s: float
    calibration_id: str
    profile_id: str
    origin: str
    distance_m: float | None
    axial_diagnostic_m: float | None
    radial_diagnostic_m: float | None
    representative_point_m: tuple | None
    valid_samples: int
    valid_fraction: float
    invalid_fraction: float
    mad_m: float | None
    sample_sd_m: float | None
    error_envelope_m: float | None
    reasons: tuple
    quality: str
    uncertainty_kind: str = "conditional_engineering_envelope_not_probability"
    physical_guidance: bool = False

    def hazard_payload(self):
        # Every real profile remains blocked; only explicit analytic fixtures can emit a value.
        return asdict(self)


def estimate_surface(
    frame: DepthFrame,
    support,
    calibration: Calibration | None,
    profile: Profile,
    *,
    utc,
    now_s,
    mount_id,
    mount_delta_deg,
    pair_delta_s,
    pair_status,
    motion_quality,
    budget: ErrorBudget,
    support_source_id=None,
    support_calibration_id=None,
    occluded=False,
    max_age_s=0.25,
    min_samples=16,
    min_valid_fraction=0.7,
    discontinuity_m=0.15,
):
    """Requires an object support mask in THIS depth pixel grid, not an RGB box.

    Mixed support is rejected rather than automatically choosing a foreground cluster.
    Candidate diagnostics are not permission to emit a metric hazard or motor command.
    """
    mask = np.asarray(support)
    if (
        mask.dtype != np.bool_
        or mask.shape != frame.raw.shape
        or type(min_samples) is not int
        or min_samples < 4
        or not 0 < min_valid_fraction <= 1
        or not nonnegative(max_age_s)
        or not nonnegative(discontinuity_m)
        or discontinuity_m == 0
    ):
        raise ValueError("explicit boolean depth-grid support and valid limits required")
    reasons = profile.check(
        calibration, utc=utc, mount_id=mount_id, mount_delta_deg=mount_delta_deg
    )
    if not all(math.isfinite(v) for v in (now_s, pair_delta_s)):
        raise ValueError("finite host timing required")
    if not 0 <= now_s - frame.host_s <= max_age_s:
        reasons.append("depth_stale_or_clock_discontinuity")
    if pair_status != "synced" or abs(pair_delta_s) > profile.pairing_tolerance_s:
        reasons.append("pair_unavailable_or_outside_tolerance")
    if motion_quality not in ("stationary_measured", "bounded_measured"):
        reasons.append("motion_quality_unknown")
    if occluded:
        reasons.append("occlusion_requires_new_support")
    c = frame.source
    if support_source_id != c.source_id or support_calibration_id != frame.calibration_ref:
        reasons.append("support_not_bound_to_depth_grid")
    if (
        c.origin.value != profile.origin
        or c.source_id != profile.depth.source_id
        or tuple(profile.depth.resolution or ()) != (c.width, c.height)
        or frame.calibration_ref != (calibration.calibration_id if calibration else None)
        or c.encoding.value != profile.depth.pixel_format
        or profile.depth.mode is None
        or c.scale_m != profile.depth_scale_m
        or tuple(frame.invalid_values) != tuple(profile.invalid_values)
    ):
        reasons.append("frame_profile_identity_mode_units_or_sentinels_changed")
    # Erode one pixel on all sides to remove mask-boundary registration contamination.
    inner = np.zeros_like(mask)
    inner[1:-1, 1:-1] = (
        mask[1:-1, 1:-1] & mask[:-2, 1:-1] & mask[2:, 1:-1] & mask[1:-1, :-2] & mask[1:-1, 2:]
    )
    lo, hi = profile.valid_range_m or (0.1, 10.0)
    z = frame.meters(lo, hi)
    valid = inner & np.isfinite(z)
    count, area = int(valid.sum()), int(inner.sum())
    fraction = count / area if area else 0.0
    if count < min_samples or fraction < min_valid_fraction:
        reasons.append("insufficient_valid_surface_support")
    axial = radial = point = mad = sd = envelope = None
    if (
        count
        and calibration is not None
        and (c.width, c.height) == (calibration.depth.camera.width, calibration.depth.camera.height)
    ):
        values = z[valid]
        axial = float(np.median(values))
        mad = float(np.median(abs(values - axial)))
        sd = float(np.std(values, ddof=1)) if count > 1 else None
        # Check full support BEFORE trimming: a second surface must not disappear as an outlier.
        mixed = float(np.ptp(values)) > max(discontinuity_m, 0.1 * axial)
        edge = False
        for axis in (0, 1):
            left = [slice(None), slice(None)]
            right = left.copy()
            left[axis], right[axis] = slice(None, -1), slice(1, None)
            left_index, right_index = tuple(left), tuple(right)
            adjacent = valid[left_index] & valid[right_index]
            if np.any(adjacent & (np.abs(z[left_index] - z[right_index]) > discontinuity_m)):
                edge = True
        if mixed or edge:
            reasons.append("mixed_surface_or_depth_discontinuity")
        # Residual outliers only within a support already screened for discontinuities.
        keep = abs(values - axial) <= max(0.01, 3 * mad)
        if int(keep.sum()) < min_samples:
            reasons.append("insufficient_robust_inliers")
        yy, xx = np.nonzero(valid)
        import cv2

        rays = cv2.undistortPoints(
            np.column_stack((xx, yy)).astype(float).reshape(-1, 1, 2),
            calibration.depth.matrix(),
            calibration.depth.distortion(),
        ).reshape(-1, 2)
        points = np.column_stack((rays, np.ones(count))) * values[:, None]
        radii = np.linalg.norm(points, axis=1)
        if keep.any():
            radial = float(np.median(radii[keep]))
            # Select an actual observed point closest to median range, not fictitious box centre.
            indices = np.flatnonzero(keep)
            representative = indices[np.argmin(abs(radii[keep] - radial))]
            point = tuple(float(v) for v in points[representative])
            envelope = budget.envelope(float(radii.max()), pair_delta_s)
    if envelope is None:
        reasons.append("required_error_bound_unknown")
    reasons = tuple(dict.fromkeys(reasons))
    return SurfaceResult(
        frame.host_s,
        calibration.calibration_id if calibration else "unavailable",
        profile.profile_id,
        profile.origin,
        radial if not reasons else None,
        axial,
        radial,
        point,
        count,
        fraction,
        1 - fraction,
        mad,
        sd,
        envelope,
        reasons,
        "analytic_only" if not reasons else "unavailable",
    )


class SurfaceEngine:
    """Stateful boundary: changed source/mount/clock requires an explicit reset."""

    def __init__(self):
        from echotouch.rgbd.contracts import Validator

        self.validator = Validator()
        self.latched = ()

    def reset(self):
        self.validator.reset()
        self.latched = ()

    def unavailable(self, timestamp_s, profile, reason):
        if not math.isfinite(timestamp_s) or not reason:
            raise ValueError("failure requires time and reason")
        self.latched = tuple(dict.fromkeys((*self.latched, reason)))
        return SurfaceResult(
            timestamp_s,
            "unavailable",
            profile.profile_id,
            profile.origin,
            None,
            None,
            None,
            None,
            0,
            0.0,
            1.0,
            None,
            None,
            None,
            self.latched,
            "unavailable",
        )

    def measure(self, frame, support, calibration, profile, **kwargs):
        from dataclasses import replace

        validation = self.validator.validate(frame, kwargs["now_s"])
        result = estimate_surface(frame, support, calibration, profile, **kwargs)
        faults = (
            "source_or_format_changed",
            "host_time_disorder",
            "sensor_time_disorder",
            "mount_unverified_or_shifted",
            "geometry_missing_or_changed",
            "profile_expired",
        )
        self.latched = tuple(
            dict.fromkeys(
                (*self.latched, *(r for r in (*validation.reasons, *result.reasons) if r in faults))
            )
        )
        reasons = tuple(dict.fromkeys((*result.reasons, *validation.reasons, *self.latched)))
        return replace(
            result,
            distance_m=None if reasons else result.distance_m,
            reasons=reasons,
            quality="unavailable" if reasons else result.quality,
        )
