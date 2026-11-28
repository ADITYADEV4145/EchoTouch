"""Analytic/simulated-depth tests; never a physical Astra acceptance test."""

import time
from dataclasses import replace
from datetime import UTC, datetime

import numpy as np
import pytest

from echotouch.rgbd.association import associate
from echotouch.rgbd.calibration import (
    Calibration,
    Intrinsics,
    MountState,
    known_distance_report,
)
from echotouch.rgbd.contracts import Capabilities, DepthFrame, Encoding, Origin, Validator
from echotouch.rgbd.pipeline import Fallback, Fusion
from echotouch.rgbd.sources import (
    AstraOpenNI,
    DepthCapture,
    SyntheticSource,
    UnavailableDepth,
    UnavailableSource,
)
from echotouch.rgbd.sync import ClockMap, ColorFrame, Synchronizer, estimate_offset
from echotouch.rgbd.temporal import DistanceFilter
from echotouch.sensors.orbbec import Sample
from echotouch.vision.contracts import CameraModel, Detection

NOW = datetime(2026, 11, 28, tzinfo=UTC)


def caps(encoding=Encoding.MM, scale=0.001, origin=Origin.SYNTHETIC):
    return Capabilities(
        "fixture_depth",
        origin,
        16,
        16,
        encoding,
        scale,
        "analytic documented test units",
        "fixture_clock",
        "analytic-v1",
    )


def calibration(**kwargs):
    i = Intrinsics(CameraModel(16, 16, 20, 20, 7.5, 7.5, "analytic-v1"))
    d = dict(
        calibration_id="analytic-v1",
        revision="fixture1",
        origin=Origin.SYNTHETIC,
        rgb_source="fixture_rgb",
        depth_source="fixture_depth",
        rgb=i,
        depth=i,
        rotation=((1.0, 0, 0), (0, 1.0, 0), (0, 0, 1.0)),
        translation_m=(0.0, 0, 0),
        alignment="registered",
        provenance="analytic geometry only; no physical measurement",
        depth_scale_m=0.001,
        translation_std_m=0.001,
        rotation_std_rad=0.001,
        intrinsics_std_px=0.1,
        noise_floor_m=0.003,
        qualification="synthetic_fixture",
    )
    d.update(kwargs)
    return Calibration(**d)


def pair(raw=None, t=0, *, cap=None, delta=0):
    c = cap or caps()
    raw = np.full((16, 16), 1000, np.uint16) if raw is None else raw
    d = DepthFrame(str(t), c, 1, raw, raw.strides[0], t, t, (0, 65535), c.calibration_ref)
    rgb = ColorFrame(
        str(t),
        "fixture_rgb",
        c.origin,
        1,
        Sample(
            np.zeros((16, 16, 3), np.uint8),
            t,
            int(t * 1000),
            t + delta,
            clock_domain="fixture_clock",
        ),
        "analytic-v1",
    )
    s = Synchronizer()
    s.add_rgb(rgb)
    s.add_depth(d)
    return s.pop(t)


@pytest.mark.parametrize(
    "encoding,scale,raw,expected",
    [
        (Encoding.MM, 0.001, 1000, 1),
        (Encoding.UM100, 0.0001, 10000, 1),
        (Encoding.DOCUMENTED, 0.0002, 5000, 1),
        (Encoding.METERS, 1.0, 1, 1),
    ],
)
def test_explicit_units_and_invalid_values(encoding, scale, raw, expected):
    dtype = np.float32 if encoding == Encoding.METERS else np.uint16
    a = np.full((16, 16), raw, dtype)
    a[0, 0] = 0
    p = pair(a, cap=caps(encoding, scale))
    assert np.isnan(p.depth.meters()[0, 0])
    assert p.depth.meters()[1, 1] == pytest.approx(expected)
    assert not p.depth.raw.flags.writeable
    a[1, 1] = 0
    assert p.depth.meters()[1, 1] == pytest.approx(expected)


