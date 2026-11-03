"""Replay frozen Phase 3 inputs; trace evidence, not invented causal ground truth."""

import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path

from echotouch.research.calibration import ReliabilityCalibrator
from echotouch.research.events import Cue
from echotouch.research.metrics import evaluate, matches
from echotouch.research.risk import assess
from echotouch.research.scenarios import FAMILIES, generate
from echotouch.research.scheduling import EventScheduler, SchedulerConfig
from echotouch.tactile import Preferences, VirtualWrist, dispatch
from phase3.experiments import write_csv


def replay(sequence, budget, stage, calibrator):
    config = replace(SchedulerConfig(), stage=stage)
    scheduler = EventScheduler("C", config, calibrator)
    wrist = VirtualWrist(Preferences(notifications_per_minute=budget))
    delivered, trace = [], []
    for snap in sequence.snapshots:
        before = {
            "active": dict(scheduler.active),
            "history": dict(scheduler.history),
            "pending": dict(scheduler.pending),
            "previous_health": scheduler.previous_health,
            "last_output_s": (
                scheduler.last_output_s if math.isfinite(scheduler.last_output_s) else None
            ),
            "context": snap.context,
            "config": asdict(config),
        }
        step = scheduler.step(snap)
        messages = dispatch(
            wrist,
            step.cues,
            snap.timestamp_s,
            health_unknown=step.health == "sensor_unknown",
            camera_motion=snap.context == "camera_motion",
        )
        delivered.extend(
            Cue(**m["cue"]) for m in messages if m["reason"] == "emitted" and "cue" in m
        )
        trace.append(
            {
                "timestamp_s": snap.timestamp_s,
                "scheduler_before": before,
                "tracks": [asdict(t) for t in snap.tracks],
                "risks": {
                    t.track_id: asdict(
                        assess(t, snap.context, len(snap.tracks), config, calibrator)
                    )
                    for t in snap.tracks
                },
                "scheduler": asdict(step),
                "delivery": messages,
            }
        )
    return delivered, trace


def attribution(hazard, delivered, trace):
    hits = [c for c in delivered if matches(c, hazard)]
    first = min((c.timestamp_s for c in hits), default=None)
    evidence = [r for r in trace if hazard.start_s <= r["timestamp_s"] <= hazard.deadline_s + 1e-9]
    scheduler_reasons, delivery_reasons = Counter(), Counter()
    absent = 0
    for row in evidence:
        absent += not any(t["track_id"] == hazard.track_id for t in row["tracks"])
        scheduler_reasons.update(
            d["reason"] for d in row["scheduler"]["decisions"] if d["track_id"] == hazard.track_id
        )
        delivery_reasons.update(
            m["reason"]
            for m in row["delivery"]
            if hazard.track_id in m.get("cue", {}).get("track_ids", ())
        )
    return {
        "hazard": asdict(hazard),
        "first_match_s": first,
        "outcome": "missed"
        if first is None
        else ("late" if first > hazard.deadline_s + 1e-9 else "timely"),
        "scheduler_reasons": dict(scheduler_reasons),
        "delivery_reasons": dict(delivery_reasons),
        "absent_deadline_ticks": absent,
        "early_actor_cues": sum(
            hazard.track_id in c.track_ids and c.timestamp_s < hazard.start_s for c in delivered
        ),
        "active_actor_wrong_sector_cues": sum(
            hazard.track_id in c.track_ids
            and hazard.start_s <= c.timestamp_s < hazard.end_s
            and not matches(c, hazard)
            for c in delivered
        ),
        "deadline_trace": evidence,
        "upstream_causality": (
            "unobservable: oracle event inputs; no detector/depth/tracker execution"
        ),
        "interpretation": "observed reasons may co-occur; causal necessity not established",
    }


