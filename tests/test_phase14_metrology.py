"""Analytic metrology correctness and abstention. No physical acceptance assertions."""

import json
from dataclasses import asdict, replace
from datetime import UTC, datetime

import numpy as np
import pytest

from echotouch.metrology.analysis import drift_report, range_report
from echotouch.metrology.profile import Profile, Sensor, Transform, fit_fixture
from echotouch.metrology.surface import ErrorBudget, estimate_surface
from echotouch.metrology.timing import constant_offset_candidate, fit_clock
from echotouch.rgbd.calibration import Calibration, Intrinsics
from echotouch.rgbd.contracts import Capabilities, DepthFrame, Encoding, Origin
from echotouch.vision.contracts import CameraModel
from phase14.tools import capture_corners


@pytest.fixture
def scene():
    cam = CameraModel(16, 16, 80.0, 80.0, 7.5, 7.5, "analytic14")
    intr = Intrinsics(cam)
    rotation = tuple(map(tuple, np.eye(3)))
    calibration = Calibration(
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
        "2bc5",
        "0403",
        None,
        None,
        "analytic",
        (16, 16),
        Encoding.MM.value,
        "analytic identity, not physical device",
    )
    profile = Profile(
        "test14",
        "1",
        "synthetic",
        replace(sensor, source_id="rgb", pid="0501"),
        sensor,
        calibration.digest(),
        ("a" * 64,),
        "2026-01-01T00:00:00+00:00",
        "2027-01-01T00:00:00+00:00",
        0.001,
        (0.1, 5.0),
        (0, 65535),
        "analytic fixed plane",
        0.0,
        0.0,
        0.0,
        "fixture",
        Transform("camera_optical", "cane_fixture", rotation, (0.0, 0.0, 0.0)),
        "analytic stationary test",
        2.0,
        "host monotonic receipt",
        "analytic exposure",
        0.0,
        0.0,
        0.005,
    )
    source = Capabilities(
        "depth", Origin.SYNTHETIC, 16, 16, Encoding.MM, 0.001, "analytic", "sensor", "analytic14"
    )
    frame = DepthFrame(
        "one",
        source,
        0,
        np.full((16, 16), 2000, dtype="<u2"),
        32,
        10.0,
        10.0,
        (0, 65535),
        "analytic14",
    )
    budget = ErrorBudget(0.01, 0.01, 0.01, 0.01, 0.001, 1.0, 0.1, 0.001, "declared analytic bounds")
    kwargs = dict(
        utc=datetime(2026, 11, 28, tzinfo=UTC),
        now_s=10.01,
        mount_id="fixture",
        mount_delta_deg=0.0,
        pair_delta_s=0.0,
        pair_status="synced",
        motion_quality="stationary_measured",
        budget=budget,
        support_source_id="depth",
        support_calibration_id="analytic14",
    )
    return frame, calibration, profile, kwargs


def run(scene, **changes):
    frame, calibration, profile, kwargs = scene
    kwargs.update(changes)
    return estimate_surface(frame, np.ones((16, 16), bool), calibration, profile, **kwargs)


def test_surface_uses_ray_ranges_and_actual_sample(scene):
    r = run(scene)
    assert r.distance_m > 2 and r.axial_diagnostic_m == 2
    assert r.quality == "analytic_only" and not r.physical_guidance
    assert r.valid_samples == 196 and r.error_envelope_m > 0.04
    assert r.calibration_id == "analytic14" and r.profile_id == "test14"
    assert np.linalg.norm(r.representative_point_m) == pytest.approx(r.distance_m, abs=0.001)
    assert r.hazard_payload()["uncertainty_kind"].endswith("not_probability")


@pytest.mark.parametrize(
    "change,reason",
    [
        ({"now_s": 10.3}, "depth_stale_or_clock_discontinuity"),
        ({"now_s": 9.0}, "depth_stale_or_clock_discontinuity"),
        ({"pair_status": "approximate"}, "pair_unavailable_or_outside_tolerance"),
        ({"pair_status": "unpaired"}, "pair_unavailable_or_outside_tolerance"),
        ({"pair_delta_s": 0.01}, "pair_unavailable_or_outside_tolerance"),
        ({"mount_id": "loose"}, "mount_unverified_or_shifted"),
        ({"mount_delta_deg": 3.0}, "mount_unverified_or_shifted"),
        ({"motion_quality": "unknown"}, "motion_quality_unknown"),
        ({"occluded": True}, "occlusion_requires_new_support"),
        ({"budget": ErrorBudget()}, "required_error_bound_unknown"),
    ],
)
def test_safe_degradation(scene, change, reason):
    r = run(scene, **change)
    assert r.distance_m is None and reason in r.reasons
    assert not r.hazard_payload()["physical_guidance"]


