"""Frozen-policy matched synthetic evaluation; labels never enter the engine."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import numpy as np

from echotouch.evidence import freeze_package
from echotouch.research.events import Cue
from echotouch.research.intelligence import EvidenceFrame, HazardEngine, Policy
from echotouch.research.metrics import evaluate, matches
from echotouch.research.scenarios import FAMILIES, generate


def write_csv(path, rows):
    with path.open("x") as stream:
        writer = csv.DictWriter(stream, fieldnames=sorted({k for r in rows for k in r}))
        writer.writeheader()
        writer.writerows(rows)


def run(policy_path, config_path, output):
    output.mkdir(parents=True, exist_ok=False)
    source_digest = freeze_package(output)
    config = json.loads(config_path.read_text())
    (output / "experiment_config.json").write_text(json.dumps(config, indent=2))
    policy = Policy.load(policy_path)
    policy_hash = hashlib.sha256(policy_path.read_bytes()).hexdigest()
    if any(
        set(config[a]) & set(config[b])
        for a, b in [
            ("development_seeds", "validation_seeds"),
            ("validation_seeds", "heldout_seeds"),
            ("development_seeds", "heldout_seeds"),
        ]
    ):
        raise ValueError("split seed leakage")
    if config["notification_budget"] != policy.notification_budget:
        raise ValueError("unmatched budgets")
    (output / "frozen_policy.json").write_text(json.dumps(asdict(policy), indent=2))
    rows = []
    events = []
    provenance = []
    traces = (output / "trace.jsonl").open("x")
    try:
        for split in ("development", "validation", "heldout"):
            for seed in config[split + "_seeds"]:
                for family in FAMILIES:
                    seq = generate(family, seed, split)
                    inputs = json.dumps(
                        [asdict(s) for s in seq.snapshots], sort_keys=True, allow_nan=False
                    )
                    labels = json.dumps([asdict(h) for h in seq.hazards], sort_keys=True)
                    provenance.append(
                        dict(
                            sequence=seq.sequence_id,
                            split=split,
                            seed=seed,
                            input_sha256=hashlib.sha256(inputs.encode()).hexdigest(),
                            label_sha256=hashlib.sha256(labels.encode()).hexdigest(),
                        )
                    )
                    for method in config["methods"]:
                        engine = HazardEngine(policy, method)
                        delivered = []
                        counts = Counter()
                        cost = []
                        recovery = []
                        unavailable_since = None
                        for i, snapshot in enumerate(seq.snapshots):
                            frame = EvidenceFrame.synthetic(snapshot, str(i))
                            trace = engine.step(frame)
                            cost.append(trace.get("processing_ns", 0))
                            if not frame.sensor_available:
                                unavailable_since = (
                                    snapshot.timestamp_s
                                    if unavailable_since is None
                                    else unavailable_since
                                )
                            elif unavailable_since is not None:
                                recovery.append(snapshot.timestamp_s - unavailable_since)
                                unavailable_since = None
                            counts["duty_violations"] += int(
                                any(
                                    v > policy.duty_limit_s + 1e-9
                                    for v in trace["duty"]["reserved_per_motor_s"]
                                )
                            )
                            counts["queue_saturation"] += (
                                trace["queue"].get("pending", 0) >= policy.max_candidates
                            )
                            for result in trace["delivery"]:
                                counts[result["state"]] += 1
                                if result["state"] == "virtual_accepted":
                                    cue = Cue(**result["cue"])
                                    delivered.append(cue)
                                    counts[
                                        "false_confidence_unavailable"
                                    ] += not frame.sensor_available
                            for item in trace["hazards"]:
                                counts["uncertainty_refusals"] += "uncertainty_gate" in item.get(
                                    "missing_evidence", []
                                )
                            traces.write(
                                json.dumps(
                                    dict(
                                        sequence=seq.sequence_id,
                                        split=split,
                                        method=method,
                                        trace=trace,
                                    ),
                                    allow_nan=False,
                                )
                                + "\n"
                            )
                        metrics = asdict(evaluate(tuple(delivered), seq.hazards, seq.duration_s))
                        row = dict(
                            sequence=seq.sequence_id,
                            family=family,
                            seed=seed,
                            split=split,
                            method=method,
                            input_sha256=provenance[-1]["input_sha256"],
                            policy_sha256=policy_hash,
                            **metrics,
                            late_alerts=metrics["deadline_misses"] - metrics["missed"],
                            queue_saturation=counts["queue_saturation"],
                            duty_refusals=counts["duty_limit_refused"],
                            duty_violations=counts["duty_violations"],
                            false_confidence_unavailable=counts["false_confidence_unavailable"],
                            mean_sensor_recovery_s=float(np.mean(recovery)) if recovery else None,
                            scheduler_p50_ns=float(np.median(cost)),
                            scheduler_p99_ns=float(np.percentile(cost, 99)),
                        )
                        rows.append(row)
                        for h in seq.hazards:
                            hit = min(
                                (c.timestamp_s for c in delivered if matches(c, h)), default=None
                            )
                            events.append(
                                dict(
                                    sequence=seq.sequence_id,
                                    family=family,
                                    split=split,
                                    seed=seed,
                                    method=method,
                                    hazard_id=h.hazard_id,
                                    track_id=h.track_id,
                                    start_s=h.start_s,
                                    deadline_s=h.deadline_s,
                                    first_alert_s=hit,
                                    outcome="missed"
                                    if hit is None
                                    else ("late" if hit > h.deadline_s + 1e-9 else "timely"),
                                )
                            )
    finally:
        traces.close()
    write_csv(output / "metrics.csv", rows)
    write_csv(output / "events.csv", events)
    (output / "inputs.json").write_text(json.dumps(provenance, indent=2))
    held = [r for r in rows if r["split"] == "heldout"]
    summary = {}
    for method in config["methods"]:
        chosen = [r for r in held if r["method"] == method]
        summary[method] = {
            k: sum(r[k] for r in chosen)
            for k in [
                "hazards",
                "missed",
                "late_alerts",
                "deadline_misses",
                "cues",
                "false_cues",
                "redundant_cues",
                "duty_refusals",
                "duty_violations",
                "false_confidence_unavailable",
            ]
        }
    seeds = config["heldout_seeds"]
    rng = np.random.default_rng(config["bootstrap_seed"])
    draws = rng.choice(seeds, size=(config["bootstrap_replicates"], len(seeds)), replace=True)
    contrasts = {}
    for comparator in ("risk_no_uncertainty", "risk_same_score_no_gate"):
        if comparator not in config["methods"]:
            continue
        delta = {
            seed: sum(
                r["deadline_misses"]
                for r in held
                if r["seed"] == seed and r["method"] == "risk_gated"
            )
            - sum(
                r["deadline_misses"]
                for r in held
                if r["seed"] == seed and r["method"] == comparator
            )
            for seed in seeds
        }
        boot = [sum(delta[int(seed)] for seed in draw) for draw in draws]
        contrasts[comparator] = {
            "gated_minus_comparator_missed_or_late": sum(delta.values()),
            "seed_block_bootstrap_95_interval": np.percentile(boot, [2.5, 97.5]).tolist(),
        }
    report = dict(
        schema=1,
        source_digest=source_digest,
        policy_sha256=policy_hash,
        runs=len(rows),
        sequences=len(provenance),
        heldout=summary,
        contrasts=contrasts,
        design_amendment=config.get("design_amendment"),
        statistical_unit=(
            "heldout seed block across ten shared-template families; four blocks only, exploratory"
        ),
        limits=(
            "Synthetic truth and oracle IDs, no independent real recordings/participants; "
            "frame latency percentiles are descriptive, not independent-subject inference"
        ),
    )
    (output / "summary.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    print(json.dumps(report, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--policy", type=Path, default=Path("configs/phase8/policy.json"))
    p.add_argument("--config", type=Path, default=Path("configs/phase8/experiment.json"))
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    run(a.policy, a.config, a.output)


if __name__ == "__main__":
    main()
