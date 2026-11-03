import pytest

from echotouch.tactile import PATTERNS, Preferences, VirtualWrist, obstacle_pattern


def test_five_patterns_motor_selection_repetition_expiry():
    assert len(PATTERNS) == 5
    wrist = VirtualWrist()
    assert wrist.notify("left_obstacle", 0) == "emitted"
    assert wrist.state_at(0.01) == (0.6, 0, 0, 0)
    assert wrist.state_at(0.16) == (0, 0, 0, 0)
    wrist.notify("perception_unavailable", 1)
    assert wrist.state_at(1.01) == (0.6,) * 4
    assert wrist.state_at(1.1) == (0,) * 4
    assert wrist.state_at(1.17) == (0.6,) * 4
    assert wrist.state_at(1.25) == (0,) * 4


def test_priority_interrupt_removes_future_lower_priority_actuation():
    wrist = VirtualWrist()
    wrist.notify("left_obstacle", 0)
    assert wrist.notify("perception_unavailable", 0.05) == "emitted"
    assert wrist.state_at(0.14) == (0,) * 4
    assert wrist.notify("right_obstacle", 0.15) == "active_higher_or_equal_priority"
    assert wrist.notify("perception_unavailable", 0.16) == "duplicate_pattern"


def test_common_budget_counts_health_and_resets_without_replay():
    wrist = VirtualWrist(Preferences(notifications_per_minute=1))
    wrist.notify("left_obstacle", 0)
    assert wrist.notify("perception_unavailable", 1) == "notification_budget"
    assert wrist.state_at(1) == (0,) * 4
    assert wrist.notify("perception_unavailable", 60) == "emitted"


def test_preferences_are_explicit_bounded_and_do_not_learn():
    prefs = Preferences(intensity=0.3, sensitivity=1.2, pattern_duration_scale=0.5)
    assert prefs.scheduler().threshold_m == 2.4
    wrist = VirtualWrist(prefs)
    wrist.notify("ahead_obstruction", 0)
    assert wrist.state_at(0.01) == (0, 0.3, 0.3, 0)
    assert wrist.state_at(0.08) == (0,) * 4
    for fields in (
        {"intensity": 1},
        {"sensitivity": 2},
        {"notifications_per_minute": True},
        {"schema_version": True},
    ):
        with pytest.raises(ValueError):
            Preferences(**fields)
    assert obstacle_pattern(0) == "left_obstacle"
    assert obstacle_pattern(3) == "right_obstacle"
    assert obstacle_pattern(2, True) == "approaching_event"


def test_health_budget_exhaustion_still_cancels_obstacle_pattern():
    wrist = VirtualWrist(Preferences(notifications_per_minute=1))
    wrist.notify("left_obstacle", 0)
    assert wrist.notify("perception_unavailable", 0.05) == "notification_budget"
    assert wrist.state_at(0.06) == (0,) * 4