@pytest.mark.parametrize("bad", [0, 65535])
def test_invalid_pixels(scene, bad):
    f, c, p, k = scene
    f = replace(f, raw=np.full((16, 16), bad, dtype="<u2"))
    r = estimate_surface(f, np.ones((16, 16), bool), c, p, **k)
    assert r.distance_m is None and r.valid_fraction == 0


def test_mixed_foreground_rejected_without_selecting_closest(scene):
    f, c, p, k = scene
    z = f.raw.copy()
    z[:, 8:] = 4000
    r = estimate_surface(replace(f, raw=z), np.ones((16, 16), bool), c, p, **k)
    assert r.distance_m is None and "mixed_surface_or_depth_discontinuity" in r.reasons


def test_boundary_is_eroded(scene):
    f, c, p, k = scene
    z = f.raw.copy()
    z[0, :] = 4500
    r = estimate_surface(replace(f, raw=z), np.ones((16, 16), bool), c, p, **k)
    assert r.distance_m is not None


def test_wrong_resolution_and_missing_geometry(scene):
    f, c, p, k = scene
    assert estimate_surface(f, np.ones((16, 16), bool), None, p, **k).distance_m is None
    p = replace(p, depth=replace(p.depth, resolution=(12, 12)))
    assert estimate_surface(f, np.ones((16, 16), bool), c, p, **k).distance_m is None


def test_no_real_profile_qualification_flag(scene):
    f, c, p, k = scene
    p = replace(p, origin="live")
    r = estimate_surface(f, np.ones((16, 16), bool), c, p, **k)
    assert r.distance_m is None and "physical_metrology_not_qualified" in r.reasons
    with pytest.raises(TypeError):
        Profile(**{**asdict(p), "hardware_qualified": True})


def test_profile_roundtrip_and_invalid_files(scene, tmp_path):
    _, c, p, k = scene
    path = tmp_path / "profile.json"
    path.write_text(json.dumps(asdict(p)))
    loaded = Profile.load(path)
    assert loaded.check(c, utc=k["utc"], mount_id="fixture", mount_delta_deg=0) == []
    for delta in (
        {"schema": 2},
        {"depth_scale_m": 0},
        {"evidence_sha256": ("not a hash",)},
        {"pairing_tolerance_s": 1},
        {"valid_until_utc": "2020-01-01T00:00:00+00:00"},
    ):
        with pytest.raises(ValueError):
            replace(p, **delta)
    assert "profile_expired" in p.check(
        c, utc=datetime(2030, 1, 1, tzinfo=UTC), mount_id="fixture", mount_delta_deg=0
    )


def test_named_transform_inverse_and_fixture_fit():
    a = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1.0]], float)
    r = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]])
    b = a @ r.T + [0.1, 0.2, 0.3]
    report = fit_fixture(a, b, reference="independently surveyed analytic fixture", split="fit")
    t = Transform(**report["transform"])
    assert np.allclose(t.apply(a), b) and np.allclose(t.inverse().apply(b), a)
    assert report["fit_max_m"] < 1e-12 and report["held_out_error_m"] is None
    with pytest.raises(ValueError):
        Transform("a", "b", np.diag([-1, 1, 1]), (0, 0, 0))
    with pytest.raises(ValueError):
        fit_fixture(a, a, reference="fixture", split="held_out")
    with pytest.raises(ValueError):
        fit_fixture(a[:3] * 0, a[:3] * 0, reference="fixture", split="fit")


def clock(**extra):
    kw = dict(
        sensor_s=np.arange(8.0),
        reference_s=10 + np.arange(8.0) * 1.00002,
        event_ids=list(range(8)),
        reference_error_s=0.0001,
        drift_bound_ppm=30.0,
        horizon_s=10,
        sensor_clock="depth",
        reference_clock="trigger",
        provenance="analytic external events",
        correspondence="independent_external_events",
    )
    kw.update(extra)
    return fit_clock(**kw)


def test_clock_drift_expiry_and_offset_adapter():
    c = clock()
    assert c.rate == pytest.approx(1.00002)
    assert c.map_time(5) == pytest.approx(15.0001)
    assert c.drift_check(6, 16.00012)
    assert not c.drift_check(6, 16.1)
    with pytest.raises(ValueError):
        c.map_time(18)
    with pytest.raises(ValueError):
        clock(correspondence="nearest_frame_pairs")
    with pytest.raises(ValueError):
        clock(sensor_s=np.zeros(8))
    report = constant_offset_candidate(c, 2, 10)
    assert report["error_bound_s"] > 0.0001 and not report["hardware_qualified"]