def run(config_path: Path, historical: Path, output: Path):
    config = json.loads(config_path.read_text())
    output.mkdir(parents=True, exist_ok=False)
    from phase4.provenance import snapshot

    snapshot(output)
    seqs = [
        generate(f, s, split)
        for split in ("development", "validation", "heldout")
        for s in config[f"{split}_seeds"]
        for f in FAMILIES
    ]
    model = ReliabilityCalibrator.fit(
        [
            sample
            for seq in seqs
            if seq.split == "development"
            and seq.family not in config["withheld_calibration_families"]
            for sample in seq.calibration_labels
        ],
        split="development",
    )
    old = {
        (r["sequence"], int(r["budget"]), r["system"]): r
        for r in csv.DictReader((historical / "metrics.csv").open())
    }
    rows, paired = [], []
    with (output / "events.jsonl").open("w") as stream:
        for seq in seqs:
            digest = hashlib.sha256(
                json.dumps([asdict(s) for s in seq.snapshots], sort_keys=True).encode()
            ).hexdigest()
            for budget in config["patterns_per_eight_second_sequence"]:
                outcomes = {}
                for name, stage, cal in [
                    ("C_stage2", 2, None),
                    ("C", 3, model),
                    ("C_raw", 3, None),
                ]:
                    delivered, trace = replay(seq, budget, stage, cal)
                    metrics = asdict(evaluate(tuple(delivered), seq.hazards, seq.duration_s))
                    previous = old[(seq.sequence_id, budget, name)]
                    assert previous["input_sha256"] == digest, "historical input mismatch"
                    for field in (
                        "missed",
                        "deadline_misses",
                        "cues",
                        "false_cues",
                        "redundant_cues",
                    ):
                        assert metrics[field] == int(previous[field]), (
                            seq.sequence_id,
                            name,
                            field,
                        )
                    rows.append(
                        {
                            "sequence": seq.sequence_id,
                            "split": seq.split,
                            "family": seq.family,
                            "budget": budget,
                            "system": name,
                            **metrics,
                        }
                    )
                    outcomes[name] = []
                    for hazard in seq.hazards:
                        event = attribution(hazard, delivered, trace)
                        outcomes[name].append(event)
                        stream.write(
                            json.dumps(
                                {
                                    "sequence": seq.sequence_id,
                                    "split": seq.split,
                                    "budget": budget,
                                    "system": name,
                                    "input_sha256": digest,
                                    **event,
                                }
                            )
                            + "\n"
                        )
                for a, b, raw in zip(
                    outcomes["C_stage2"], outcomes["C"], outcomes["C_raw"], strict=True
                ):
                    paired.append(
                        {
                            "sequence": seq.sequence_id,
                            "split": seq.split,
                            "family": seq.family,
                            "budget": budget,
                            "hazard": a["hazard"]["hazard_id"],
                            "stage2": a["outcome"],
                            "stage3": b["outcome"],
                            "stage2_first_s": a["first_match_s"],
                            "stage3_first_s": b["first_match_s"],
                            "stage3_raw": raw["outcome"],
                            "stage3_raw_first_s": raw["first_match_s"],
                        }
                    )
    write_csv(output / "metrics.csv", rows)
    write_csv(output / "paired_events.csv", paired)
    # Raw vs global calibration is a pre-existing ablation, with no new parameter fitting.
    # Selection uses validation only; never install a selected policy automatically.
    validation = {}
    for name in ("C_stage2", "C", "C_raw"):
        selected = [r for r in rows if r["split"] == "validation" and r["system"] == name]
        validation[name] = {
            k: sum(r[k] for r in selected)
            for k in ("deadline_misses", "missed", "false_cues", "cues")
        }
    choice = min(
        validation,
        key=lambda n: (
            validation[n]["deadline_misses"],
            validation[n]["missed"],
            validation[n]["false_cues"],
            n,
        ),
    )
    report = {
        "schema": 1,
        "historical_match": True,
        "matched_runs": len(rows),
        "event_rows": len(paired) * 3,
        "validation": validation,
        "validation_selected_research_policy": choice,
        "selection_objective": "lexicographic total late-or-miss, miss, false; all budgets",
        "deployment_fallback_enabled": False,
        "fallback_reason": "fixed-template evidence insufficient for a reliable shift detector",
        "limits": (
            "raw/global only; missing-depth/invalid-motion labels not independently calibrated"
        ),
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
    }
    (output / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=Path("configs/phase3_experiment_v1.json"))
    p.add_argument("--historical", type=Path, default=Path("results/phase3_synthetic_v2"))
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    run(a.config, a.historical, a.output)
