"""Versioned calibration candidates and offline qualifications, not a hardware certificate."""

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

import numpy as np

from echotouch.rgbd.contracts import Origin
from echotouch.runtime.config import read_json
from echotouch.vision.contracts import CameraModel


@dataclass(frozen=True)
class Intrinsics:
    camera: CameraModel
    distortion_model: str = "none"
    coefficients: tuple[float, ...] = ()

    def __post_init__(self):
        if (
            self.distortion_model not in ("none", "brown_conrady")
            or len(self.coefficients) != (0 if self.distortion_model == "none" else 5)
            or not all(map(math.isfinite, self.coefficients))
        ):
            raise ValueError("unsupported lens distortion")

    def matrix(self):
        c = self.camera
        return np.array([[c.fx, 0, c.cx], [0, c.fy, c.cy], [0, 0, 1]], float)

    def distortion(self):
        return np.array(self.coefficients or (0, 0, 0, 0, 0), float)


@dataclass(frozen=True)
class MountState:
    mount_id: str | None = None
    motion: str = "unknown"
    rotation_delta_deg: float | None = None
    fiducial_residual_px: float | None = None

    def __post_init__(self):
        if self.motion not in ("unknown", "moving", "stationary_verified"):
            raise ValueError("invalid motion evidence")
        for v in (self.rotation_delta_deg, self.fiducial_residual_px):
            if v is not None and (not math.isfinite(v) or v < 0):
                raise ValueError("invalid mount evidence")


@dataclass(frozen=True)
class Calibration:
    calibration_id: str
    revision: str
    origin: Origin
    rgb_source: str
    depth_source: str
    rgb: Intrinsics
    depth: Intrinsics
    rotation: tuple
    translation_m: tuple
    alignment: str
    provenance: str
    depth_scale_m: float
    translation_std_m: float | None = None
    rotation_std_rad: float | None = None
    intrinsics_std_px: float | None = None
    noise_floor_m: float | None = None
    mount_id: str | None = None
    requires_mount_stability: bool = False
    maximum_mount_delta_deg: float = 2.0
    maximum_fiducial_residual_px: float = 2.0
    valid_from_utc: str = "2020-01-01T00:00:00+00:00"
    valid_until_utc: str = "2030-01-01T00:00:00+00:00"
    qualification: str = "candidate"
    schema: int = 1
    convention: str = "x_right_y_down_z_forward_axial"

    def __post_init__(self):
        r, t = np.asarray(self.rotation, float), np.asarray(self.translation_m, float)
        if (
            type(self.schema) is not int
            or self.schema != 1
            or not self.calibration_id
            or not self.revision
            or not isinstance(self.origin, Origin)
            or not self.provenance
            or not self.rgb_source
            or not self.depth_source
            or self.convention != "x_right_y_down_z_forward_axial"
            or self.alignment not in ("registered", "extrinsic")
            or self.qualification not in ("candidate", "synthetic_fixture", "dataset_declared")
            or r.shape != (3, 3)
            or t.shape != (3,)
            or not np.isfinite(r).all()
            or not np.isfinite(t).all()
            or not np.allclose(r.T @ r, np.eye(3), atol=1e-6)
            or not np.isclose(np.linalg.det(r), 1, atol=1e-6)
            or not 0 < self.depth_scale_m <= 1
            or type(self.requires_mount_stability) is not bool
            or not all(
                math.isfinite(v) and v > 0
                for v in (self.maximum_mount_delta_deg, self.maximum_fiducial_residual_px)
            )
        ):
            raise ValueError("invalid calibration candidate")
        for value in (
            self.translation_std_m,
            self.rotation_std_rad,
            self.intrinsics_std_px,
            self.noise_floor_m,
        ):
            if value is not None and (not math.isfinite(value) or value < 0):
                raise ValueError("invalid calibration uncertainty")
        if (
            self.rgb.camera.calibration_id != self.calibration_id
            or self.depth.camera.calibration_id != self.calibration_id
        ):
            raise ValueError("intrinsics calibration ID mismatch")
        start, end = (
            datetime.fromisoformat(self.valid_from_utc),
            datetime.fromisoformat(self.valid_until_utc),
        )
        if start.tzinfo is None or end.tzinfo is None or start >= end:
            raise ValueError("invalid dated validity domain")
        if self.alignment == "registered" and (
            asdict(self.rgb) != asdict(self.depth)
            or not np.allclose(r, np.eye(3))
            or not np.allclose(t, 0)
        ):
            raise ValueError("registered mode requires identical output-camera geometry")
        if self.qualification == "synthetic_fixture" and self.origin != Origin.SYNTHETIC:
            raise ValueError("synthetic calibration cannot qualify real data")
        if self.qualification == "dataset_declared" and self.origin != Origin.RECORDED:
            raise ValueError("dataset calibration must remain recorded")

    @classmethod
    def load(cls, path):
        d = read_json(path)
        d["origin"] = Origin(d["origin"])
        for k in ("rgb", "depth"):
            p = d[k]
            p["camera"] = CameraModel(**p["camera"])
            p["coefficients"] = tuple(p.get("coefficients", ()))
            d[k] = Intrinsics(**p)
        d["rotation"] = tuple(tuple(x) for x in d["rotation"])
        d["translation_m"] = tuple(d["translation_m"])
        return cls(**d)

    def digest(self):
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()

    def save(self, path):
        with Path(path).open("x") as stream:
            json.dump(asdict(self), stream, indent=2)

    def check(self, pair, mount, utc):
        reasons = []
        r, d = pair.rgb, pair.depth
        c = d.source
        if self.origin != r.origin or self.origin != c.origin:
            reasons.append("calibration_origin_mismatch")
        if self.origin == Origin.LIVE:
            reasons.append("live_hardware_not_verified")
        if self.qualification == "candidate":
            reasons.append("calibration_not_qualified")
        if self.rgb_source != r.source_id or self.depth_source != c.source_id:
            reasons.append("calibration_device_mismatch")
        if self.calibration_id != r.calibration_ref or self.calibration_id != d.calibration_ref:
            reasons.append("calibration_reference_mismatch")
        if r.sample.image.shape[:2] != (self.rgb.camera.height, self.rgb.camera.width) or (
            c.height,
            c.width,
        ) != (self.depth.camera.height, self.depth.camera.width):
            reasons.append("calibration_resolution_mismatch")
        if c.scale_m != self.depth_scale_m:
            reasons.append("depth_scale_changed")
        if utc.tzinfo is None or not datetime.fromisoformat(
            self.valid_from_utc
        ) <= utc <= datetime.fromisoformat(self.valid_until_utc):
            reasons.append("calibration_outside_validity_dates")
        if self.mount_id is not None and mount.mount_id != self.mount_id:
            reasons.append("mount_changed_or_unknown")
        if self.requires_mount_stability and (
            mount.rotation_delta_deg is None
            or mount.rotation_delta_deg > self.maximum_mount_delta_deg
        ):
            reasons.append("mount_orientation_unqualified")
        if (
            mount.fiducial_residual_px is not None
            and mount.fiducial_residual_px > self.maximum_fiducial_residual_px
        ):
            reasons.append("alignment_drift")
        return tuple(reasons)