def observation(session="s1", index=0, origin="analytic", **changes):
    row = dict(
        session_id=session,
        observation_id=str(index),
        recording_id="recording" + session,
        split="held_out",
        origin=origin,
        condition="stationary_cane",
        quantity="axial_surface_m",
        reference_quantity="axial_surface_m",
        reference_kind="analytic_geometry" if origin == "analytic" else "independent_physical",
        reference_method="survey fixture" if origin == "physical" else "exact plane",
        reference_evidence_sha256="b" * 64,
        reference_m=2.0,
        reference_error_m=0.001,
        measured_m=2.01,
        invalid_fraction=0.1,
        material="matte",
        environment="analytic fixture",
        mount_id="fixture",
        calibration_id="analytic14",
        angle_deg=0.0,
        warmup_s=10.0,
        failure_reason=None,
    )
    row.update(changes)
    return row


def test_session_analysis_failures_and_repeatability():
    rows = [
        observation(index=0),
        observation(index=1, measured_m=2.03),
        observation(index=2, measured_m=None, failure_reason="occluded"),
    ]
    report = range_report(rows, origin="analytic")
    assert report["sessions"] == 1 and report["failure_fraction"] == pytest.approx(1 / 3)
    assert report["groups"][0]["mae_m"] == pytest.approx(0.02)
    assert report["groups"][0]["repeatability_sd_m"] == pytest.approx(0.02 / np.sqrt(2))
    assert report["session_bootstrap_95pct_ci_m"] is None


def test_no_frame_pseudoreplication_or_leakage():
    rows = [observation(index=i) for i in range(100)]
    assert (
        range_report(rows, origin="analytic")["held_out_sessions_with_available_measurements"] == 1
    )
    for rows in (
        [observation(), observation()],
        [observation(), observation(index=1, split="development")],
        [observation(), observation(session="s2", split="development", recording_id="recordings1")],
        [observation(reference_quantity="radial_surface_m")],
        [observation(origin="physical")],
    ):
        with pytest.raises(ValueError):
            range_report(rows, origin="analytic")


def test_ci_requires_explicit_design_not_session_names():
    # Fabricated numeric fixtures test statistics ONLY; not exported as physical evidence.
    rows = [
        observation(session=f"s{i}", origin="physical", measured_m=2 + i * 0.01) for i in range(6)
    ]
    assert range_report(rows, origin="physical")["session_bootstrap_95pct_ci_m"] is None
    report = range_report(
        rows, origin="physical", independence_design="independent synthetic test blocks"
    )
    assert report["session_bootstrap_95pct_ci_m"] is not None and not report["hardware_qualified"]


def test_drift_invalidates_candidate():
    r = drift_report(
        [0, 0, 0],
        [0, 0.1, 0],
        maximum_change=0.05,
        quantity="independent_range_error_m",
        evidence="analytic",
    )
    assert r["action"] == "invalidate_candidate" and not r["hardware_qualified"]


def test_capture_rejects_colorized_depth():
    with pytest.raises(ValueError):
        capture_corners({"schema": 1, "kind": "colorized_depth"})


def test_stateful_faults_require_explicit_reset(scene):
    from echotouch.metrology.surface import SurfaceEngine

    f, c, p, k = scene
    engine = SurfaceEngine()
    mask = np.ones((16, 16), bool)
    assert engine.measure(f, mask, c, p, **k).distance_m is not None
    assert engine.measure(f, mask, c, p, **k).distance_m is None
    moved = replace(f, frame_id="two", host_s=10.1, sensor_s=10.1)
    k["now_s"] = 10.11
    k["mount_delta_deg"] = 5
    assert engine.measure(moved, mask, c, p, **k).distance_m is None
    k["mount_delta_deg"] = 0
    k["now_s"] = 10.21
    next_frame = replace(f, frame_id="three", host_s=10.2, sensor_s=10.2)
    assert engine.measure(next_frame, mask, c, p, **k).distance_m is None
    engine.reset()
    assert engine.measure(next_frame, mask, c, p, **k).distance_m is not None
    assert engine.unavailable(10.3, p, "sensor_disconnected").distance_m is None
    assert (
        engine.measure(
            replace(next_frame, frame_id="four", host_s=10.4, sensor_s=10.4),
            mask,
            c,
            p,
            **{**k, "now_s": 10.41},
        ).distance_m
        is None
    )


