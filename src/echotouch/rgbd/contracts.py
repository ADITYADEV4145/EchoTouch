"""Depth format/units are part of the frame, never inferred from appearance."""

import math
from dataclasses import dataclass
from enum import StrEnum

import numpy as np


class Origin(StrEnum):
    LIVE = "live"
    RECORDED = "recorded"
    SYNTHETIC = "synthetic"


class Encoding(StrEnum):
    MM = "u16_le_mm"
    UM100 = "u16_le_100um"
    DOCUMENTED = "u16_le_documented"
    METERS = "f32_meters"


@dataclass(frozen=True)
class Capabilities:
    source_id: str
    origin: Origin
    width: int
    height: int
    encoding: Encoding
    scale_m: float
    unit_reference: str
    sensor_clock: str | None
    calibration_ref: str | None
    confidence_available: bool = False
    live_depth_verified: bool = False
    schema: int = 1

    def __post_init__(self):
        if (
            self.schema != 1
            or not self.source_id
            or not isinstance(self.origin, Origin)
            or not isinstance(self.encoding, Encoding)
            or not self.unit_reference
            or any(type(x) is not int or not 1 <= x <= 4096 for x in (self.width, self.height))
            or self.width * self.height > 4194304
            or type(self.scale_m) not in (int, float)
            or not math.isfinite(self.scale_m)
            or not 0 < self.scale_m <= 1
            or type(self.confidence_available) is not bool
            or self.live_depth_verified is not False
        ):
            raise ValueError("invalid/unqualified depth capabilities")
        expected = {Encoding.MM: 0.001, Encoding.UM100: 0.0001, Encoding.METERS: 1.0}.get(
            self.encoding
        )
        if expected is not None and self.scale_m != expected:
            raise ValueError("encoding/scale mismatch")


def check_allocation(a, stride):
    if (
        a.strides != (stride, a.dtype.itemsize)
        or stride < a.shape[1] * a.dtype.itemsize
        or stride % a.dtype.itemsize
    ):
        raise ValueError("depth stride mismatch")
    owner = a
    while isinstance(owner.base, np.ndarray):
        owner = owner.base
    if not (owner.flags.c_contiguous or owner.flags.f_contiguous):
        raise ValueError("unbounded base allocation")
    if owner.base is not None and not isinstance(owner.base, (bytes, bytearray, memoryview)):
        raise ValueError("unsupported external/unsafe array allocation")
    offset = a.ctypes.data - owner.ctypes.data
    span = (a.shape[0] - 1) * stride + a.shape[1] * a.dtype.itemsize
    if offset < 0 or offset + span > owner.nbytes:
        raise ValueError("depth view exceeds owned buffer")