@dataclass(frozen=True)
class CalibrationThresholds:
    schema: int = 1
    minimum_views: int = 10
    maximum_rms_px: float = 0.5
    maximum_view_rms_px: float = 1.0
    minimum_distance_samples: int = 6
    minimum_distinct_distances: int = 3
    maximum_abs_error_m: float = 0.05
    maximum_relative_error: float = 0.03
    maximum_repeatability_std_m: float = 0.02
    maximum_alignment_rms_px: float = 0.75

    def __post_init__(self):
        if (
            self.schema != 1
            or any(
                type(v) is not int or v < 3
                for v in (
                    self.minimum_views,
                    self.minimum_distance_samples,
                    self.minimum_distinct_distances,
                )
            )
            or any(
                not math.isfinite(v) or v <= 0
                for v in (
                    self.maximum_rms_px,
                    self.maximum_view_rms_px,
                    self.maximum_abs_error_m,
                    self.maximum_relative_error,
                    self.maximum_repeatability_std_m,
                    self.maximum_alignment_rms_px,
                )
            )
        ):
            raise ValueError("invalid calibration thresholds")


def known_distance_report(
    measurements, reference_m, *, reference_kind, provenance, thresholds=None
):
    thresholds = thresholds or CalibrationThresholds()
    a, b = np.asarray(measurements, float), np.asarray(reference_m, float)
    if (
        reference_kind not in ("independent_physical_fixture", "analytic_synthetic_fixture")
        or not provenance
    ):
        raise ValueError("independent reference provenance required; predictions are not labels")
    if (
        a.ndim != 1
        or a.shape != b.shape
        or not len(a)
        or not np.isfinite(a).all()
        or not np.isfinite(b).all()
        or np.any(b <= 0)
    ):
        raise ValueError("invalid range observations")
    errors = a - b
    repeat = max(
        float(np.std(a[b == v], ddof=1)) if sum(b == v) > 1 else math.inf for v in np.unique(b)
    )
    passed = (
        len(a) >= thresholds.minimum_distance_samples
        and len(np.unique(b)) >= thresholds.minimum_distinct_distances
        and np.max(np.abs(errors)) <= thresholds.maximum_abs_error_m
        and np.max(np.abs(errors) / b) <= thresholds.maximum_relative_error
        and repeat <= thresholds.maximum_repeatability_std_m
    )
    return {
        "schema": 1,
        "reference_kind": reference_kind,
        "provenance": provenance,
        "samples": len(a),
        "bias_m": float(errors.mean()),
        "rmse_m": float(np.sqrt(np.mean(errors**2))),
        "maximum_abs_error_m": float(np.max(np.abs(errors))),
        "maximum_repeatability_std_m": repeat if math.isfinite(repeat) else None,
        "candidate_pass": bool(passed),
        "thresholds": asdict(thresholds),
        "hardware_verified": False,
    }


