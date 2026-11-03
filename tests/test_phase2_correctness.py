"""Regressions for audit findings; all inputs are software fixtures."""

import json
from dataclasses import asdict

import numpy as np
import pytest

from echotouch.config import Config
from echotouch.input import Frame
from echotouch.perception import observe
from echotouch.research.events import Snapshot, Track
from echotouch.research.io import read_events
from echotouch.research.risk import assess
from echotouch.research.scheduling import EventScheduler, SchedulerConfig


@pytest.mark.parametrize("flag", ["false", "true", 0, 1, None, [], {}])
def test_motion_flag_requires_boolean_direct_and_replay(flag, tmp_path):
    with pytest.raises(ValueError, match="motion_reliable"):
        Track("a", (0, 3), 0, velocity_m_s=(0, -1), motion_reliable=flag)
    row = asdict(Snapshot(0, (Track("a", (0, 3), 0),)))
    row["tracks"][0]["motion_reliable"] = flag
    path = tmp_path / "events.jsonl"
    path.write_text(json.dumps({"schema_version": 1, **row}))
    with pytest.raises(ValueError, match="motion_reliable"):
        tuple(read_events(path))


def test_explicit_false_disables_collision_prediction():
    track = Track("a", (0, 3), 0, velocity_m_s=(0, -1), motion_reliable=False)
    assert assess(track, "sparse", 1, SchedulerConfig()).ttc_s is None


@pytest.mark.parametrize("field,value", [("track_id", 1), ("category", 1)])
def test_track_string_contract(field, value):
    fields = {"track_id": "a", "position_m": (0, 1), "observed_s": 0, field: value}
    with pytest.raises(ValueError):
        Track(**fields)


def test_empty_or_good_detections_do_not_assert_source_recovery():
    scheduler = EventScheduler("C", SchedulerConfig())
    low = Track("a", (0, 1), 0, confidence=0.1)
    assert scheduler.step(Snapshot(0, (low,))).health == "sensor_unknown"
    assert scheduler.step(Snapshot(0.2, ())).health is None
    good = Track("a", (0, 1), 0.4)
    assert scheduler.step(Snapshot(0.4, (good,))).health is None
    assert not scheduler.previous_health
    assert scheduler.step(Snapshot(0.6, (), sensor_ok=True)).health == "sensor_recovered"
    assert scheduler.previous_health


@pytest.mark.parametrize("algorithm", list("ABC"))
def test_explicit_failure_latches_until_validated_recovery(algorithm):
    scheduler = EventScheduler(algorithm, SchedulerConfig())
    assert scheduler.step(Snapshot(0, (), sensor_ok=False)).health == "sensor_unknown"
    assert scheduler.step(Snapshot(0.2, ())).health is None
    assert not scheduler.previous_health
    assert scheduler.step(Snapshot(0.4, (), sensor_ok=True)).health == "sensor_recovered"
    assert scheduler.step(Snapshot(0.6, (), sensor_ok=True)).health is None


def depth_frame():
    return Frame(0, np.zeros((12, 16, 3), np.uint8), np.full((12, 16), 3.0), np.ones((12, 16)))


@pytest.mark.parametrize("row,col", [(0, 0), (5, 1), (11, 3)])
def test_isolated_near_depth_cannot_trigger_threshold(row, col):
    frame = depth_frame()
    frame.depth_m[row, col] = 0.05
    assert observe(frame, Config())[0].distance_m == pytest.approx(3)


def test_spatially_supported_thin_obstacle_survives():
    frame = depth_frame()
    frame.depth_m[3:6, 1] = 0.4
    assert observe(frame, Config())[0].distance_m == pytest.approx(0.4)


def test_unsupported_or_low_confidence_depth_remains_unknown():
    frame = depth_frame()
    frame.depth_m[:] = np.nan
    frame.depth_m[3:6, 1] = 0.4
    assert observe(frame, Config(min_valid_fraction=0.01))[0].distance_m == pytest.approx(0.4)
    frame.confidence[3:6, 1] = 0
    assert observe(frame, Config(min_valid_fraction=0.01))[0].distance_m is None


def test_disconnected_near_pixels_do_not_count_as_spatial_support():
    frame = depth_frame()
    frame.depth_m[[0, 5, 11], 1] = 0.05
    assert observe(frame, Config())[0].distance_m == pytest.approx(3)