def test_captured_checkerboard_and_fit(tmp_path):
    import hashlib

    import cv2

    from phase14.tools import fit_captured_intrinsics

    board = np.zeros((7 * 40, 8 * 40), np.uint8)
    for row in range(7):
        for col in range(8):
            board[row * 40 : (row + 1) * 40, col * 40 : (col + 1) * 40] = (row + col) % 2 * 255
    image = tmp_path / "board.png"
    cv2.imwrite(str(image), board)
    manifest = dict(
        schema=1,
        kind="rgb",
        origin="synthetic",
        board_inner_corners=[7, 6],
        square_size_m=0.02,
        square_size_reference="analytic test grid",
        images=[
            dict(
                path=str(image),
                sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
                session_id="fit",
                split="fit",
            )
        ],
    )
    capture = capture_corners(manifest)
    assert capture["observations"][0]["status"] == "found"
    assert not capture["hardware_qualified"]
    # Exact projected views with different board poses test fitting, not physical accuracy.
    obj = np.array([[x * 0.02, y * 0.02, 0] for y in range(6) for x in range(7)], float)
    k = np.array([[500.0, 0, 320], [0, 510, 240], [0, 0, 1.0]])
    observations = []
    for i in range(12):
        r = np.array([0.06 * i, -0.02 * i, 0.01 * i])
        t = np.array([-0.04 + 0.002 * i, -0.03, 0.6 + 0.03 * i])
        points, _ = cv2.projectPoints(obj, r, t, k, np.zeros(5))
        observations.append(
            dict(
                session_id="fit" if i < 10 else "held",
                split="fit" if i < 10 else "held_out",
                image_sha256=f"{i:064x}",
                image_size=[640, 480],
                image_points_px=points.reshape(-1, 2).tolist(),
                object_points_m=obj.tolist(),
            )
        )
    report = fit_captured_intrinsics(
        dict(origin="synthetic", observations=observations), "analytic projection"
    )
    assert report["rms_px"] < 0.001 and len(report["held_out_views"]) == 2
    assert not report["hardware_verified"]
    with pytest.raises(ValueError):
        fit_captured_intrinsics(
            dict(origin="synthetic", observations=observations + [observations[0]]), "analytic"
        )


def test_profile_bundle_and_support_binding(scene, tmp_path):
    import hashlib

    from echotouch.metrology.profile import validate_bundle

    f, c, p, k = scene
    evidence = tmp_path / "evidence.txt"
    evidence.write_text("analytic reference")
    p = replace(p, evidence_sha256=(hashlib.sha256(evidence.read_bytes()).hexdigest(),))
    assert validate_bundle(p, c, [evidence])["companion_reasons"] == []
    evidence.write_text("changed")
    assert (
        "evidence_files_missing_or_changed"
        in validate_bundle(p, c, [evidence])["companion_reasons"]
    )
    assert run(scene, support_source_id="rgb").distance_m is None
    assert run(scene, support_calibration_id="wrong").distance_m is None
    k["budget"] = replace(k["budget"], clock_s=None)
    assert estimate_surface(f, np.ones((16, 16), bool), c, p, **k).distance_m is None


def test_stereo_capture_fit_and_timing_rejection(tmp_path, scene):
    import cv2

    from phase14.tools import fit_captured_stereo

    _, cal, _, _ = scene
    path = tmp_path / "cal.json"
    cal.save(path)
    obj = np.array([[x * 0.02, y * 0.02, 0] for y in range(6) for x in range(7)], float)
    depth = []
    rgb = []
    times = []
    for i in range(10):
        rot = np.array([0.04 * i, -0.03 * i, 0.02 * i])
        t = np.array([-0.04, -0.03, 0.8 + 0.02 * i])
        a, _ = cv2.projectPoints(obj, rot, t, cal.depth.matrix(), np.zeros(5))
        b, _ = cv2.projectPoints(obj, rot, t + [0.02, 0, 0], cal.rgb.matrix(), np.zeros(5))
        row = dict(
            pair_id=str(i),
            session_id="fit",
            split="fit",
            object_points_m=obj.tolist(),
            image_size=[16, 16],
        )
        depth.append({**row, "image_points_px": a.reshape(-1, 2).tolist()})
        rgb.append({**row, "image_points_px": b.reshape(-1, 2).tolist()})
        times.append(
            dict(
                pair_id=str(i),
                method="independent_external_events",
                reference="analytic",
                delta_s=0.0,
                error_bound_s=0.0,
            )
        )
    d = dict(kind="depth_intensity", origin="synthetic", observations=depth)
    r = dict(kind="rgb", origin="synthetic", observations=rgb)
    result = fit_captured_stereo(d, r, path, times, "analytic projection")
    assert result["fit_rms_px"] < 0.001
    assert result["translation_m"][0] == pytest.approx(0.02, abs=1e-5)
    assert result["rgb_to_depth"]["translation_m"][0] == pytest.approx(-0.02, abs=1e-5)
    assert not result["hardware_verified"]
    times[0]["method"] = "nearest_pairs"
    with pytest.raises(ValueError):
        fit_captured_stereo(d, r, path, times, "analytic")
