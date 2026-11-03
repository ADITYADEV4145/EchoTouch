import pytest

from echotouch.research.events import Snapshot, Track
from echotouch.research.scheduling import EventScheduler, SchedulerConfig


def track(key="one", x=0.1, z=1.0, t=0.0, **kwargs):
    return Track(key, (x, z), t, **kwargs)


def test_a_threshold_and_zones():
    scheduler = EventScheduler("A", SchedulerConfig())
    result = scheduler.step(Snapshot(0, (track(z=2), track("far", z=2.01))))
    assert len(result.cues) == 0  # Euclidean distance includes x=0.1.
    result = scheduler.step(Snapshot(0.2, (track(x=0, z=2, t=0.2),)))
    assert result.cues[0].track_ids == ("one",)
    assert result.cues[0].sector == 2


def test_a_combines_same_zone_and_capacity():
    result = EventScheduler("A", SchedulerConfig()).step(
        Snapshot(0, (track("a"), track("b", z=1.2), track("c", x=-0.1)))
    )
    assert len(result.cues) == 2
    assert sorted(key for c in result.cues for key in c.track_ids) == ["a", "b", "c"]


def test_baseline_does_not_use_labels_or_history():
    scheduler = EventScheduler("A", SchedulerConfig())
    assert scheduler.step(Snapshot(0, (track(),))).cues
    assert scheduler.step(Snapshot(0.2, (track(t=0.2),))).cues


def test_stale_future_and_duplicate_tracks():
    scheduler = EventScheduler("A", SchedulerConfig())
    assert not scheduler.step(Snapshot(1, (track(),))).cues
    with pytest.raises(ValueError):
        Snapshot(0, (track(), track()))
    with pytest.raises(ValueError):
        Snapshot(0, (track(t=1),))


def test_time_must_increase():
    scheduler = EventScheduler("A", SchedulerConfig())
    scheduler.step(Snapshot(0, ()))
    with pytest.raises(ValueError):
        scheduler.step(Snapshot(0, ()))