@dataclass(frozen=True)
class DepthFrame:
    frame_id: str
    source: Capabilities
    epoch: int
    raw: np.ndarray
    stride_bytes: int
    host_s: float
    sensor_s: float | None
    invalid_values: tuple[float, ...]
    calibration_ref: str | None = None
    validity: np.ndarray | None = None
    status: str = "captured"
    errors: tuple[str, ...] = ()
    schema: int = 1

    def __post_init__(self):
        c = self.source
        a = self.raw
        if (
            type(self.schema) is not int
            or self.schema != 1
            or not self.frame_id
            or type(self.epoch) is not int
            or self.epoch < 0
            or self.status != "captured"
            or not math.isfinite(self.host_s)
            or self.host_s < 0
            or (
                self.sensor_s is not None
                and (not math.isfinite(self.sensor_s) or self.sensor_s < 0 or not c.sensor_clock)
            )
            or not isinstance(a, np.ndarray)
            or a.shape != (c.height, c.width)
            or type(self.stride_bytes) is not int
        ):
            raise ValueError("invalid depth frame metadata")
        dtype = np.dtype("<f4") if c.encoding == Encoding.METERS else np.dtype("<u2")
        if a.dtype != dtype:
            raise ValueError("depth dtype/encoding mismatch")
        if any(not math.isfinite(v) for v in self.invalid_values):
            raise ValueError("invalid sentinel declaration")
        check_allocation(a, self.stride_bytes)
        # Preserve declared padding in an owned immutable copy, not a dangling SDK view.
        backing = np.zeros((c.height, self.stride_bytes // a.dtype.itemsize), dtype=a.dtype)
        backing[:, : c.width] = a
        backing.setflags(write=False)
        object.__setattr__(self, "raw", backing[:, : c.width])
        if self.validity is not None:
            v = np.asarray(self.validity)
            if v.shape != a.shape or not (
                v.dtype == np.bool_ or np.issubdtype(v.dtype, np.floating)
            ):
                raise ValueError("invalid validity mask")
            check_allocation(v, v.strides[0])
            if not np.isfinite(v).all() or np.any((v < 0) | (v > 1)):
                raise ValueError("mask outside0..1")
            v = v.copy()
            v.setflags(write=False)
            object.__setattr__(self, "validity", v)
        if self.calibration_ref != c.calibration_ref:
            raise ValueError("frame/source calibration mismatch")

    @property
    def timestamp(self):
        return self.sensor_s if self.sensor_s is not None else self.host_s

    def meters(self, minimum=0.1, maximum=10.0, minimum_quality=0.5):
        if (
            not all(map(math.isfinite, (minimum, maximum, minimum_quality)))
            or not 0 < minimum < maximum
            or not 0 <= minimum_quality <= 1
        ):
            raise ValueError("invalid software range limits")
        result = self.raw.astype(np.float32) * self.source.scale_m
        valid = np.isfinite(result) & (result >= minimum) & (result <= maximum)
        for sentinel in self.invalid_values:
            valid &= self.raw != sentinel
        if self.validity is not None:
            valid &= self.validity >= minimum_quality
        result[~valid] = np.nan
        return result


@dataclass(frozen=True)
class Validation:
    usable: bool
    reasons: tuple[str, ...]
    valid_fraction: float
    age_s: float


class Validator:
    def __init__(self, *, max_age_s=0.25, minimum_m=0.1, maximum_m=10, min_valid_fraction=0.1):
        if (
            not all(map(math.isfinite, (max_age_s, minimum_m, maximum_m, min_valid_fraction)))
            or not 0 < max_age_s <= 1
            or not 0 < minimum_m < maximum_m
            or not 0 < min_valid_fraction <= 1
        ):
            raise ValueError("invalid depth validation policy")
        self.max_age = max_age_s
        self.minimum = minimum_m
        self.maximum = maximum_m
        self.minimum_fraction = min_valid_fraction
        self.last_host = None
        self.last_sensor = None
        self.binding = None
        self.last_id = None

    def reset(self):
        self.last_host = self.last_sensor = self.binding = self.last_id = None

    def validate(self, f, now):
        age = now - f.host_s
        reasons = []
        binding = (f.source, f.epoch, f.calibration_ref)
        if self.binding is not None and binding != self.binding:
            reasons.append("source_or_format_changed")
        if not math.isfinite(now) or not 0 <= age <= self.max_age:
            reasons.append("stale_or_future_depth")
        if self.last_host is not None and f.host_s <= self.last_host:
            reasons.append("host_time_disorder")
        if (
            f.sensor_s is not None
            and self.last_sensor is not None
            and f.sensor_s <= self.last_sensor
        ):
            reasons.append("sensor_time_disorder")
        if self.last_id == f.frame_id:
            reasons.append("repeated_depth_frame")
        ratio = float(np.isfinite(f.meters(self.minimum, self.maximum)).mean())
        if ratio < self.minimum_fraction:
            reasons.append("insufficient_valid_depth")
        reasons.extend(f.errors)
        # A changed format is latched until an explicit reset/restart.
        if self.binding is None:
            self.binding = binding
        self.last_host = max(self.last_host or 0, f.host_s)
        if f.sensor_s is not None:
            self.last_sensor = max(self.last_sensor or 0, f.sensor_s)
        self.last_id = f.frame_id
        return Validation(not reasons, tuple(reasons), ratio, age)
