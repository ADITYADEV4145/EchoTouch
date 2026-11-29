"""Research evaluation invariants; all annotations here are analytic test fixtures."""

import json

import pytest

from echotouch.research.events import Cue
from echotouch.research.scenarios import Hazard
from phase18.analysis import (
    deadline_sensitivity,
    episode_rates,
    paired_blocks,
    probability_diagnostics,
)
from phase18.annotations import agreement, validate_pack, validate_split_records


def pack(annotator="a", hazard=True):
    label = dict(
        label_id="label1",
        object_id="actor",
        category="obstacle",
        first_frame=0,
        last_frame=1,
        onset_s=0.0,
        resolution_s=2.0,
        hazard=hazard,
        observable_s=0.0 if hazard else None,
        deadline_s=0.8 if hazard else None,
        sector=1,
        provenance="independent fixture review",
    )
    return {
        "schema": 1,
        "annotations": {
            "schema": 1,
            "recording_id": "recording",
            "recording_sha256": "a" * 64,
            "session_id": "session",
            "split": "development",
            "annotator": annotator,
            "label_origin": "manual_independent",
            "provenance": "analytic test only",
            "frame_times_s": [0.0, 1.0],
            "duration_s": 2.0,
            "coverage": "complete",
            "labels": [label],
        },
        "facts": [
            {
                "unit_id": "unit1",
                "label_id": "label1",
                "visible_object": True,
                "physical_obstacle": True,
                "truth_authority": "human_annotation",
                "independent_reference": None,
                "scene_difficulty": "simple",
                "obstacle_motion": "stationary",
                "measurement_available": False,
                "hazard_certainty": "agreed",
            }
        ],
        "model_evidence_used_as_truth": False,
    }


def test_pack_rejects_model_truth_and_missing_obstacle():
    p = pack()
    validate_pack(p)
    p["facts"][0]["truth_authority"] = "model_inference"
    with pytest.raises(ValueError):
        validate_pack(p)
    p = pack()
    p["facts"][0]["physical_obstacle"] = False
    with pytest.raises(ValueError):
        validate_pack(p)


def test_instrument_truth_needs_traceable_reference():
    p = pack()
    p["facts"][0]["truth_authority"] = "instrumented_reference"
    with pytest.raises(ValueError):
        validate_pack(p)
    p["facts"][0]["independent_reference"] = {
        "instrument_id": "fixture-meter",
        "evidence_sha256": "b" * 64,
        "uncertainty_m": 0.01,
    }
    validate_pack(p)


def test_agreement_is_not_truth_and_degenerate_kappa():
    a, b = pack(), pack("b")
    r = agreement(a, b)
    assert r["hazard"]["agreement"] == 1 and r["hazard"]["kappa"] is None
    assert not r["ground_truth_validated"]
    b = pack("b", False)
    r = agreement(a, b)
    assert r["hazard"]["agreement"] == 0
    with pytest.raises(ValueError):
        agreement(a, a)


def test_split_group_and_source_hash_leakage():
    a = {"id": "a", "source_sha256": "a" * 64, "split": "development", "groups": ["session1"]}
    b = {"id": "b", "source_sha256": "b" * 64, "split": "heldout", "groups": ["session1"]}
    with pytest.raises(ValueError):
        validate_split_records([a, b])
    b["groups"] = ["session2"]
    validate_split_records([a, b])
    b["source_sha256"] = a["source_sha256"]
    with pytest.raises(ValueError):
        validate_split_records([a, b])


def test_rates_partition_and_zero_hazards():
    r = episode_rates(
        {"hazards": 10, "missed": 2, "late": 3, "false_cues": 4, "cues": 8, "true_cues": 4}, 2
    )
    assert r["timely_rate"] == 0.5 and r["failure_rate"] == 0.5 and r["false_cues_per_min"] == 2
    assert (
        episode_rates({"hazards": 0, "missed": 0, "late": 0, "cues": 0, "false_cues": 0}, 1)[
            "missed_rate"
        ]
        is None
    )
    with pytest.raises(ValueError):
        episode_rates({"hazards": 1, "missed": 1, "late": 1, "cues": 0, "false_cues": 0}, 1)


def test_paired_blocks_not_frames_and_missing_partner_refused():
    rows = [dict(seed=i, method=m, value=v) for i in range(4) for m, v in [("a", i), ("b", i + 1)]]
    r = paired_blocks(rows, "a", "b", "value", seed=1, replicates=200)
    assert r["blocks"] == 4 and r["mean_difference"] == -1 and r["interval_95"] == [-1, -1]
    with pytest.raises(ValueError):
        paired_blocks(rows[:-1], "a", "b", "value", seed=1, replicates=200)


def test_probability_metrics_refuse_heuristic_and_out_of_range():
    rows = [(0.2, False), (0.8, True)]
    with pytest.raises(ValueError):
        probability_diagnostics(rows, kind="heuristic_risk")
    r = probability_diagnostics(rows, kind="estimated_measurement_correctness")
    assert r["brier"] == pytest.approx(0.04)
    with pytest.raises(ValueError):
        probability_diagnostics([(1.2, True)], kind="estimated_measurement_correctness")


def test_deadline_sensitivity_uses_fixed_cues_not_policy():
    h = Hazard("h", "actor", 0, 2, 0.8, ((0, 1),))
    c = Cue(0.6, 1, ("actor",), 0.9, 1, 0.15)
    r = deadline_sensitivity((c,), (h,), 2)
    assert r["0.4"]["late"] == 1 and r["0.8"]["late"] == 0 and r["1.2"]["timely"] == 1


