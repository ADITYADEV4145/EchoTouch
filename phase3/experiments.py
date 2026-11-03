"""Common-budget synthetic comparisons, family shifts, ablations and error tables."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path
from time import perf_counter_ns

import numpy as np

from echotouch.research.calibration import ReliabilityCalibrator
from echotouch.research.events import Cue
from echotouch.research.metrics import evaluate
from echotouch.research.scenarios import FAMILIES, generate
from echotouch.research.scheduling import EventScheduler, SchedulerConfig
from echotouch.research.study import jsonl_gzip
from echotouch.tactile import Preferences, VirtualWrist, dispatch
from phase3.evidence import freeze_sources


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise ValueError("empty table")
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run(config_path: Path, output: Path) -> dict:
    config = json.loads(config_path.read_text())
    if config["schema_version"] != 1:
        raise ValueError("unsupported phase3 experiment")
    splits = [set(config[f"{s}_seeds"]) for s in ("development", "validation", "heldout")]
    if any(not s for s in splits) or any(splits[i] & splits[j] for i in range(3) for j in range(i)):
        raise ValueError("split seeds must be nonempty and disjoint")
    budgets = config["patterns_per_eight_second_sequence"]
    if any(type(b) is not int or not 1 <= b <= 120 for b in budgets):
        raise ValueError("invalid output budgets")
    output.mkdir(parents=True, exist_ok=False)
    frozen_source = freeze_sources(Path(__file__).resolve().parents[1], output)
    sequences = [
        generate(family, seed, split)
        for split in ("development", "validation", "heldout")
        for seed in config[f"{split}_seeds"]
        for family in FAMILIES
    ]
    with (
        jsonl_gzip(output / "inputs.jsonl.gz") as write_input,
        jsonl_gzip(output / "annotations.jsonl.gz") as write_truth,
    ):
        for sequence in sequences:
            write_input(
                {
                    "sequence": sequence.sequence_id,
                    "split": sequence.split,
                    "family": sequence.family,
                    "snapshots": [asdict(s) for s in sequence.snapshots],
                }
            )
            write_truth(
                {"sequence": sequence.sequence_id, "hazards": [asdict(h) for h in sequence.hazards]}
            )
    samples = [
        sample
        for sequence in sequences
        if sequence.split == "development"
        and sequence.family not in config["withheld_calibration_families"]
        for sample in sequence.calibration_labels
    ]
    calibrator = ReliabilityCalibrator.fit(samples, split="development")
    base = SchedulerConfig()
    variants = {
        "A": ("A", base, None),
        "B": ("B", base, None),
        "C_stage2": ("C", replace(base, stage=2), None),
        "C": ("C", base, calibrator),
        "C_raw": ("C", base, None),
        "C_no_motion": ("C", replace(base, disabled=("motion",)), calibrator),
        "C_no_confidence": ("C", replace(base, disabled=("confidence",)), calibrator),
        "C_no_context": ("C", replace(base, disabled=("context",)), calibrator),
    }
    rows, calibration = [], []
    for sequence in sequences:
        input_hash = hashlib.sha256(
            json.dumps([asdict(s) for s in sequence.snapshots], sort_keys=True).encode()
        ).hexdigest()
        for raw, correct in sequence.calibration_labels:
            calibration.append(
                {
                    "sequence": sequence.sequence_id,
                    "split": sequence.split,
                    "family": sequence.family,
                    "raw": raw,
                    "calibrated": calibrator.predict(raw),
                    "correct": int(correct),
                }
            )
        for budget in budgets:
            for name, (algorithm, cfg, model) in variants.items():
                scheduler = EventScheduler(algorithm, cfg, model)
                wrist = VirtualWrist(Preferences(notifications_per_minute=budget))
                delivered, timings, reasons = [], [], Counter()
                health_events = emitted_health = emitted_total = 0
                for snapshot in sequence.snapshots:
                    start = perf_counter_ns()
                    step = scheduler.step(snapshot)
                    messages = dispatch(
                        wrist,
                        step.cues,
                        snapshot.timestamp_s,
                        health_unknown=step.health == "sensor_unknown",
                        camera_motion=snapshot.context == "camera_motion",
                    )
                    timings.append(perf_counter_ns() - start)
                    health_events += step.health is not None
                    for message in messages:
                        reasons[message["reason"]] += 1
                        if message["reason"] != "emitted":
                            continue
                        emitted_total += 1
                        if "cue" in message:
                            delivered.append(Cue(**message["cue"]))
                        else:
                            emitted_health += 1
                metrics = asdict(evaluate(tuple(delivered), sequence.hazards, sequence.duration_s))
                metrics["logical_cue_duty_approx"] = metrics.pop("motor_duty")
                rows.append(
                    {
                        "sequence": sequence.sequence_id,
                        "split": sequence.split,
                        "family": sequence.family,
                        "system": name,
                        "budget": budget,
                        "input_sha256": input_hash,
                        **metrics,
                        "health_transitions": health_events,
                        "emitted_health": emitted_health,
                        "emitted_total": emitted_total,
                        "budget_suppressed": reasons["notification_budget"],
                        "pattern_suppressed": sum(
                            n
                            for k, n in reasons.items()
                            if k not in {"notification_budget", "emitted"}
                        ),
                        "step_median_us": float(np.median(timings) / 1000),
                        "step_p95_us": float(np.percentile(timings, 95) / 1000),
                    }
                )
    write_csv(output / "metrics.csv", rows)
    write_csv(output / "calibration.csv", calibration)
    calibration_summary = []
    for split in ("development", "validation", "heldout"):
        for family in FAMILIES:
            selected = [r for r in calibration if r["split"] == split and r["family"] == family]
            calibration_summary.append(
                {
                    "split": split,
                    "family": family,
                    "samples": len(selected),
                    "raw_brier": float(np.mean([(r["raw"] - r["correct"]) ** 2 for r in selected])),
                    "calibrated_brier": float(
                        np.mean([(r["calibrated"] - r["correct"]) ** 2 for r in selected])
                    ),
                }
            )
    write_csv(output / "calibration_by_family.csv", calibration_summary)
    summaries = []
    for budget in budgets:
        for name in variants:
            selected = [
                r
                for r in rows
                if r["split"] == "heldout" and r["budget"] == budget and r["system"] == name
            ]
            detected = sum(r["detected"] for r in selected)
            cues = sum(r["cues"] for r in selected)
            hazards = sum(r["hazards"] for r in selected)
            summaries.append(
                {
                    "budget": budget,
                    "system": name,
                    "sequences": len(selected),
                    "hazards": hazards,
                    "missed": sum(r["missed"] for r in selected),
                    "missed_or_late": sum(r["deadline_misses"] for r in selected),
                    "redundant": sum(r["redundant_cues"] for r in selected),
                    "false_alerts": sum(r["false_cues"] for r in selected),
                    "proximity_cues": cues,
                    "total_patterns": sum(r["emitted_total"] for r in selected),
                    "health_patterns": sum(r["emitted_health"] for r in selected),
                    "precision": sum(r["true_cues"] for r in selected) / cues if cues else None,
                    "recall": detected / hazards if hazards else None,
                    "conditional_latency_s": sum(
                        (r["mean_latency_s"] or 0) * r["detected"] for r in selected
                    )
                    / detected
                    if detected
                    else None,
                }
            )
    write_csv(output / "heldout_summary.csv", summaries)
    rng = np.random.default_rng(config["bootstrap_seed"])
    contrasts = []
    for budget in budgets:
        for baseline in ("A", "B", "C_stage2"):
            differences = []
            for family in FAMILIES:
                values = {
                    name: [
                        r["deadline_misses"]
                        for r in rows
                        if r["split"] == "heldout"
                        and r["budget"] == budget
                        and r["family"] == family
                        and r["system"] == name
                    ]
                    for name in ("C", baseline)
                }
                differences.append(float(np.mean(values["C"]) - np.mean(values[baseline])))
            samples = rng.choice(
                differences, size=(config["bootstrap_replicates"], len(FAMILIES))
            ).mean(axis=1)
            contrasts.append(
                {
                    "budget": budget,
                    "contrast": f"C_minus_{baseline}",
                    "mean_family_difference": float(np.mean(differences)),
                    "template_sensitivity_p025": float(np.quantile(samples, 0.025)),
                    "template_sensitivity_p975": float(np.quantile(samples, 0.975)),
                    "independence_unit": "ten fixed synthetic families; not frames or participants",
                }
            )
    write_csv(output / "template_intervals.csv", contrasts)
    from phase3.figures import figures

    figures(output, rows, summaries, calibration_summary)
    source_hash = hashlib.sha256()
    root = Path(__file__).resolve().parents[1]
    for path in sorted([*root.glob("src/**/*.py"), *root.glob("phase3/*.py")]):
        source_hash.update(str(path.relative_to(root)).encode())
        source_hash.update(path.read_bytes())
    manifest = {
        "study": config,
        "sequences": len(sequences),
        "runs": len(rows),
        "kind": "synthetic oracle event replay; not end-to-end detector evaluation",
        "source_sha256": source_hash.hexdigest(),
        "source_snapshot_digest": frozen_source,
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "lock_sha256": hashlib.sha256((root / "uv.lock").read_bytes()).hexdigest(),
        "budgets": "same pattern ceiling per 8s; includes health; actual counts differ",
        "calibrator": asdict(calibrator),
        "claims": "observation correctness is not collision probability; no learned policy D",
        "limitations": (
            "Known templates, new seeds; active-window labels; cue duty is a logical "
            "approximation; no user recognizability inference"
        ),
        "artifacts": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in output.iterdir()
            if p.is_file()
        },
    }
    (output / "provenance.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"sequences": len(sequences), "runs": len(rows)}))
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/phase3_experiment_v1.json"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.config, args.output)


if __name__ == "__main__":
    main()