def test_stride_dtype_buffer_bounds_and_mask():
    a = np.zeros((16, 18), np.uint16)[:, :16]
    a[:] = 1000
    f = DepthFrame("padded", caps(), 1, a, 36, 0, 0, (0,), "analytic-v1")
    assert f.raw.strides == (36, 2)
    with pytest.raises(ValueError):
        DepthFrame("bad", caps(), 1, a, 32, 0, 0, (0,), "analytic-v1")
    unsafe = np.lib.stride_tricks.as_strided(
        np.zeros(1, np.uint16), shape=(16, 16), strides=(32, 2)
    )
    with pytest.raises(ValueError):
        DepthFrame("unsafe", caps(), 1, unsafe, 32, 0, 0, (0,), "analytic-v1")
    with pytest.raises(ValueError):
        DepthFrame(
            "wrong", caps(), 1, np.zeros((16, 16), np.float32), 64, 0, 0, (0,), "analytic-v1"
        )
    unsafe_mask = np.lib.stride_tricks.as_strided(
        np.ones(1, np.float32), shape=(16, 16), strides=(64, 4)
    )
    with pytest.raises(ValueError):
        replace(f, validity=unsafe_mask)
    mask = np.ones((16, 16), np.float32)
    mask[0] = 0.1
    g = replace(f, validity=mask)
    assert np.isnan(g.meters()[0]).all()


def test_validation_staleness_progression_changes_support():
    f = pair().depth
    v = Validator()
    assert v.validate(f, 0).usable
    assert "repeated_depth_frame" in v.validate(f, 0).reasons
    v.reset()
    assert "stale_or_future_depth" in v.validate(f, 1).reasons
    v.reset()
    bad = replace(f, raw=np.zeros((16, 16), np.uint16))
    assert "insufficient_valid_depth" in v.validate(bad, 0).reasons
    v.reset()
    assert v.validate(f, 0).usable
    changed = pair(t=0.1, cap=replace(caps(), scale_m=0.0001, encoding=Encoding.UM100)).depth
    assert "source_or_format_changed" in v.validate(changed, 0.1).reasons


def test_pairing_clocks_uncertainty_no_reuse_and_unpaired():
    p = pair()
    s = Synchronizer()
    s.add_rgb(p.rgb)
    s.add_depth(p.depth)
    assert s.pop(0).quality == "synced" and s.pop(0) is None
    s = Synchronizer()
    s.add_rgb(p.rgb)
    s.add_depth(replace(p.depth, sensor_s=0.1))
    assert s.pop(0) is None
    s.pop(1)
    assert s.snapshot()["counts"]["unpaired_rgb_stale"] == 1
    unknown = replace(p.depth, source=replace(caps(), sensor_clock="independent_clock"))
    s = Synchronizer()
    s.add_rgb(p.rgb)
    s.add_depth(unknown)
    assert s.pop(0).quality == "approximate"
    m = ClockMap(
        "independent_clock",
        "fixture_clock",
        -0.1,
        0.001,
        10,
        "known trigger fixture",
        Origin.SYNTHETIC,
    )
    s = Synchronizer(m)
    s.add_rgb(p.rgb)
    s.add_depth(replace(unknown, sensor_s=0.1))
    assert s.pop(0).quality == "synced"
    with pytest.raises(ValueError):
        estimate_offset(
            np.arange(5.0),
            np.arange(5.0) * 1.001,
            from_clock="a",
            to_clock="b",
            uncertainty_s=0,
            valid_until_host_s=10,
            evidence="test trigger",
            origin=Origin.SYNTHETIC,
        )