def checkerboard_candidate(
    object_points, image_points, size, *, origin, provenance, thresholds=None
):
    """Fit candidate intrinsics from known board coordinates; not qualification."""
    import cv2

    thresholds = thresholds or CalibrationThresholds()
    if (
        len(object_points) != len(image_points)
        or len(object_points) < thresholds.minimum_views
        or not provenance
    ):
        raise ValueError("insufficient calibration views/provenance")
    obj = [np.asarray(p, np.float32) for p in object_points]
    img = [np.asarray(p, np.float32).reshape(-1, 1, 2) for p in image_points]
    if any(len(p) < 6 or p.shape[1:] != (3,) or not np.isfinite(p).all() for p in obj) or any(
        len(a) != len(b) or not np.isfinite(b).all() for a, b in zip(obj, img, strict=True)
    ):
        raise ValueError("invalid calibration correspondences")
    rms, k, dist, rvec, tvec = cv2.calibrateCamera(obj, img, tuple(size), None, None)
    residual = []
    for a, b, r, t in zip(obj, img, rvec, tvec, strict=True):
        projected, _ = cv2.projectPoints(a, r, t, k, dist)
        residual.append(float(np.sqrt(np.mean(np.sum((projected - b) ** 2, axis=2)))))
    return {
        "schema": 1,
        "origin": Origin(origin),
        "provenance": provenance,
        "camera_matrix": k.tolist(),
        "distortion": dist.ravel().tolist(),
        "rms_px": float(rms),
        "view_rms_px": residual,
        "candidate_pass": bool(
            math.isfinite(rms)
            and rms <= thresholds.maximum_rms_px
            and max(residual) <= thresholds.maximum_view_rms_px
        ),
        "hardware_verified": False,
        "thresholds": asdict(thresholds),
    }


def align_depth(pair, calibration):
    """Unproject with depth distortion; transform; project with RGB distortion/z-buffer."""
    import cv2

    c = calibration
    z = pair.depth.meters()
    h, w = c.rgb.camera.height, c.rgb.camera.width
    if c.alignment == "registered":
        return z.copy()
    v, u = np.indices(z.shape)
    valid = np.isfinite(z)
    uv = np.column_stack([u[valid], v[valid]]).astype(float)
    if not len(uv):
        return np.full((h, w), np.nan, np.float32)
    xy = cv2.undistortPoints(uv.reshape(-1, 1, 2), c.depth.matrix(), c.depth.distortion()).reshape(
        -1, 2
    )
    xyz = np.column_stack([xy * z[valid, None], z[valid]])
    points = xyz @ np.asarray(c.rotation).T + np.asarray(c.translation_m)
    points = points[points[:, 2] > 0]
    out = np.full(h * w, np.inf, np.float32)
    if len(points):
        pixels, _ = cv2.projectPoints(
            points, np.zeros(3), np.zeros(3), c.rgb.matrix(), c.rgb.distortion()
        )
        pixels = np.rint(pixels.reshape(-1, 2)).astype(int)
        x, y = pixels.T
        good = (x >= 0) & (x < w) & (y >= 0) & (y < h)
        np.minimum.at(out, y[good] * w + x[good], points[good, 2])
    out = out.reshape(h, w)
    out[~np.isfinite(out)] = np.nan
    return out


