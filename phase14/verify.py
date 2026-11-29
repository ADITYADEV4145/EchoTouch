"""Analytic software controls. Produces no physical calibration or range evidence."""

import argparse
import csv
import importlib.metadata
import platform
import sys
from dataclasses import asdict, replace
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from echotouch.evidence import freeze_package
from echotouch.metrology.analysis import range_report
from echotouch.metrology.profile import Profile, Sensor, Transform, fit_fixture
from echotouch.metrology.surface import ErrorBudget, estimate_surface
from echotouch.metrology.timing import fit_clock
from echotouch.rgbd.calibration import Calibration, Intrinsics
from echotouch.rgbd.contracts import Capabilities, DepthFrame, Encoding, Origin
from echotouch.vision.contracts import CameraModel
from phase12.common import git, save, sha


def fixture():
    camera = CameraModel(16, 16, 80.0, 80.0, 7.5, 7.5, "analytic14")
    intr = Intrinsics(camera)
    rotation = tuple(map(tuple, np.eye(3)))
    cal = Calibration(
        "analytic14",
        "1",
        Origin.SYNTHETIC,
        "rgb",
        "depth",
        intr,
        intr,
        rotation,
        (0.0, 0.0, 0.0),
        "registered",
        "analytic fixture",
        0.001,
        qualification="synthetic_fixture",
    )
    sensor = Sensor(
        "depth",
        "0000",
        "0000",
        None,
        None,
        "analytic",
        (16, 16),
        Encoding.MM.value,
        "analytic identity",
    )
    p = Profile(
        "analytic14",
        "1",
        "synthetic",
        replace(sensor, source_id="rgb"),
        sensor,
        cal.digest(),
        ("a" * 64,),
        "2026-01-01T00:00:00+00:00",
        "2027-01-01T00:00:00+00:00",
        0.001,
        (0.1, 5.0),
        (0, 65535),
        "exact quantized planes",
        0.0,
        0.0,
        0.0,
        "fixture",
        Transform("camera_optical", "cane_fixture", rotation, (0.0, 0.0, 0.0)),
        "analytic stationary only",
        2.0,
        "analytic host receipt",
        "analytic sensor exposure",
        0.0,
        0.0,
        0.005,
    )
    c = Capabilities(
        "depth", Origin.SYNTHETIC, 16, 16, Encoding.MM, 0.001, "analytic", "sensor", "analytic14"
    )
    budget = ErrorBudget(
        0.001, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, "analytic quantization bound in radial metres"
    )
    return cal, p, c, budget