@pytest.mark.parametrize(
    "changes,reason", [({"calibration_ref": None}, "calibration_reference_mismatch")]
)
def test_missing_and_mismatched_calibration(changes, reason):
    p = pair()
    d = Detection((2, 2, 14, 14), "obstacle", 0.9)
    assert associate(p, d, None, utc=NOW).distance_m is None
    rgb = replace(p.rgb, **changes)
    bad = replace(p, rgb=rgb)
    assert reason in associate(bad, d, calibration(), utc=NOW).reasons
    live = pair(cap=caps(origin=Origin.LIVE))
    c = calibration(origin=Origin.LIVE, qualification="candidate")
    assert "live_hardware_not_verified" in associate(live, d, c, utc=NOW).reasons


def test_roi_statistics_ambiguity_occlusion_and_unknown_uncertainty():
    p = pair()
    d = Detection((2, 2, 14, 14), "obstacle", 0.9)
    a = associate(p, d, calibration(), utc=NOW)
    assert a.metric_usable and a.axial_m == pytest.approx(1) and a.sample_count >= 6
    assert associate(p, d, calibration(), utc=NOW, occluded=True).distance_m is None
    mixed = np.full((16, 16), 1000, np.uint16)
    mixed[:, 8:] = 2000
    assert associate(pair(mixed), d, calibration(), utc=NOW).distance_m is None
    assert (
        associate(pair(np.zeros((16, 16), np.uint16)), d, calibration(), utc=NOW).distance_m is None
    )
    unquantified = associate(p, d, calibration(translation_std_m=None), utc=NOW)
    assert not unquantified.metric_usable and unquantified.total_std_m is None
    assert (
        associate(p, Detection((0, 0, 8, 8), "unknown", 0.9), calibration(), utc=NOW).distance_m
        is None
    )


def test_distortion_projection_and_mount_gates():

    p = pair()
    c = calibration(alignment="extrinsic", translation_m=(0.05, 0, 0))
    from echotouch.rgbd.calibration import align_depth

    z = align_depth(p, c)
    assert np.isnan(z[:, 0]).all() and np.nanmedian(z) == pytest.approx(1)
    d = Detection((2, 2, 14, 14), "obstacle", 0.9)
    c = calibration(mount_id="cane_fixture", requires_mount_stability=True)
    assert not associate(p, d, c, utc=NOW).metric_usable
    assert associate(p, d, c, utc=NOW, mount=MountState("cane_fixture", "unknown", 0)).metric_usable
    assert (
        "alignment_drift"
        in associate(p, d, c, utc=NOW, mount=MountState("cane_fixture", "unknown", 0, 3)).reasons
    )


def test_temporal_outliers_near_step_dropout_and_motion():
    d = Detection((2, 2, 14, 14), "obstacle", 0.9)
    f = DistanceFilter()

    def m(t, z):
        return associate(
            pair(np.full((16, 16), int(z * 1000), np.uint16), t), d, calibration(), utc=NOW
        )

    for i in range(6):
        state = f.update(
            m(i * 0.1, 2 - i * 0.05), i * 0.1, binding="one", motion="stationary_verified"
        )
    assert state.radial_velocity_m_s < 0 and state.ttc_s is None
    far = f.update(m(0.6, 4), 0.6, binding="one", motion="stationary_verified")
    assert far.distance_m is None
    near = f.update(m(0.7, 0.5), 0.7, binding="one", motion="stationary_verified")
    assert (
        near.status == "sudden_near_unfiltered"
        and near.distance_m < 0.6
        and near.radial_velocity_m_s is None
    )
    assert f.missing(0.8).distance_m is None
    state = f.update(m(0.9, 0.5), 0.9, binding="one", motion="unknown")
    assert state.radial_velocity_m_s is None and len(f.history) == 1