def checkerboard_corners(image, columns, rows, square_m):
    """RGB or depth-imager INTENSITY image; never a colorized depth-map calibration."""
    import cv2

    a = np.asarray(image)
    if (
        a.dtype != np.uint8
        or a.ndim not in (2, 3)
        or not 3 <= columns <= 30
        or not 3 <= rows <= 30
        or not math.isfinite(square_m)
        or not 0 < square_m < 1
    ):
        raise ValueError("invalid checkerboard image/geometry")
    if a.ndim == 3:
        if a.shape[2] != 3:
            raise ValueError("RGB image required")
        a = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    found, corners = cv2.findChessboardCorners(a, (columns, rows))
    if not found:
        return None
    refined = cv2.cornerSubPix(
        a,
        corners,
        (5, 5),
        (-1, -1),
        (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_MAX_ITER, 40, 0.001),
    )
    objects = np.zeros((rows * columns, 3), np.float32)
    objects[:, :2] = np.mgrid[0:columns, 0:rows].T.reshape(-1, 2) * square_m
    return objects, refined.reshape(-1, 2)


def stereo_candidate(
    object_points,
    depth_points,
    rgb_points,
    depth_intrinsics,
    rgb_intrinsics,
    *,
    origin,
    provenance,
    timing_evidence,
    thresholds=None,
):
    """Matched board views with fixed intrinsics: depth-imager -> RGB R,t (meters)."""
    import cv2

    limits = thresholds or CalibrationThresholds()
    if (
        not provenance
        or not timing_evidence
        or len(object_points) < limits.minimum_views
        or len(depth_points) != len(object_points)
        or len(rgb_points) != len(object_points)
    ):
        raise ValueError("matched timed stereo calibration views required")
    obj = [np.asarray(p, np.float32).reshape(-1, 3) for p in object_points]
    dep = [np.asarray(p, np.float32).reshape(-1, 1, 2) for p in depth_points]
    rgb = [np.asarray(p, np.float32).reshape(-1, 1, 2) for p in rgb_points]
    if any(
        len(a) < 6
        or len(a) != len(b)
        or len(a) != len(c)
        or not all(np.isfinite(x).all() for x in (a, b, c))
        for a, b, c in zip(obj, dep, rgb, strict=True)
    ):
        raise ValueError("invalid stereo correspondences")
    dc = depth_intrinsics.camera
    rms, _, _, _, _, r, t, _, _ = cv2.stereoCalibrate(
        obj,
        dep,
        rgb,
        depth_intrinsics.matrix(),
        depth_intrinsics.distortion(),
        rgb_intrinsics.matrix(),
        rgb_intrinsics.distortion(),
        (dc.width, dc.height),
        flags=cv2.CALIB_FIX_INTRINSIC,
    )
    return {
        "schema": 1,
        "origin": Origin(origin),
        "provenance": provenance,
        "timing_evidence": timing_evidence,
        "coordinate_transform": "depth_to_rgb",
        "rotation": r.tolist(),
        "translation_m": t.ravel().tolist(),
        "fit_rms_px": float(rms),
        "candidate_pass": bool(math.isfinite(rms) and rms <= limits.maximum_alignment_rms_px),
        "thresholds": asdict(limits),
        "hardware_verified": False,
        "held_out_validation_required": True,
    }


def alignment_report(expected_uv, projected_uv, *, split, provenance, thresholds=None):
    """Held-out independently identified correspondences, not training-fit residuals."""
    limits = thresholds or CalibrationThresholds()
    a, b = np.asarray(expected_uv, float), np.asarray(projected_uv, float)
    if (
        split != "held_out"
        or not provenance
        or a.ndim != 2
        or a.shape[1:] != (2,)
        or a.shape != b.shape
        or len(a) < 6
        or not np.isfinite(a).all()
        or not np.isfinite(b).all()
    ):
        raise ValueError("held-out finite correspondences with provenance required")
    rms = float(np.sqrt(np.mean(np.sum((a - b) ** 2, axis=1))))
    return {
        "schema": 1,
        "split": split,
        "provenance": provenance,
        "samples": len(a),
        "rms_px": rms,
        "candidate_pass": rms <= limits.maximum_alignment_rms_px,
        "thresholds": asdict(limits),
        "hardware_verified": False,
    }
