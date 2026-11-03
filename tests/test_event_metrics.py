import pytest

from echotouch.research.events import Cue
from echotouch.research.metrics import evaluate
from echotouch.research.scenarios import FAMILIES, Hazard, generate


def cue(t, ids=("a",), sector=0):
    return Cue(t, sector, ids, 1, 1)


def test_hand_calculated_event_metrics():
    hazards = (
        Hazard("h1", "a", 1, 4, 1.5),
        Hazard("h2", "b", 2, 4, 2.2),
        Hazard("h3", "c", 0, 2, 1),
    )
    result = evaluate((cue(0.2, ("x",)), cue(1.4), cue(1.8), cue(2.6, ("b",))), hazards, 4)
    assert (result.detected, result.missed, result.deadline_misses) == (2, 1, 2)
    assert (result.true_cues, result.false_cues, result.redundant_cues) == (3, 1, 1)
    assert result.precision == 0.75
    assert result.recall == pytest.approx(2 / 3)
    assert result.alerts_per_min == 60
    assert result.mean_latency_s == pytest.approx(0.5)


def test_combination_and_no_hazards_null_denominators():
    h = (Hazard("h1", "a", 0, 2, 1), Hazard("h2", "b", 0, 2, 1))
    result = evaluate((cue(0.5, ("a", "b")),), h, 2)
    assert result.detected == 2
    assert result.true_cues == 1
    assert result.recall == 1
    assert evaluate((), (), 2).recall is None
    assert evaluate((), (), 2).precision is None
    assert evaluate((), (h[0],), 2).mean_latency_s is None


def test_half_open_end_and_motor_overlap():
    result = evaluate((cue(0), cue(0.1), cue(1)), (Hazard("h", "a", 0, 1, 0.5),), 2)
    assert result.false_cues == 1
    assert result.motor_duty == pytest.approx(0.4 / 8)


def test_wrong_direction_cannot_detect_hazard():
    h = Hazard("h", "a", 0, 2, 1, ((0, 3),))
    result = evaluate((cue(0.5, sector=0),), (h,), 2)
    assert result.missed == 1
    assert result.false_cues == 1


def test_combining_new_hazard_is_not_redundant():
    hazards = (Hazard("h1", "a", 0, 2, 1), Hazard("h2", "b", 0.5, 2, 1))
    result = evaluate((cue(0.1), cue(0.6, ("a", "b"))), hazards, 2)
    assert result.redundant_cues == 0


def test_bad_intervals_and_duration():
    with pytest.raises(ValueError):
        Hazard("h", "a", 2, 1, 1)
    with pytest.raises(ValueError):
        evaluate((), (), 0)


def test_overlapping_labels_for_same_actor_are_rejected():
    with pytest.raises(ValueError, match="overlapping"):
        evaluate((), (Hazard("one", "a", 0, 2, 1), Hazard("two", "a", 1, 3, 2)), 3)


def test_direction_annotations_must_be_ordered_and_cover_onset():
    with pytest.raises(ValueError, match="onset"):
        Hazard("one", "a", 0, 2, 1, ((0.5, 1),))


def test_sequences_are_repeatable_and_runtime_has_no_truth():
    for family in FAMILIES:
        a, b = generate(family, 7, "development"), generate(family, 7, "development")
        assert a == b
        assert all(not hasattr(s, "hazards") for s in a.snapshots)
        assert all(h.end_s <= a.duration_s for h in a.hazards)
    failure = generate("sensor_failure", 7, "development")
    assert any(not s.sensor_ok for s in failure.snapshots)
    assert not generate("sparse", 7, "development").hazards
