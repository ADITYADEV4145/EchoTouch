import json
from dataclasses import replace

import pytest

from echotouch.research.events import Snapshot, Track
from echotouch.research.intelligence import Candidate, EvidenceFrame, HazardEngine, Policy


def frame(now=1, tracks=None, **changes):
    if tracks is None:
        tracks = (Track("one", (0, 0.5), now, confidence=0.9),)
    return replace(
        EvidenceFrame.synthetic(Snapshot(now, tracks, "sparse", True), str(now)), **changes
    )


def delivered(row):
    return [r for r in row["delivery"] if r["state"] == "virtual_accepted"]


def test_historical_default_weights_and_policy_validation():
    p = Policy.load("configs/phase8/policy.json")
    assert dict(p.scheduler().risk_weights) == p.weights
    for change in (
        {"weights": {"distance": 1}},
        {"max_candidates": 129},
        {"notification_budget": 0},
    ):
        with pytest.raises(ValueError):
            Policy(**change)


def test_rgb_never_becomes_metric_even_if_candidate_contains_metric_track():
    engine = HazardEngine(method="threshold")
    row = engine.step(replace(frame(), geometry="unavailable", calibration_id=None))
    assert not row["intents"] and row["status"] == "abstained"
    assert row["hazards"][0]["metric_track"] is None
    assert "depth_or_metric_geometry_unavailable" in row["hazards"][0]["missing_evidence"]
    assert not row["physical_output"]


def test_persistence_repeats_and_ack_lifecycle():
    e = HazardEngine(auto_ack=False)
    for now in (1, 1.2):
        assert not delivered(e.step(frame(now)))
    row = e.step(frame(1.4))
    assert delivered(row)
    key = delivered(row)[0]["intent_id"]
    assert e.feedback(key, 1.4)["state"] == "acknowledged"
    assert e.feedback(key, 1.4)["state"] == "duplicate_or_terminal_ack"
    assert not delivered(e.step(frame(1.6)))
    json.dumps(row, allow_nan=False)


def test_repeated_identical_observation_does_not_accumulate():
    e = HazardEngine()
    original = frame()
    for now in (1, 1.1, 1.2):
        row = e.step(replace(original, timestamp_s=now, frame_id=str(now)))
        assert not delivered(row)
    assert len(next(iter(e.states.values()))["history"]) == 1


@pytest.mark.parametrize(
    "change,reason",
    [
        ({"sensor_available": False}, "sensor_unavailable"),
        ({"controller_available": False}, "controller_unavailable"),
        ({"timing_available": False}, "timing_budget_exceeded"),
        ({"shutdown": True}, "emergency_shutdown"),
    ],
)
def test_mid_hazard_failure_and_cancellation(change, reason):
    e = HazardEngine(method="threshold", auto_ack=False)
    assert delivered(e.step(frame()))
    row = e.step(frame(1.05, **change))
    assert reason in row["faults"] and not row["intents"]
    assert not any(e.wrist.state_at(1.05))
    assert not any(v["state"] == "virtual_accepted" for v in e.delivery.values())


def test_expired_ack_and_out_of_order_are_safe():
    e = HazardEngine(method="threshold", auto_ack=False)
    first = e.step(frame())
    key = delivered(first)[0]["intent_id"]
    row = e.step(frame(1.5))
    assert "output_ack_expired" in row["faults"] and not delivered(row)
    assert e.feedback(key, 1.6)["state"] == "duplicate_or_terminal_ack"
    row = e.step(frame(1.2))
    assert "out_of_order_or_duplicate_frame" in row["faults"] and not row["intents"]


def test_contradiction_camera_uncertainty_and_staleness():
    e = HazardEngine()
    for now in (1, 1.2):
        e.step(frame(now))
    row = e.step(frame(1.4, context="camera_motion"))
    assert "camera_motion_unverified" in row["hazards"][0]["missing_evidence"]
    candidate = replace(frame(1.6).candidates[0], inconsistencies=("depth_conflict",))
    row = e.step(frame(1.6, candidates=(candidate,)))
    assert "inconsistent_evidence" in row["hazards"][0]["missing_evidence"]
    stale = Candidate("one", "person", 1, 0.9, Track("one", (0, 0.5), 1))
    row = e.step(frame(2, candidates=(stale,)))
    assert "stale_or_future_observation" in row["hazards"][0]["missing_evidence"]