def verify(output):
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    cal, p, c, budget = fixture()
    save(output / "analytic_profile.json", asdict(p))
    cal.save(output / "analytic_geometry.json")
    rows = []
    controls = []
    yy, xx = np.mgrid[1:15, 1:15]
    ray_factor = np.sqrt(1 + ((xx - 7.5) / 80) ** 2 + ((yy - 7.5) / 80) ** 2)
    for session, z in enumerate((0.3, 0.6, 1.0, 2.0, 4.0)):
        reference = float(np.median(z * ray_factor))
        for repeat in range(4):
            raw = np.full((16, 16), round(z * 1000), dtype="<u2")
            f = DepthFrame(
                f"{session}-{repeat}",
                c,
                0,
                raw,
                32,
                10.0 + repeat,
                10.0 + repeat,
                (0, 65535),
                "analytic14",
            )
            kwargs = dict(
                utc=datetime(2026, 11, 28, tzinfo=UTC),
                now_s=f.host_s + 0.01,
                mount_id="fixture",
                mount_delta_deg=0.0,
                pair_delta_s=0.0,
                pair_status="synced",
                motion_quality="stationary_measured",
                budget=budget,
                support_source_id="depth",
                support_calibration_id="analytic14",
            )
            result = estimate_surface(f, np.ones((16, 16), bool), cal, p, **kwargs)
            if result.distance_m is None or abs(result.distance_m - reference) > 0.000001:
                raise AssertionError("analytic ray geometry control failed")
            rows.append(
                dict(
                    session_id=f"analytic-{session}",
                    observation_id=str(repeat),
                    recording_id=f"analytic-{session}",
                    split="development" if session < 2 else "held_out",
                    origin="analytic",
                    condition="stationary_cane",
                    quantity="radial_surface_m",
                    reference_quantity="radial_surface_m",
                    reference_kind="analytic_geometry",
                    reference_method="exact pinhole ray ranges on analytic plane",
                    reference_evidence_sha256=sha(output / "analytic_geometry.json"),
                    reference_m=reference,
                    reference_error_m=0.0,
                    measured_m=result.distance_m,
                    invalid_fraction=result.invalid_fraction,
                    material="analytic plane",
                    environment="analytic",
                    mount_id="fixture",
                    calibration_id="analytic14",
                    angle_deg=0.0,
                    warmup_s=0.0,
                    failure_reason=None,
                )
            )
    variants = [
        ("stale", {"now_s": f.host_s + 1}, None),
        ("unpaired", {"pair_status": "unpaired"}, None),
        ("motion", {"motion_quality": "unknown"}, None),
        ("mount", {"mount_delta_deg": 3.0}, None),
        ("unknown_error", {"budget": ErrorBudget()}, None),
        ("occluded", {"occluded": True}, None),
        ("zero", {}, np.zeros((16, 16), dtype="<u2")),
        ("saturated", {}, np.full((16, 16), 65535, dtype="<u2")),
        ("mixed", {}, np.tile(np.array([2000] * 8 + [4000] * 8, dtype="<u2"), (16, 1))),
    ]
    for name, changes, raw in variants:
        r = estimate_surface(
            replace(f, raw=raw) if raw is not None else f,
            np.ones((16, 16), bool),
            cal,
            p,
            **{**kwargs, **changes},
        )
        if r.distance_m is not None or r.physical_guidance:
            raise AssertionError(f"{name} promoted unavailable metric")
        controls.append(dict(case=name, **r.hazard_payload()))
    report = range_report(rows, origin="analytic")
    save(output / "range_observations.json", dict(rows=rows, origin="analytic"))
    save(output / "range_summary.json", report)
    with (output / "range_observations.csv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    save(output / "rejection_controls.json", controls)
    points = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1.0]], float)
    mount = fit_fixture(
        points, points + [0.1, 0.2, 0.3], reference="analytic surveyed fixture", split="fit"
    )
    save(output / "mount_control.json", mount)
    clock = fit_clock(
        np.arange(10.0),
        20 + np.arange(10.0) * 1.00002,
        event_ids=list(range(10)),
        reference_error_s=0.0001,
        drift_bound_ppm=30.0,
        horizon_s=10,
        sensor_clock="analytic_sensor",
        reference_clock="analytic_reference",
        provenance="analytic external event correspondences",
        correspondence="independent_external_events",
    )
    save(output / "clock_control.json", asdict(clock))
    if clock.drift_check(10, clock.map_time(10) + 0.01):
        raise AssertionError("clock drift not rejected")
    summary = dict(
        schema=1,
        git_commit=git("rev-parse", "HEAD"),
        git_dirty=bool(git("status", "--porcelain")),
        python=sys.version,
        platform=platform.platform(),
        numpy_version=importlib.metadata.version("numpy"),
        opencv_version=importlib.metadata.version("opencv-python-headless"),
        lock_sha256=sha("uv.lock"),
        source_sha256=freeze_package(output),
        origin="analytic",
        plane_observations=len(rows),
        rejection_controls=len(controls),
        physical_observations=0,
        hardware_acceptance="BLOCKED",
        physical_guidance=False,
        scope="Exact analytic correctness, not physical accuracy or scheduler benefit",
        artifacts={x.name: sha(x) for x in output.iterdir() if x.is_file()},
    )
    save(output / "summary.json", summary)
    print(summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    verify(args.output)


if __name__ == "__main__":
    main()
