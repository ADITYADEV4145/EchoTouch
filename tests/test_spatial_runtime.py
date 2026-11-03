"""Integrated geometry→scene→all schedulers→virtual motors on controlled fixtures."""

import numpy as np

from echotouch.input import Frame
from echotouch.spatial_runtime import SpatialRuntime
from echotouch.vision.contracts import CameraModel, Detection


def frame(time=0, depth=1):
    return Frame(
        time, np.zeros((24, 80, 3), np.uint8), np.full((24, 80), float(depth)), np.ones((24, 80))
    )


def test_detector_independent_surfaces_reach_all_schedulers_and_motors():
    runtime = SpatialRuntime(CameraModel(80, 24, 40, 40, 40, 12, "fixture"))
    row = runtime.step(frame(), (), source_ok=True)
    assert not row["detections"]
    assert len(row["snapshot"]["tracks"]) == 4
    assert row["guidance"]["state"] == "unavailable"
    for system in row["systems"].values():
        assert system["scheduler"]["cues"]
        assert any(system["motors"])


def test_failure_suppresses_proximity_and_signals_unavailability():
    runtime = SpatialRuntime(CameraModel(80, 24, 40, 40, 40, 12, "fixture"))
    runtime.step(frame(), (Detection((36, 4, 44, 20), "person", 0.9),), source_ok=True)
    row = runtime.step(frame(0.2, np.nan), (), source_ok=True)
    assert not row["snapshot"]["tracks"]
    for system in row["systems"].values():
        assert not system["scheduler"]["cues"]
        assert system["scheduler"]["health"] == "sensor_unknown"
        assert system["transport"][0]["pattern"] == "perception_unavailable"


def test_vehicle_label_mapping_and_unverified_source_proximity_suppression():
    runtime = SpatialRuntime(CameraModel(80, 24, 40, 40, 40, 12, "fixture"))
    row = runtime.step(frame(), (Detection((36, 4, 44, 20), "car", 0.9),), source_ok=None)
    assert row["scene"]["objects"][0]["category"] == "car"
    assert row["snapshot"]["tracks"][0]["category"] == "vehicle"
    for system in row["systems"].values():
        assert system["transport"][0]["pattern"] == "perception_unavailable"
        assert all(t["reason"] != "emitted" for t in system["transport"] if "cue" in t)


def test_explicit_failure_cancels_stale_output_and_invalidates_motion_history():
    runtime = SpatialRuntime(CameraModel(80, 24, 40, 40, 40, 12, "fixture"))
    runtime.step(frame(), (), source_ok=True)
    failure = runtime.fail(0.05, "detector_error")
    assert failure["state"] == "unavailable"
    assert not runtime.builder.memory and not runtime.perception.tracker.states
    for key, system in failure["systems"].items():
        assert system["scheduler"]["health"] == "sensor_unknown"
        assert system["transport"][0]["pattern"] == "perception_unavailable"
        assert runtime.wrists[key].state_at(0.14) == (0,) * 4
    recovered = runtime.step(frame(0.2), (), source_ok=True)
    assert all(
        s["scheduler"]["health"] == "sensor_recovered" for s in recovered["systems"].values()
    )