def test_bounds_resolution_and_duty_budget_across_resets():
    p = Policy(notification_budget=120, duty_limit_s=0.15)
    e = HazardEngine(p, "threshold")
    assert delivered(e.step(frame()))
    row = e.step(frame(1.3, epoch=2))
    assert not delivered(row) and any(r["state"] == "duty_limit_refused" for r in row["delivery"])
    row = e.step(frame(2.1, tracks=(), epoch=2))
    assert any(h["state"] == "resolved" for h in row["hazards"])
    for i in range(200):
        now = 3 + i * 0.1
        e.step(frame(now, tracks=(Track(str(i), (0, 0.5), now),)))
        assert len(e.states) <= 128 and len(e.scheduler.pending) <= 128 and len(e.delivery) <= 129
        assert all(len(s["history"]) <= 32 for s in e.states.values())


def test_comparable_methods_never_relax_missing_geometry():
    from echotouch.research.intelligence import METHODS

    for name in METHODS:
        e = HazardEngine(method=name)
        for i in range(5):
            row = e.step(frame(1 + i * 0.2, geometry="unavailable", calibration_id=None))
            assert not delivered(row) and not row["intents"]


def test_replay_determinism_excluding_wall_clock_cost():
    def run():
        e = HazardEngine()
        result = []
        for i in range(25):
            r = e.step(frame(1 + i * 0.2))
            r.pop("processing_ns")
            result.append(r)
        return result

    assert run() == run()


def test_input_capacity_capabilities_time_regression_and_global_gap():
    e = HazardEngine(Policy(max_candidates=1), "threshold")
    tracks = (Track("one", (0, 0.5), 1), Track("two", (0.2, 0.5), 1))
    row = e.step(frame(tracks=tracks))
    assert row["queue"]["input_overflow"] == 1 and row["input_refusals"][0]["track_id"] == "two"
    row = e.step(frame(1.1, epoch=2))
    assert not delivered(row)
    row = e.step(frame(1.4, controller_capabilities=()))
    assert "controller_capabilities_missing" in row["faults"]
    fresh = HazardEngine(method="threshold")
    fresh.step(frame(1.1))
    older = Candidate("one", "person", 1.05, 0.9, Track("one", (0, 0.5), 1.05))
    row = fresh.step(frame(1.2, candidates=(older,)))
    assert "track_time_regressed" in row["hazards"][0]["missing_evidence"]
    assert next(iter(fresh.states.values()))["observed_s"] == 1.1


def test_same_urgency_aging_uses_existing_scheduler_not_a_replacement():
    from echotouch.research.scheduling import EventScheduler, SchedulerConfig

    s = EventScheduler(
        "C",
        SchedulerConfig(
            capacity=1,
            min_gap_s=0.1,
            cooldown_s=0.1,
            max_defer_s=0.2,
            stage=1,
            enter_score=0.1,
            exit_score=0.05,
        ),
    )
    outputs = []
    for i in range(5):
        now = 1 + i * 0.1
        step = s.step(
            Snapshot(
                now,
                (Track("favored", (0, 1.8), now), Track("waiting", (1.7, 1.7), now)),
                sensor_ok=True,
            )
        )
        outputs.extend(key for c in step.cues for key in c.track_ids)
    assert "waiting" in outputs


def test_future_observation_and_recovery_do_not_count_invalid_evidence():
    e = HazardEngine()
    bad = Candidate("one", "person", 2, 0.9, Track("one", (0, 0.5), 2))
    r = e.step(frame(1, candidates=(bad,)))
    assert "stale_or_future_observation" in r["hazards"][0]["missing_evidence"]
    assert not e.states
    e.step(frame(1.1, sensor_available=False))
    assert not e.states
    assert not delivered(e.step(frame(1.2)))
    assert len(next(iter(e.states.values()))["history"]) == 1


