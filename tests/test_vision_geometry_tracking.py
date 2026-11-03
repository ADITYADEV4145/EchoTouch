"""Pixel/metric/tracking contracts on synthetic fixtures, not model accuracy."""

from dataclasses import replace

import numpy as np
import pytest

from echotouch.input import Frame, load_recording, save_recording
from echotouch.research.risk import assess
from echotouch.research.scheduling import EventScheduler, SchedulerConfig
from echotouch.vision.contracts import CameraModel, CameraMotion, Detection
from echotouch.vision.depth import estimate_box
from echotouch.vision.pipeline import PerceptionPipeline


def camera():
    return CameraModel(40, 24, 40, 40, 20, 12, "fixture-calibration")


def frame(now=0, distance=3):
    return Frame(
        now, np.zeros((24, 40, 3), np.uint8), np.full((24, 40), float(distance)), np.ones((24, 40))
    )


def detection(box=(16, 4, 24, 20), category="person", score=0.9):
    return Detection(box, category, score)


def test_box_distance_uses_median_and_axial_camera_geometry():
    f = frame()
    f.depth_m[10, 20] = 0.01
    result = estimate_box(f, detection(), camera())
    assert result.status == "measured"
    assert result.position_m == pytest.approx((0, 0, 3))
    assert result.depth_std_m > 0
    side = estimate_box(f, detection((26, 4, 34, 20)), camera())
    assert side.position_m == pytest.approx((0.75, 0, 3))


def test_mixed_depth_is_ambiguous_not_confident_foreground():
    f = frame()
    f.depth_m[:12] = 1
    result = estimate_box(f, detection(), camera())
    assert result.status == "ambiguous"
    assert result.position_m is None


@pytest.mark.parametrize("depth", [0, -1, np.nan, np.inf])
def test_no_valid_depth_is_explicit_unknown(depth):
    result = estimate_box(frame(distance=depth), detection(), camera())
    assert result.position_m is None
    assert result.status == "insufficient_depth"


def test_low_confidence_and_small_roi_do_not_get_metric_tracks():
    f = frame()
    f.confidence[:] = 0
    assert estimate_box(f, detection(), camera()).position_m is None
    assert estimate_box(frame(), detection((1, 1, 2, 2)), camera()).position_m is None


@pytest.mark.parametrize("box", [(0, 0, 0, 3), (2, 0, 1, 3), (-1, 0, 3, 3), (0, 0, np.nan, 3)])
def test_invalid_detections_rejected(box):
    with pytest.raises(ValueError):
        Detection(box, "person", 0.9)


def test_camera_and_frame_must_match_and_bounds_must_be_valid():
    with pytest.raises(ValueError):
        replace(camera(), fx=0)
    with pytest.raises(ValueError):
        estimate_box(frame(), detection((0, 0, 41, 4)), camera())
    with pytest.raises(ValueError):
        estimate_box(frame(), detection(), replace(camera(), width=41))


def test_track_ids_persist_but_unknown_camera_motion_never_enables_ttc():
    pipeline = PerceptionPipeline(camera())
    ids = []
    for i in range(4):
        result = pipeline.process(frame(i * 0.1, 3 - i * 0.1), (detection(),))
        track = result.snapshot.tracks[0]
        ids.append(track.track_id)
        assert not track.motion_reliable and track.velocity_m_s is None
        assert assess(track, result.snapshot.context, 1, SchedulerConfig()).ttc_s is None
    assert len(set(ids)) == 1
    assert result.snapshot.tracks[0].persistence_s == pytest.approx(0.3)


def test_motion_requires_verified_stationarity_and_three_consistent_observations():
    pipeline = PerceptionPipeline(camera())
    rows = [
        pipeline.process(
            frame(i * 0.1, 3 - i * 0.1), (detection(),), motion=CameraMotion.STATIONARY_VERIFIED
        )
        for i in range(3)
    ]
    assert not rows[1].snapshot.tracks[0].motion_reliable
    track = rows[2].snapshot.tracks[0]
    assert track.motion_reliable and track.velocity_m_s == pytest.approx((0, -1))
    moving = pipeline.process(frame(0.3, 2.7), (detection(),), motion=CameraMotion.UNKNOWN)
    assert moving.snapshot.tracks[0].velocity_m_s is None


