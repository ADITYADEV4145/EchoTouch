import math

import numpy as np
import pytest

from echotouch.config import Config
from echotouch.haptics import HapticSimulator, Pulse, encode
from echotouch.input import Frame, load_recording, save_recording
from echotouch.perception import observe
from echotouch.pipeline import run
from echotouch.scheduler import ThresholdScheduler
from echotouch.synthetic import Obstacle, Scene, SyntheticSource


def frame(depth=3.0, confidence=1.0, timestamp=0.0):
    return Frame(
        timestamp,
        np.zeros((4, 8, 3), dtype=np.uint8),
        np.full((4, 8), depth, dtype=np.float32),
        np.full((4, 8), confidence, dtype=np.float32),
    )


@pytest.mark.parametrize("depth", [float("nan"), float("inf"), 0.0, -1.0])
def test_invalid_depth_is_unknown(depth):
    assert all(o.distance_m is None for o in observe(frame(depth), Config()))


def test_shape_and_confidence_validation():
    with pytest.raises(ValueError):
        Frame(0, np.zeros((2, 8, 3), dtype=np.uint8), np.ones((4, 8)), np.ones((4, 8)))
    for confidence in [-0.1, 1.1, float("nan")]:
        with pytest.raises(ValueError):
            frame(confidence=confidence)
    for timestamp in [-1, float("nan"), float("inf")]:
        with pytest.raises(ValueError):
            frame(timestamp=timestamp)


def test_low_confidence_and_coverage():
    assert observe(frame(confidence=0.1), Config())[0].distance_m is None
    f = frame()
    f.depth_m[:, :2] = np.nan
    f.depth_m[0, 0] = 0.5
    assert observe(f, Config(min_valid_fraction=0.5))[0].distance_m is None


def test_supported_depth_does_not_average_away_small_obstacle():
    f = frame()
    f.depth_m[:3, 0] = 0.4
    assert observe(f, Config())[0].distance_m == pytest.approx(0.4)


def test_threshold_boundary_and_no_implicit_cooldown():
    scheduler = ThresholdScheduler(Config())
    assert len(scheduler.schedule(observe(frame(2.0), Config()), 0)) == 4
    assert len(scheduler.schedule(observe(frame(2.0, timestamp=0.1), Config()), 0.1)) == 4
    assert scheduler.schedule(observe(frame(2.01, timestamp=0.2), Config()), 0.2) == []


def test_synthetic_reproducibility_and_truth_separation():
    scene = Scene(frames=5, noise_std_m=0.02, dropout_probability=0.2)
    a, b = list(SyntheticSource(scene)), list(SyntheticSource(scene))
    for x, y in zip(a, b, strict=True):
        np.testing.assert_array_equal(x.depth_m, y.depth_m)
    assert not hasattr(a[0], "obstacles")
    assert SyntheticSource(scene).truth(0)[0].distance_m == 3.0


def test_approach_retreat_and_multiple_obstacles():
    scene = Scene(frames=3, dt_s=1, obstacles=(Obstacle(0, 3, -0.5), Obstacle(3, 1, 0.5)))
    rows = [observe(f, Config()) for f in SyntheticSource(scene)]
    assert [r[0].distance_m for r in rows] == [3.0, 2.5, 2.0]
    assert [r[3].distance_m for r in rows] == [1.0, 1.5, 2.0]


def test_exact_integration_alert_times():
    source = SyntheticSource(Scene(frames=5, dt_s=1, obstacles=(Obstacle(0, 3, -0.5),)))
    result = run(source, Config())
    assert [(a.timestamp_s, a.sector) for a in result.alerts] == [(2, 0), (3, 0), (4, 0)]
    assert result.simulator.state_at(2.01) == (0.7, 0, 0, 0)
    assert result.simulator.state_at(2.3) == (0, 0, 0, 0)


def test_unknown_status_and_recovery():
    result = run([frame(math.nan), frame(timestamp=0.1), frame(math.nan, timestamp=0.2)], Config())
    assert len(result.alerts) == 0
    assert [s.kind for s in result.status] == [
        "sensor_unknown",
        "sensor_recovered",
        "sensor_unknown",
    ]
    assert result.simulator.state_at(0.01) == (0.25,) * 4


@pytest.mark.parametrize("times", [(0, 0), (1, 0)])
def test_pipeline_rejects_nonincreasing_time(times):
    with pytest.raises(ValueError, match="increasing"):
        run([frame(timestamp=t) for t in times], Config())


def test_recording_roundtrip(tmp_path):
    frames = list(SyntheticSource(Scene(frames=3, dropout_probability=0.3)))
    path = tmp_path / "rgbd.npz"
    save_recording(path, frames)
    loaded = list(load_recording(path))
    for a, b in zip(frames, loaded, strict=True):
        assert a.timestamp_s == b.timestamp_s
        np.testing.assert_array_equal(a.rgb, b.rgb)
        np.testing.assert_array_equal(a.depth_m, b.depth_m)
        np.testing.assert_array_equal(a.confidence, b.confidence)


def test_four_independent_motors_and_expiry():
    sim = HapticSimulator()
    for motor in range(4):
        sim.send(Pulse(motor, float(motor), 0.1, 0.5))
        assert sim.state_at(motor + 0.01)[motor] == 0.5
        assert sim.state_at(motor + 0.11) == (0, 0, 0, 0)
    with pytest.raises(ValueError):
        sim.send(Pulse(4, 0, 0.1, 0.5))
    for bad in [Pulse(0, -1, 1, 1), Pulse(0, 0, 0, 1), Pulse(0, 0, 1, 2)]:
        with pytest.raises(ValueError):
            sim.send(bad)


def test_encoding_and_overlap_are_bounded():
    alert = ThresholdScheduler(Config()).schedule(observe(frame(1), Config()), 0)[2]
    sim = HapticSimulator()
    sim.send(encode(alert, Config()))
    sim.send(Pulse(2, 0, 1, 0.9))
    assert sim.state_at(0.1) == (0, 0, 0.9, 0)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"threshold_m": -1},
        {"schema_version": 2},
        {"min_valid_fraction": 0},
        {"intensity": 2},
        {"threshold_m": math.nan},
    ],
)
def test_bad_configuration(kwargs):
    with pytest.raises(ValueError):
        Config(**kwargs)


def test_invalid_scene_parameters():
    for kwargs in [
        {"frames": 0},
        {"dt_s": 0},
        {"dropout_probability": 2},
        {"obstacles": (Obstacle(4, 1, 0),)},
    ]:
        with pytest.raises(ValueError):
            list(SyntheticSource(Scene(**kwargs)))