def test_fusion_existing_tracks_evidence_and_fallback():
    fusion = Fusion(calibration())
    d = Detection((2, 2, 14, 14), "obstacle", 0.9)
    for i in range(6):
        p = pair(np.full((16, 16), 2000 - i * 20, np.uint16), i * 0.1)
        result = fusion.process(
            p, (d,), now_host_s=i * 0.1, utc=NOW, mount=MountState(motion="stationary_verified")
        )
    assert result.fallback == Fallback.SYNTHETIC and result.evidence.geometry == "synthetic_metric"
    assert len(result.evidence.candidates) == 1 and result.physical_guidance is False
    lost = fusion.process(None, (), now_host_s=0.6, utc=NOW)
    assert lost.fallback == Fallback.RGB_ONLY and lost.evidence.geometry == "unavailable"
    assert (
        fusion.process(None, (), now_host_s=0.7, utc=NOW, rgb_available=False).fallback
        == Fallback.UNAVAILABLE
    )


class FailedBridge:
    metadata = {}

    def start(self):
        raise TimeoutError("simulated legacy OpenNI USB timeout")

    def close(self):
        pass


class HungBridge:
    metadata = {}

    def start(self):
        time.sleep(5)

    def close(self):
        pass


def test_astra_bridge_failure_is_bounded_no_fake_depth():
    for factory in (FailedBridge, HungBridge):
        a = AstraOpenNI("unused", backend_factory=factory, open_timeout_s=0.15)
        start = time.monotonic()
        with pytest.raises(UnavailableDepth):
            a.start()
        assert time.monotonic() - start < 2 and a.process is None
        assert not a.snapshot()["available"]
        a.stop()
    events = list(DepthCapture(UnavailableSource(), operational_origin=Origin.LIVE).events())
    assert len(events) == 1 and events[0].frame is None


def test_no_synthetic_depth_in_live_capture():
    s = SyntheticSource(caps(), [(np.ones((16, 16), np.uint16) * 1000, 0, None)])
    e = list(DepthCapture(s, operational_origin=Origin.LIVE).events())
    assert e[0].frame is None and "origin mismatch" in e[0].reasons[0]


def test_known_distance_reference_and_failed_candidate():
    r = known_distance_report(
        [1, 1.01, 2, 2.01, 3, 3.01],
        [1, 1, 2, 2, 3, 3],
        reference_kind="analytic_synthetic_fixture",
        provenance="test geometry",
    )
    assert r["candidate_pass"] and not r["hardware_verified"]
    r = known_distance_report(
        [2, 2, 4, 4, 6, 6],
        [1, 1, 2, 2, 3, 3],
        reference_kind="analytic_synthetic_fixture",
        provenance="wrong scale",
    )
    assert not r["candidate_pass"]
    with pytest.raises(ValueError):
        known_distance_report([1], [1], reference_kind="model_prediction", provenance="not labels")


def test_sync_epoch_reset_expired_mapping_and_output_order():
    a, b = pair(t=0), pair(t=0.01)
    s = Synchronizer()
    s.add_rgb(a.rgb)
    s.add_depth(replace(a.depth, sensor_s=0.002))
    s.add_rgb(b.rgb)
    s.add_depth(b.depth)
    assert s.pop(0.01).measurement_s == 0.01
    assert s.pop(0.01) is None  # cannot emit older matched depth afterwards
    s.add_depth(replace(pair(t=0.02).depth, epoch=2))
    assert not s.rgb and s.snapshot()["counts"]["unpaired_rgb_reset"] == 1
    m = ClockMap("other", "fixture_clock", -1, 0, 0.001, "trigger", Origin.SYNTHETIC)
    s = Synchronizer(m)
    p = pair(t=0.01)
    s.add_rgb(p.rgb)
    s.add_depth(replace(p.depth, source=replace(caps(), sensor_clock="other"), sensor_s=1.01))
    assert s.pop(0.01).quality == "approximate"


def test_frame_fractional_mask_and_invalid_float():
    raw = np.ones((16, 16), np.float32)
    raw[0, :4] = (np.nan, np.inf, -1, 0)
    f = pair(raw, cap=caps(Encoding.METERS, 1)).depth
    assert np.isnan(f.meters()[0, :4]).all()
    mask = np.full((16, 16), 0.75, np.float32)
    mask[0] = 0.25
    assert np.isnan(replace(f, validity=mask).meters()[0]).all()


