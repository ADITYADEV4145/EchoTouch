"""External event clock fits and hold-out drift checks, separate from frame pairing."""

from dataclasses import asdict, dataclass

import numpy as np

from echotouch.metrology.profile import nonnegative


@dataclass(frozen=True)
class ClockStudy:
    sensor_clock: str
    reference_clock: str
    sensor_anchor_s: float
    reference_anchor_s: float
    rate: float
    max_fit_residual_s: float
    reference_error_s: float
    valid_until_sensor_s: float
    drift_bound_ppm: float
    provenance: str

    def __post_init__(self):
        if (
            not self.sensor_clock
            or not self.reference_clock
            or not self.provenance
            or self.sensor_clock == self.reference_clock
            or not all(
                np.isfinite(v) for v in (self.sensor_anchor_s, self.reference_anchor_s, self.rate)
            )
            or not 0.999 <= self.rate <= 1.001
            or any(
                not nonnegative(v)
                for v in (
                    self.max_fit_residual_s,
                    self.reference_error_s,
                    self.drift_bound_ppm,
                    self.valid_until_sensor_s,
                )
            )
            or self.valid_until_sensor_s <= self.sensor_anchor_s
            or self.drift_bound_ppm > 1000
        ):
            raise ValueError("invalid clock characterization")

    def map_time(self, sensor_s):
        if (
            not np.isfinite(sensor_s)
            or not self.sensor_anchor_s <= sensor_s <= self.valid_until_sensor_s
        ):
            raise ValueError("clock characterization expired or discontinuous")
        return self.reference_anchor_s + self.rate * (sensor_s - self.sensor_anchor_s)

    def error(self, sensor_s):
        self.map_time(sensor_s)
        return (
            self.max_fit_residual_s
            + self.reference_error_s
            + abs(sensor_s - self.sensor_anchor_s) * self.drift_bound_ppm * 1e-6
        )

    def drift_check(self, sensor_s, independently_measured_reference_s):
        return bool(
            abs(self.map_time(sensor_s) - independently_measured_reference_s)
            <= self.error(sensor_s)
        )


def fit_clock(
    sensor_s,
    reference_s,
    *,
    event_ids,
    reference_error_s,
    drift_bound_ppm,
    horizon_s,
    sensor_clock,
    reference_clock,
    provenance,
    correspondence,
):
    x, y = np.asarray(sensor_s, float), np.asarray(reference_s, float)
    if (
        x.ndim != 1
        or x.shape != y.shape
        or not 5 <= len(x) <= 100000
        or len(event_ids) != len(x)
        or len(set(event_ids)) != len(x)
        or not np.isfinite(x).all()
        or not np.isfinite(y).all()
        or np.any(np.diff(x) <= 0)
        or np.any(np.diff(y) <= 0)
        or x[-1] - x[0] < 1
        or not all((sensor_clock, reference_clock, provenance))
        or sensor_clock == reference_clock
        or correspondence != "independent_external_events"
        or any(not nonnegative(v) for v in (reference_error_s, drift_bound_ppm, horizon_s))
        or horizon_s <= 0
        or horizon_s > 3600
        or drift_bound_ppm > 1000
    ):
        raise ValueError("independently matched, monotonic clock observations required")
    dx, dy = x - x[0], y - y[0]
    rate, intercept = np.linalg.lstsq(np.column_stack((dx, np.ones(len(x)))), dy, rcond=None)[0]
    if not 0.999 <= rate <= 1.001:
        raise ValueError("clock rate outside characterization domain")
    residual = float(np.max(abs(dy - (rate * dx + intercept))))
    return ClockStudy(
        sensor_clock,
        reference_clock,
        float(x[0]),
        float(y[0] + intercept),
        float(rate),
        residual,
        reference_error_s,
        float(x[-1] + horizon_s),
        drift_bound_ppm,
        provenance,
    )


def constant_offset_candidate(study, start_sensor_s, end_sensor_s):
    """Conservative compatibility with Phase11's offset-only ClockMap; not installation."""
    first, last = study.map_time(start_sensor_s), study.map_time(end_sensor_s)
    if end_sensor_s <= start_sensor_s:
        raise ValueError("positive mapping interval required")
    offset = first - start_sensor_s
    error = max(study.error(start_sensor_s), study.error(end_sensor_s)) + abs(
        (last - end_sensor_s) - offset
    )
    return {
        "study": asdict(study),
        "offset_s": offset,
        "error_bound_s": error,
        "reference_start_s": first,
        "reference_end_s": last,
        "hardware_qualified": False,
        "installation": "explicit review required",
    }


# ClockMap is intentionally not automatically constructed: its source identity and expiry
# must be bound by the acquisition adapter after an independent timing acceptance review.