def test_reviews_bind_entire_facts_and_reject_self_or_duplicate(tmp_path):
    import json

    from echotouch.runtime.config import reference_sha
    from phase18.annotations import reviewed

    p = tmp_path / "pack.json"
    p.write_text(json.dumps(pack()))
    reviews = []
    for name in ("b", "c"):
        q = tmp_path / f"{name}.json"
        q.write_text(
            json.dumps(
                {
                    "schema": 1,
                    "annotation_sha256": reference_sha(p),
                    "reviewer": name,
                    "decision": "accept",
                    "rationale": "fixture contract test",
                }
            )
        )
        reviews.append(q)
    reviewed(p, reviews)
    with pytest.raises(ValueError):
        reviewed(p, [reviews[0], reviews[0]])
    p.write_text(json.dumps(pack("changed_author")))
    with pytest.raises(ValueError):
        reviewed(p, reviews)


def test_unknown_hazard_certainty_blocks_evaluation():
    p = pack()
    p["facts"][0]["hazard_certainty"] = "unknown"
    validate_pack(p)
    with pytest.raises(ValueError):
        validate_pack(p, for_evaluation=True)


def test_unseen_bins_abstain_instead_of_raw_probability():
    from echotouch.research.scenarios import Sequence
    from phase18.calibration import diagnostics

    train = Sequence("train", "sparse", "development", 1, (), (), ((0.9, True),))
    test = Sequence("test", "sparse", "heldout", 2, (), (), ((0.3, False), (0.9, True)))
    result, _ = diagnostics({"train": train, "test": test})
    assert result["heldout"]["all"]["coverage"] == 0.5 and result["heldout"]["all"]["n"] == 1
    with pytest.raises(ValueError):
        diagnostics({"test": test})


def test_detailed_runner_preserves_logical_default_and_has_failure_evidence(tmp_path):
    from phase12.common import save
    from phase12.compare import compare
    from phase12.evaluate import run
    from phase18.summarize import summarize

    c = {
        "schema": 1,
        "methods": ["threshold", "fixed", "risk_fixed", "risk_gated", "risk_same_score_no_gate"],
        "development_seeds": [77100],
        "validation_seeds": [77200],
        "heldout_seeds": [77300, 77301],
        "bootstrap_seed": 1,
        "bootstrap_replicates": 100,
        "notification_budget": 4,
        "reference": "configs/phase8/policy.json",
    }
    a, b = tmp_path / "plain", tmp_path / "detail"
    run(c, a)
    run(c, b, a / "sequences.jsonl.gz", detailed=True)
    assert compare(a, b)["status"] == "PASS"
    save(b / "protocol.json", {"protocol_sha256": "0" * 64})
    result = summarize(b, tmp_path / "analysis")
    assert result["heldout_seed_blocks"] == 2 and result["failure_cases_all_splits"] > 0
    assert (tmp_path / "analysis/failure_cases.jsonl.gz").exists()
    assert json.loads((tmp_path / "analysis/case_study.json").read_text())["outcome"] == "missed"
    from phase18.figures import figures
    from phase18.report import report

    figures(b, tmp_path / "analysis", tmp_path / "figures")
    report(b, tmp_path / "analysis", tmp_path / "report")
    assert (tmp_path / "figures/comparison.pdf").exists()
    assert (tmp_path / "report/results_table.tex").exists()
    from phase18.secondary import secondary

    secondary(b, tmp_path / "secondary")
    assert (tmp_path / "secondary/sensor_recovery.csv").exists()


def test_absent_recorded_data_gets_no_synthetic_accuracy(tmp_path, monkeypatch):
    import json
    import sys

    from phase18.run import main

    out = tmp_path / "blocked"
    monkeypatch.setattr(
        sys, "argv", ["phase18.run", "--stratum", "real_cane", "--output", str(out)]
    )
    main()
    r = json.loads((out / "BLOCKED.json").read_text())
    assert r["real_hazard_metrics"] is None and not r["model_predictions_used_as_truth"]


def test_agreement_rejects_same_unit_different_object():
    a, b = pack(), pack("b")
    b["annotations"]["labels"][0]["object_id"] = "different_actor"
    with pytest.raises(ValueError):
        agreement(a, b)


def test_empty_probability_metrics_and_undefined_block_rates():
    r = probability_diagnostics([], kind="estimated_measurement_correctness")
    assert r["n"] == 0 and r["brier"] is None and r["ece"] is None
    rows = [dict(seed=1, method=m, value=None) for m in ("a", "b")]
    r = paired_blocks(rows, "a", "b", "value", seed=1, replicates=100)
    assert r["blocks"] == 0 and r["mean_difference"] is None and r["interval_95"] is None


def test_partial_annotation_cannot_be_reviewed_as_complete():
    p = pack()
    p["annotations"]["coverage"] = "partial"
    with pytest.raises(ValueError):
        validate_pack(p, for_evaluation=True)


def test_legacy_health_edges_are_not_persistent_state_counts():
    from phase18.secondary import unavailable_states

    events = ["sensor_unknown", None, None, "sensor_recovered", None]
    rows = [
        {"detail": {"legacy": {"health": e}}, "unavailable": e == "sensor_unknown"} for e in events
    ]
    assert unavailable_states(rows, legacy=True) == [True, True, True, False, False]
    assert unavailable_states(rows) == [True, False, False, False, False]
