import math

import pytest

from echotouch.research.calibration import ReliabilityCalibrator
from echotouch.research.events import Snapshot, Track
from echotouch.research.risk import assess, collision_entry_s
from echotouch.research.scheduling import EventScheduler, SchedulerConfig


def t(key="a", distance=1.0, now=0.0, **kwargs):
    return Track(key, (0.1, distance), now, **kwargs)


def test_motion_geometry():
    assert collision_entry_s((0, 3), (0, -1), 0.5) == pytest.approx(2.5)
    assert collision_entry_s((-2, 0.3), (1, 0), 0.5) == pytest.approx(1.6)
    assert collision_entry_s((2, 1), (-1, 0), 0.5) is None
    assert collision_entry_s((0, 3), (0, 1), 0.5) is None
    assert collision_entry_s((0, 3), (0, 0), 0.5) is None
    assert collision_entry_s((0, 0.2), (0, 0), 0.5) == 0


def test_risk_terms_and_prediction_gating():
    cfg = SchedulerConfig()
    approaching = t(distance=3, velocity_m_s=(0, -1))
    retreating = t(distance=3, velocity_m_s=(0, 1))
    assert assess(approaching, "sparse", 1, cfg).score > assess(retreating, "sparse", 1, cfg).score
    assert assess(approaching, "camera_motion", 1, cfg).ttc_s is None
    assert assess(t(depth_std_m=0.7, velocity_m_s=(0, -1)), "sparse", 1, cfg).ttc_s is None
    assert not assess(t(confidence=0.1), "sparse", 1, cfg).usable
    assert assess(t(), "sparse", 1, cfg).score != assess(t(), "crowded", 8, cfg).score


def test_calibration_training_contract_and_unseen_bin():
    calibration = ReliabilityCalibrator.fit(
        [(0.9, True)] * 8 + [(0.1, False)] * 8, split="development"
    )
    assert calibration.predict(0.9) == pytest.approx(0.9)
    assert calibration.predict(0.1) == pytest.approx(0.1)
    assert calibration.predict(0.5) == 0.5
    with pytest.raises(ValueError):
        ReliabilityCalibrator.fit([(0.5, True)], split="heldout")
    with pytest.raises(ValueError):
        ReliabilityCalibrator.fit([(math.nan, True)], split="development")
    with pytest.raises(ValueError):
        calibration.predict(2)


def test_b_fixed_class_priority():
    cfg = SchedulerConfig(capacity=1)
    scheduler = EventScheduler("B", cfg)
    result = scheduler.step(
        Snapshot(
            0,
            (t("chair", category="furniture"), Track("person", (-0.1, 1.8), 0, category="person")),
        )
    )
    assert result.cues[0].track_ids == ("person",)
    assert not scheduler.step(Snapshot(0.2, (t(now=0.2),))).cues


def test_c_cooldown_and_escalation():
    scheduler = EventScheduler("C", SchedulerConfig())
    first = scheduler.step(Snapshot(0, (t(distance=1),)))
    assert first.cues
    repeated = scheduler.step(Snapshot(0.2, (t(distance=1, now=0.2),)))
    assert not repeated.cues
    assert "cooldown" in {d.reason for d in repeated.decisions}
    urgent = scheduler.step(Snapshot(0.4, (t(distance=0.4, now=0.4),)))
    assert urgent.cues[0].urgency == 2


def test_hysteresis_and_expiration_do_not_play_missing_tracks():
    scheduler = EventScheduler("C", SchedulerConfig())
    scheduler.step(Snapshot(0, (t(),)))
    result = scheduler.step(Snapshot(0.8, ()))
    assert not result.cues
    assert "a" not in scheduler.active
    assert not scheduler.step(Snapshot(1.0, (t(now=0),))).cues


def test_sensor_failure_and_recovery_shared_all_algorithms():
    for algorithm in "ABC":
        scheduler = EventScheduler(algorithm, SchedulerConfig())
        failed = scheduler.step(Snapshot(0, (t(),), sensor_ok=False))
        assert failed.health == "sensor_unknown"
        assert not failed.cues
        recovered = scheduler.step(Snapshot(1, (t(now=1),), sensor_ok=True))
        assert recovered.health == "sensor_recovered"
        assert recovered.cues


def test_low_quality_becomes_explicit_unknown():
    result = EventScheduler("C", SchedulerConfig()).step(Snapshot(0, (t(confidence=0.1),)))
    assert result.health == "sensor_unknown"
    assert not result.cues


def test_hysteresis_retains_but_does_not_create_low_score_candidate():
    cfg = SchedulerConfig(stage=1, enter_score=0.6, exit_score=0.25, cooldown_s=0.2)
    scheduler = EventScheduler("C", cfg)
    assert scheduler.step(Snapshot(0, (t(distance=0.8),))).cues
    assert scheduler.step(Snapshot(0.4, (t(distance=1.5, now=0.4),))).cues
    fresh = EventScheduler("C", cfg)
    assert not fresh.step(Snapshot(0.4, (t(distance=1.5, now=0.4),))).cues


def test_aging_prevents_equal_urgency_starvation():
    cfg = SchedulerConfig(capacity=1, disabled=("cooldown",))
    scheduler = EventScheduler("C", cfg)
    emitted = set()
    for i in range(10):
        now = i * 0.2
        tracks = (
            Track("left", (-0.7, 0.7), now),
            Track("center", (0, 0.9), now),
            Track("right", (0.7, 0.7), now),
        )
        result = scheduler.step(Snapshot(now, tracks))
        emitted.update(key for cue in result.cues for key in cue.track_ids)
    assert emitted == {"left", "center", "right"}


def test_invalid_track_fields_and_unknown_ablation():
    for kwargs in ({"confidence": 2}, {"depth_std_m": -1}, {"velocity_m_s": (math.nan, 0)}):
        with pytest.raises(ValueError):
            t(**kwargs)
    with pytest.raises(ValueError):
        SchedulerConfig(disabled=("imaginary",))
    with pytest.raises(ValueError):
        EventScheduler("D", SchedulerConfig())


def test_all_score_terms_are_bounded_and_ablated():
    cfg = SchedulerConfig(stage=1)
    track = t(distance=2, velocity_m_s=(0, -1))
    base = assess(track, "sparse", 1, cfg)
    for term in ("distance", "motion", "persistence", "class", "direction"):
        ablated = assess(track, "sparse", 1, SchedulerConfig(stage=1, disabled=(term,)))
        assert ablated.score < base.score
    assert 0 <= base.score <= 1


@pytest.mark.parametrize(
    "field,value", [("capacity", 0), ("stale_s", math.nan), ("exit_score", 0.9), ("stage", 4)]
)
def test_config_validation(field, value):
    with pytest.raises(ValueError):
        SchedulerConfig(**{field: value})