def test_virtual_intent_cannot_claim_physical_output():
    from echotouch.research.intelligence import HapticIntent

    with pytest.raises(ValueError):
        HapticIntent(
            "x",
            ("h",),
            "spatial",
            "urgent",
            "left",
            "left_obstacle",
            2,
            0.15,
            1,
            1.4,
            1.4,
            physical_output=True,
        )


def test_live_pipeline_embeds_rgb_abstention_without_changing_abc():
    from types import SimpleNamespace

    import numpy as np

    from echotouch.live import LivePipeline
    from echotouch.sensors.orbbec import Observation, Sample
    from echotouch.vision.contracts import Detection

    detector = SimpleNamespace(detect=lambda rgb: (Detection((2, 2, 10, 10), "person", 0.9),))
    pipe = LivePipeline(detector)
    for i in range(5):
        obs = Observation(
            Sample(np.zeros((16, 16, 3), np.uint8), 1 + i * 0.2, i, None),
            None,
            1,
            "rgb_only_depth_unavailable",
            "unavailable",
            0,
            "recorded_rgb",
        )
        row = pipe.process(obs)
        assert set(row["systems"]) == set("ABC")
        assert row["hazard_intelligence"]["status"] == "abstained"
        assert "depth_unavailable" in row["hazard_intelligence"]["abstention_reasons"]
        assert not row["hazard_intelligence"]["intents"] and not row["physical_output"]


def test_multiple_simultaneous_hazards_and_conflicts_are_observable():
    e = HazardEngine(method="threshold")
    tracks = tuple(Track(str(i), (x, 0.5), 1) for i, x in enumerate((-0.8, -0.1, 0.1, 0.8)))
    row = e.step(frame(tracks=tracks))
    assert len(delivered(row)) <= 1 and len(row["intents"]) <= 2
    assert any(r["state"] == "same_tick_arbitration" for r in row["delivery"])
    assert any(d["reason"] == "capacity" for d in row["scheduler"]["decisions"])
    assert max(row["duty"]["reserved_per_motor_s"]) <= 0.5


def test_negative_feedback_cancels_virtual_pattern_immediately():
    e = HazardEngine(method="threshold", auto_ack=False)
    row = e.step(frame())
    assert any(e.wrist.state_at(1.01))
    result = e.feedback(delivered(row)[0]["intent_id"], 1.01, False)
    assert result["state"] == "controller_rejected"
    assert not any(e.wrist.state_at(1.01))
    with pytest.raises(ValueError):
        e.feedback("x", 1.02, "false")


def test_source_bound_ids_change_without_resetting_burden_or_duty():
    e = HazardEngine(method="threshold", auto_ack=False)
    one = e.step(frame(frame_id="same", source="recording-one"))
    two = e.step(frame(1.3, frame_id="same", source="recording-two"))
    assert delivered(one) and delivered(two)
    assert delivered(one)[0]["intent_id"] != delivered(two)[0]["intent_id"]
    assert len(e.wrist.notifications) == 2
    assert max(two["duty"]["reserved_per_motor_s"]) == pytest.approx(0.3)
    assert any(h["state"] == "cancelled" for h in two["hazards"])


def test_short_half_life_confidence_summary_does_not_divide_by_underflow():
    e = HazardEngine(Policy(evidence_half_life_s=1e-10))
    c = Candidate("one", "person", 1, 0.9, Track("one", (0, 0.5), 1))
    r = e.step(frame(1.1, candidates=(c,)))
    assert r["hazards"][0]["evidence_confidence_decayed_heuristic"] == 0
    assert not delivered(r)


def test_gate_only_ablation_keeps_the_same_scoring_and_camera_policy():
    gated = HazardEngine(method="risk_gated")
    ungated = HazardEngine(method="risk_same_score_no_gate")
    assert gated.scheduler.config == ungated.scheduler.config
    for now in (1, 1.2, 1.4):
        tracks = (Track("one", (0, 0.5), now, depth_std_m=0.5),)
        a = gated.step(frame(now, tracks=tracks))
        b = ungated.step(frame(now, tracks=tracks))
        assert a["hazards"][0]["risk"] == b["hazards"][0]["risk"]
    assert not delivered(a) and delivered(b)
    c = ungated.step(frame(1.6, context="camera_motion"))
    assert "camera_motion_unverified" in c["hazards"][0]["missing_evidence"]