def test_recorded_raw_fixture_and_lifecycle():
    from pathlib import Path

    from echotouch.rgbd.sources import RecordedSource

    s = RecordedSource(Path("fixtures/phase11/analytic-mm-v1.json"), clock=lambda: 0)
    s.initialize()
    assert s.active.origin == Origin.SYNTHETIC
    s.start()
    assert s.read().meters()[1, 1] == pytest.approx(1)
    s.stop()
    with pytest.raises(UnavailableDepth):
        s.read()
    capture = DepthCapture(s, operational_origin=Origin.LIVE)
    assert list(capture.events())[0].frame is None


def test_calibration_roundtrip_candidate_fit_and_held_out_residual(tmp_path):
    import cv2

    from echotouch.rgbd.calibration import (
        alignment_report,
        checkerboard_candidate,
        checkerboard_corners,
        stereo_candidate,
    )

    c = calibration()
    c.save(tmp_path / "cal.json")
    assert Calibration.load(tmp_path / "cal.json").digest() == c.digest()
    assert checkerboard_corners(np.zeros((200, 200), np.uint8), 6, 5, 0.03) is None
    objects = np.zeros((30, 3), np.float32)
    objects[:, :2] = np.mgrid[0:6, 0:5].T.reshape(-1, 2) * 0.03
    i = Intrinsics(CameraModel(640, 480, 500, 500, 319.5, 239.5, "analytic-v1"))
    obj, dep, rgb = [], [], []
    for n in range(12):
        rv = np.array([n * 0.02 - 0.1, n * 0.01, 0.02])
        tv = np.array([-0.1 + n * 0.005, -0.08, 0.7 + n * 0.025])
        dp, _ = cv2.projectPoints(objects, rv, tv, i.matrix(), i.distortion())
        rp, _ = cv2.projectPoints(objects, rv, tv + [0.03, 0, 0], i.matrix(), i.distortion())
        obj.append(objects.copy())
        dep.append(dp)
        rgb.append(rp)
    candidate = checkerboard_candidate(
        obj, dep, (640, 480), origin=Origin.SYNTHETIC, provenance="analytic board projections"
    )
    assert candidate["candidate_pass"] and not candidate["hardware_verified"]
    stereo = stereo_candidate(
        obj,
        dep,
        rgb,
        i,
        i,
        origin=Origin.SYNTHETIC,
        provenance="analytic board",
        timing_evidence="same fixture exposure",
    )
    assert stereo["translation_m"][0] == pytest.approx(0.03, abs=1e-5)
    assert stereo["candidate_pass"] and stereo["held_out_validation_required"]
    uv = np.arange(12).reshape(6, 2)
    assert alignment_report(uv, uv, split="held_out", provenance="analytic")["candidate_pass"]
    assert not alignment_report(uv, uv + 3, split="held_out", provenance="analytic")[
        "candidate_pass"
    ]
    with pytest.raises(ValueError):
        alignment_report(uv, uv, split="training", provenance="fit is not validation")


def test_brown_distortion_roundtrip_and_mount_validity():
    from echotouch.rgbd.calibration import align_depth

    c = calibration(alignment="extrinsic")
    i = replace(
        c.depth, distortion_model="brown_conrady", coefficients=(0.1, -0.02, 0.001, 0.001, 0)
    )
    c = replace(c, rgb=i, depth=i)
    z = align_depth(pair(), c)
    assert np.isfinite(z).all() and np.allclose(z, 1)
    assert "calibration_outside_validity_dates" in c.check(
        pair(), MountState(), datetime(2040, 1, 1, tzinfo=UTC)
    )