def test_missing_depth_or_detection_never_coasts_a_hazard():
    pipeline = PerceptionPipeline(camera())
    first = pipeline.process(frame(), (detection(),))
    missing = pipeline.process(frame(0.1, np.nan), (detection(),))
    assert not missing.snapshot.tracks
    assert missing.observations[0].status == "insufficient_depth"
    assert not pipeline.process(frame(0.2), ()).snapshot.tracks
    back = pipeline.process(frame(0.3), (detection(),))
    assert back.snapshot.tracks[0].track_id == first.snapshot.tracks[0].track_id
    assert not back.snapshot.tracks[0].motion_reliable
    later = pipeline.process(frame(1.5), (detection(),))
    assert later.snapshot.tracks[0].track_id != first.snapshot.tracks[0].track_id


def test_ambiguous_association_does_not_assert_identity_or_velocity():
    pipeline = PerceptionPipeline(camera())
    old = pipeline.process(frame(), (detection(), detection()))
    new = pipeline.process(frame(0.1), (detection(),))
    assert new.snapshot.tracks[0].track_id not in {t.track_id for t in old.snapshot.tracks}
    assert not new.snapshot.tracks[0].motion_reliable


def test_recorded_frame_geometry_to_all_schedulers(tmp_path):
    path = tmp_path / "synthetic-fixture.npz"
    save_recording(path, [frame(0, 1), frame(0.2, 0.9)])
    perception = PerceptionPipeline(camera())
    schedulers = [EventScheduler(key, SchedulerConfig()) for key in "ABC"]
    for f in load_recording(path):
        result = perception.process(f, (detection(),), source_ok=True)
        assert result.snapshot.sensor_ok is True
        for scheduler in schedulers:
            step = scheduler.step(result.snapshot)
            if f.timestamp_s == 0 or scheduler.algorithm == "A":
                assert step.cues
            else:
                assert not step.cues
                expected = "output_gap" if scheduler.algorithm == "B" else "cooldown"
                assert expected in {decision.reason for decision in step.decisions}


def test_health_requires_source_evidence_and_depth_coverage():
    pipeline = PerceptionPipeline(camera())
    assert pipeline.process(frame(), ()).snapshot.sensor_ok is None
    assert pipeline.process(frame(0.1, np.nan), (), source_ok=True).snapshot.sensor_ok is False
    assert pipeline.process(frame(0.2), (), source_ok=True).snapshot.sensor_ok is True


def test_time_reset_and_overload_fail_explicitly():
    pipeline = PerceptionPipeline(camera(), max_tracks=2)
    with pytest.raises(ValueError, match="motion"):
        pipeline.process(frame(), (), source_ok=False, motion="stationary_verified")
    with pytest.raises(ValueError, match="capacity"):
        pipeline.process(frame(), (detection(),) * 3)
    pipeline.process(frame(), (detection(),))
    with pytest.raises(ValueError, match="increas"):
        pipeline.process(frame(), (detection(),))


def test_source_failure_breaks_motion_history():
    pipeline = PerceptionPipeline(camera())
    for i in range(3):
        pipeline.process(
            frame(i * 0.1, 3 - i * 0.1),
            (detection(),),
            source_ok=True,
            motion=CameraMotion.STATIONARY_VERIFIED,
        )
    failed = pipeline.process(
        frame(0.3, 2.7), (detection(),), source_ok=False, motion=CameraMotion.STATIONARY_VERIFIED
    )
    assert not failed.snapshot.tracks
    recovered = pipeline.process(
        frame(0.4, 2.6), (detection(),), source_ok=True, motion=CameraMotion.STATIONARY_VERIFIED
    )
    assert not recovered.snapshot.tracks[0].motion_reliable
