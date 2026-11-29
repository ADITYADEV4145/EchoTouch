"""Traceable, versioned measurement domains; absent geometry stays absent."""

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from datetime import datetime

import numpy as np

from echotouch.jsonio import read_json
from echotouch.rgbd.calibration import Calibration


def nonnegative(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


@dataclass(frozen=True)
class Transform:
    """p_to = R @ p_from + t, metres, right-handed named frames."""

    from_frame: str
    to_frame: str
    rotation: tuple
    translation_m: tuple

    def __post_init__(self):
        r, t = np.asarray(self.rotation, float), np.asarray(self.translation_m, float)
        if (
            not self.from_frame
            or not self.to_frame
            or r.shape != (3, 3)
            or t.shape != (3,)
            or not np.isfinite(r).all()
            or not np.isfinite(t).all()
            or not np.allclose(r.T @ r, np.eye(3), atol=1e-8)
            or not np.isclose(np.linalg.det(r), 1, atol=1e-8)
        ):
            raise ValueError("invalid named rigid transform")
        object.__setattr__(self, "rotation", tuple(map(tuple, r)))
        object.__setattr__(self, "translation_m", tuple(t))

    def apply(self, points):
        p = np.asarray(points, float)
        if p.ndim != 2 or p.shape[1] != 3 or not np.isfinite(p).all():
            raise ValueError("finite Nx3 points required")
        return p @ np.asarray(self.rotation).T + self.translation_m

    def inverse(self):
        r = np.asarray(self.rotation).T
        return Transform(
            self.to_frame,
            self.from_frame,
            tuple(map(tuple, r)),
            tuple(-r @ np.asarray(self.translation_m)),
        )


def fit_fixture(camera_points, cane_points, *, reference, split):
    """Rigid least squares with independently surveyed corresponding fixture points."""
    a, b = np.asarray(camera_points, float), np.asarray(cane_points, float)
    if (
        a.shape != b.shape
        or a.ndim != 2
        or a.shape[1] != 3
        or len(a) < 4
        or len(a) > 10000
        or not np.isfinite(a).all()
        or not np.isfinite(b).all()
        or np.linalg.matrix_rank(a - a.mean(0)) < 2
        or np.linalg.matrix_rank(b - b.mean(0)) < 2
        or not reference
        or split != "fit"
    ):
        raise ValueError("noncollinear independent fixture fit required")
    u, _, vt = np.linalg.svd((a - a.mean(0)).T @ (b - b.mean(0)))
    r = vt.T @ np.diag([1, 1, np.linalg.det(vt.T @ u.T)]) @ u.T
    t = b.mean(0) - r @ a.mean(0)
    transform = Transform("camera_optical", "cane_fixture", tuple(map(tuple, r)), tuple(t))
    residual = np.linalg.norm(transform.apply(a) - b, axis=1)
    return {
        "transform": asdict(transform),
        "fit_rms_m": float(np.sqrt(np.mean(residual**2))),
        "fit_max_m": float(residual.max()),
        "reference": reference,
        "held_out_error_m": None,
        "hardware_qualified": False,
    }


@dataclass(frozen=True)
class Sensor:
    source_id: str
    vid: str
    pid: str
    serial: str | None
    firmware: str | None
    mode: str | None
    resolution: tuple | None
    pixel_format: str | None
    identity_evidence: str

    def __post_init__(self):
        if (
            not self.source_id
            or not self.identity_evidence
            or any(
                len(x) != 4 or any(c not in "0123456789abcdef" for c in x)
                for x in (self.vid, self.pid)
            )
            or (
                self.resolution is not None
                and (
                    len(self.resolution) != 2
                    or any(type(x) is not int or not 1 <= x <= 4096 for x in self.resolution)
                    or math.prod(self.resolution) > 4194304
                )
            )
        ):
            raise ValueError("invalid sensor identity or resolution")
        if self.resolution is not None:
            object.__setattr__(self, "resolution", tuple(self.resolution))


@dataclass(frozen=True)
class Profile:
    profile_id: str
    revision: str
    origin: str
    rgb: Sensor
    depth: Sensor
    geometry_sha256: str | None
    evidence_sha256: tuple
    valid_from_utc: str
    valid_until_utc: str
    depth_scale_m: float | None
    valid_range_m: tuple | None
    invalid_values: tuple
    quality_characteristics: str
    rgb_reprojection_px: float | None
    depth_reprojection_px: float | None
    alignment_error_px: float | None
    mount_id: str | None
    camera_to_cane: Transform | None
    mount_domain: str
    max_mount_delta_deg: float
    host_timestamp_semantics: str
    sensor_timestamp_semantics: str
    clock_offset_s: float | None
    clock_error_bound_s: float | None
    pairing_tolerance_s: float
    schema: int = 1

    def __post_init__(self):
        object.__setattr__(self, "evidence_sha256", tuple(self.evidence_sha256))
        object.__setattr__(self, "invalid_values", tuple(self.invalid_values))
        if self.valid_range_m is not None:
            object.__setattr__(self, "valid_range_m", tuple(self.valid_range_m))
        start, end = (
            datetime.fromisoformat(self.valid_from_utc),
            datetime.fromisoformat(self.valid_until_utc),
        )
        hashes = self.evidence_sha256 + (
            () if self.geometry_sha256 is None else (self.geometry_sha256,)
        )
        if (
            type(self.schema) is not int
            or self.schema != 1
            or not self.profile_id
            or not self.revision
            or self.origin not in ("live", "recorded", "synthetic")
            or not isinstance(self.rgb, Sensor)
            or not isinstance(self.depth, Sensor)
            or not hashes
            or any(len(h) != 64 or any(c not in "0123456789abcdef" for c in h) for h in hashes)
            or start.tzinfo is None
            or end.tzinfo is None
            or start >= end
            or not self.mount_domain
            or not self.quality_characteristics
            or not self.host_timestamp_semantics
            or not self.sensor_timestamp_semantics
            or not nonnegative(self.max_mount_delta_deg)
            or self.max_mount_delta_deg > 180
            or not nonnegative(self.pairing_tolerance_s)
            or self.pairing_tolerance_s > 0.1
            or any(not nonnegative(x) for x in self.invalid_values)
        ):
            raise ValueError("invalid metrology profile/domain/provenance")
        for v in (
            self.depth_scale_m,
            self.rgb_reprojection_px,
            self.depth_reprojection_px,
            self.alignment_error_px,
            self.clock_error_bound_s,
        ):
            if v is not None and not nonnegative(v):
                raise ValueError("invalid measurement characteristic")
        if self.depth_scale_m is not None and not 0 < self.depth_scale_m <= 1:
            raise ValueError("invalid depth scale")
        if self.clock_offset_s is not None and not math.isfinite(self.clock_offset_s):
            raise ValueError("invalid clock offset")
        if self.valid_range_m is not None and (
            len(self.valid_range_m) != 2
            or not all(nonnegative(x) for x in self.valid_range_m)
            or not 0 < self.valid_range_m[0] < self.valid_range_m[1]
        ):
            raise ValueError("invalid range")
        if self.camera_to_cane is not None and (
            not self.mount_id
            or self.camera_to_cane.from_frame != "camera_optical"
            or self.camera_to_cane.to_frame != "cane_fixture"
        ):
            raise ValueError("explicit camera-to-cane fixture convention required")

    @classmethod
    def load(cls, path):
        d = read_json(path)
        for name in ("rgb", "depth"):
            d[name] = Sensor(**d[name])
        if d["camera_to_cane"] is not None:
            d["camera_to_cane"] = Transform(**d["camera_to_cane"])
        d["evidence_sha256"] = tuple(d["evidence_sha256"])
        d["invalid_values"] = tuple(d["invalid_values"])
        return cls(**d)

    def check(
        self, calibration: Calibration | None, *, utc, mount_id, mount_delta_deg, require_cane=True
    ):
        reasons = []
        if self.origin != "synthetic":
            reasons.append("physical_metrology_not_qualified")
        if calibration is None or self.geometry_sha256 != calibration.digest():
            reasons.append("geometry_missing_or_changed")
        elif (
            calibration.origin.value != self.origin
            or calibration.rgb_source != self.rgb.source_id
            or calibration.depth_source != self.depth.source_id
            or tuple(self.rgb.resolution or ())
            != (calibration.rgb.camera.width, calibration.rgb.camera.height)
            or tuple(self.depth.resolution or ())
            != (calibration.depth.camera.width, calibration.depth.camera.height)
            or self.depth_scale_m != calibration.depth_scale_m
            or (self.origin == "synthetic" and calibration.qualification != "synthetic_fixture")
        ):
            reasons.append("geometry_identity_mode_or_scale_mismatch")
        if utc.tzinfo is None or not datetime.fromisoformat(
            self.valid_from_utc
        ) <= utc <= datetime.fromisoformat(self.valid_until_utc):
            reasons.append("profile_expired")
        if self.clock_offset_s is None or self.clock_error_bound_s is None:
            reasons.append("timing_characterization_unknown")
        if not self.valid_range_m or not self.invalid_values:
            reasons.append("depth_domain_unknown")
        if require_cane and self.camera_to_cane is None:
            reasons.append("cane_transform_missing")
        if (
            not self.mount_id
            or mount_id != self.mount_id
            or mount_delta_deg is None
            or not nonnegative(mount_delta_deg)
            or mount_delta_deg > self.max_mount_delta_deg
        ):
            reasons.append("mount_unverified_or_shifted")
        return reasons


def validate_bundle(profile, calibration=None, evidence_paths=()):
    """Resolve a profile's content-addressed companions without trusting JSON assertions."""
    from pathlib import Path

    def sha(path):
        with Path(path).open("rb") as stream:
            return hashlib.file_digest(stream, "sha256").hexdigest()

    reasons = []
    if sorted(sha(path) for path in evidence_paths) != sorted(profile.evidence_sha256):
        reasons.append("evidence_files_missing_or_changed")
    if calibration is None or calibration.digest() != profile.geometry_sha256:
        reasons.append("geometry_missing_or_changed")
    rgb_to_depth = None
    if calibration is not None:
        rgb_to_depth = asdict(
            Transform(
                "depth_optical", "rgb_optical", calibration.rotation, calibration.translation_m
            ).inverse()
        )
    return {
        "schema": 1,
        "profile": asdict(profile),
        "geometry": asdict(calibration) if calibration else None,
        "rgb_to_depth": rgb_to_depth,
        "companion_reasons": reasons,
        "hardware_qualified": False,
        "physical_guidance": False,
    }