def test_temporal_explicit_ttc_and_no_motion_after_gap_or_source_change():
    f = DistanceFilter()
    d = Detection((2, 2, 14, 14), "obstacle", 0.9)
    for n in range(6):
        t = n * 0.1
        a = associate(
            pair(np.full((16, 16), 2000 - n * 50, np.uint16), t), d, calibration(), utc=NOW
        )
        state = f.update(
            a,
            t,
            binding="one",
            motion="stationary_verified",
            same_ray_verified=True,
            constant_velocity_verified=True,
        )
    assert state.ttc_s is not None and state.ttc_s > 0
    a = replace(a, timestamp_s=1)
    assert f.update(a, 1, binding="two", motion="stationary_verified").radial_velocity_m_s is None
    assert f.update(replace(a, timestamp_s=1.1), 2, binding="two").distance_m is None


def test_no_cross_dropout_fusion_velocity_or_dataset_declared_hazards():
    d = Detection((2, 2, 14, 14), "obstacle", 0.9)
    f = Fusion(calibration())
    f.process(pair(t=0), (d,), now_host_s=0, utc=NOW)
    f.process(None, (), now_host_s=0.1, utc=NOW)
    r = f.process(pair(t=0.2), (d,), now_host_s=0.2, utc=NOW)
    assert r.evidence.candidates[0].track.persistence_s == 0
    recorded = pair(cap=caps(origin=Origin.RECORDED))
    c = calibration(origin=Origin.RECORDED, qualification="dataset_declared")
    r = Fusion(c).process(recorded, (d,), now_host_s=0, utc=NOW)
    assert r.fallback == Fallback.RECORDED_RGBD
    assert not r.evidence.candidates and not r.physical_guidance


class StreamingBridge:
    metadata = {
        "pixel_format": 101,
        "width": 640,
        "height": 480,
        "usb_vid": 0x2BC5,
        "usb_pid": 0x0403,
    }

    def start(self):
        pass

    def read(self):
        return Sample(
            np.full((480, 640), 10000, np.uint16),
            time.monotonic(),
            1,
            1.0,
            units_m=0.0001,
            clock_domain="openni_device_microseconds",
        )

    def close(self):
        pass


class ReadFailedBridge(StreamingBridge):
    def read(self):
        raise ConnectionError("simulated USB disconnect")


class ReadHungBridge(StreamingBridge):
    def read(self):
        time.sleep(5)


def test_negotiated_astra_units_and_read_disconnect_deadline():
    a = AstraOpenNI("unused", backend_factory=StreamingBridge, open_timeout_s=3)
    with a:
        f = a.read()
        assert f.meters()[1, 1] == pytest.approx(1)
        assert f.source.origin == Origin.LIVE and not f.source.live_depth_verified
    assert a.process is None
    for factory in (ReadFailedBridge, ReadHungBridge):
        a = AstraOpenNI("unused", backend_factory=factory, open_timeout_s=3, read_timeout_s=0.1)
        a.start()
        start = time.monotonic()
        with pytest.raises(UnavailableDepth):
            a.read()
        assert time.monotonic() - start < 2 and a.process is None
    a = AstraOpenNI("unused", backend_factory=FailedBridge, open_timeout_s=3)
    with pytest.raises(UnavailableDepth, match="simulated legacy OpenNI USB timeout"):
        a.start()


def test_raw_fixture_rejects_overflow_and_fractional_depth(tmp_path):
    import json
    from pathlib import Path

    from echotouch.rgbd.sources import RecordedSource

    fixture = json.loads(Path("fixtures/phase11/analytic-mm-v1.json").read_text())
    for value in (-1, 65536, 0.5):
        fixture["frames"][0]["raw"][0][0] = value
        path = tmp_path / f"bad-{value}.json"
        path.write_text(json.dumps(fixture))
        source = RecordedSource(path)
        source.initialize()
        source.start()
        with pytest.raises(ValueError, match="out of bounds"):
            source.read()
        source.stop()
