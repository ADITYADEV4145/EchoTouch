"""Measured tables, clustered contrasts, calibration and evidence-linked failure cases."""

import argparse
import csv
import gzip
import itertools
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from echotouch.jsonio import loads, read_json
from echotouch.research.events import Cue
from phase12.common import save, sha
from phase12.evaluate import load_replay, write_csv
from phase18.analysis import deadline_sensitivity, episode_rates, paired_blocks
from phase18.calibration import diagnostics
from phase18.failures import TAXONOMY, case

COUNTS = ("hazards", "missed", "late", "cues", "false_cues", "redundant_cues", "true_cues")


def trace_rows(path):
    with gzip.open(path, "rt") as stream:
        while line := stream.readline(1048577):
            if len(line) > 1048576:
                raise ValueError("bounded trace line exceeded")
            yield loads(line)


def aggregate(rows, methods, sequences, *, by_seed=False, by_family=False):
    groups = defaultdict(list)
    for row in rows:
        key = (
            row["method"],
            int(row["seed"]) if by_seed else row["family"] if by_family else "all",
        )
        groups[key].append(row)
    result = []
    for (method, group), items in sorted(groups.items()):
        counts = {name: sum(int(r[name]) for r in items) for name in COUNTS}
        minutes = sum(sequences[r["sequence"]].duration_s for r in items) / 60
        result.append(
            {
                "method": method,
                **({"seed": group} if by_seed else {"family": group} if by_family else {}),
                **counts,
                **episode_rates(counts, minutes),
                "sequences": len(items),
            }
        )
    return result


def summarize(study, output):
    output.mkdir(parents=True, exist_ok=False)
    env = read_json(study / "environment.json")
    config = env["config"]
    sequences = load_replay(study / "sequences.jsonl.gz")
    with (study / "metrics.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    held = [r for r in rows if r["split"] == "heldout"]
    methods = config["methods"]
    table = aggregate(held, methods, sequences)
    blocks = aggregate(held, methods, sequences, by_seed=True)
    strata = aggregate(held, methods, sequences, by_family=True)
    for _sequence, items in itertools.groupby(
        sorted(rows, key=lambda r: r["sequence"]), key=lambda r: r["sequence"]
    ):
        items = list(items)
        if (
            len(items) != len(methods)
            or {r["method"] for r in items} != set(methods)
            or len({r["input_sha256"] for r in items}) != 1
        ):
            raise ValueError("unfair/missing method or input mismatch")
    comparisons = {}
    for name, a, b, metric in [
        ("H1", "risk_fixed", "fixed", "failure_rate"),
        ("H2_false", "risk_gated", "risk_same_score_no_gate", "false_cues_per_min"),
        ("H2_miss_guard", "risk_gated", "risk_same_score_no_gate", "missed_rate"),
        ("H3_burden", "risk_gated", "fixed", "alerts_per_min"),
        ("H3_failure_guard", "risk_gated", "fixed", "failure_rate"),
    ]:
        comparisons[name] = paired_blocks(
            blocks,
            a,
            b,
            metric,
            seed=config["bootstrap_seed"],
            replicates=config["bootstrap_replicates"],
        )
    calibration, selective = diagnostics(sequences)
    save(output / "calibration.json", calibration)
    write_csv(output / "coverage_risk.csv", selective)
    failure_counts = Counter()
    sensitivity = []
    latency = defaultdict(list)
    ranking = defaultdict(list)
    case_example = None
    episode_latencies = defaultdict(list)
    failures = 0
    with gzip.open(output / "failure_cases.jsonl.gz", "wt") as db:
        for (identity, method), group in itertools.groupby(
            trace_rows(study / "trace.jsonl.gz"), key=lambda r: (r["sequence"], r["method"])
        ):
            group = list(group)
            if len(group) > 40 or any("detail" not in r for r in group):
                raise ValueError("detailed bounded sequence trace required")
            seq = sequences[identity]
            cues = tuple(Cue(**c) for r in group for c in r["accepted"])
            for hazard in seq.hazards:
                record = case(seq, hazard, group)
                if record:
                    failures += 1
                    db.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
                    if seq.split == "heldout":
                        failure_counts.update((method, c) for c in record["cause_candidates"])
                        if (
                            method == "risk_gated"
                            and record["outcome"] == "missed"
                            and case_example is None
                        ):
                            case_example = record
            if seq.split != "heldout":
                continue
            for deadline, counts in deadline_sensitivity(cues, seq.hazards, seq.duration_s).items():
                sensitivity.append(
                    {
                        "sequence": identity,
                        "seed": seq.seed,
                        "method": method,
                        "deadline_offset_s": float(deadline),
                        **counts,
                    }
                )
            for r in group:
                latency[method].append(r["host_processing_ns"] / 1e6)
                detail = r["detail"]
                now = seq.snapshots[r["frame"]].timestamp_s
                positive = []
                negative = []
                for item in detail.get("hazards", []):
                    risk = item.get("risk")
                    if risk is None:
                        continue
                    active = any(
                        h.track_id in item["track_ids"] and h.start_s <= now < h.end_s
                        for h in seq.hazards
                    )
                    (positive if active else negative).append(risk["score"])
                ranking[method].extend(
                    1.0 if a > b else 0.5 if a == b else 0.0 for a in positive for b in negative
                )
    with (study / "events.csv").open() as stream:
        for r in csv.DictReader(stream):
            if r["split"] == "heldout" and r["first_alert_s"]:
                episode_latencies[r["method"]].append(
                    float(r["first_alert_s"]) - float(r["onset_s"])
                )
    costs = []
    for method in methods:
        sample = latency[method]
        alerts = episode_latencies[method]
        costs.append(
            {
                "method": method,
                "host_step_n": len(sample),
                "host_step_p50_ms": float(np.percentile(sample, 50)) if sample else None,
                "host_step_p95_ms": float(np.percentile(sample, 95)) if len(sample) >= 20 else None,
                "host_step_p99_ms": float(np.percentile(sample, 99))
                if len(sample) >= 100
                else None,
                "detected_episode_n": len(alerts),
                "virtual_latency_p50_s": float(np.percentile(alerts, 50)) if alerts else None,
                "virtual_latency_p95_s": float(np.percentile(alerts, 95))
                if len(alerts) >= 20
                else None,
                "controller_delivery_ms": None,
                "physical_actuation_ms": None,
                "end_to_end_ms": None,
            }
        )
    error_rows = [
        {
            "method": m,
            "category": c,
            "episodes_with_candidate": failure_counts[m, c],
            "status": "INFERRED; categories overlap, unobserved stages not validated",
        }
        for m in methods
        for c in TAXONOMY
    ]
    rank_rows = [
        {
            "method": m,
            "pairwise_concordance": sum(ranking[m]) / len(ranking[m]) if ranking[m] else None,
            "pairs": len(ranking[m]),
            "scope": (
                "within-frame latent actor activity, oracle associations; not independent pairs"
            ),
        }
        for m in methods
    ]
    for filename, data in [
        ("baseline_table.csv", table),
        ("block_metrics.csv", blocks),
        ("strata.csv", strata),
        ("deadline_sensitivity.csv", sensitivity),
        ("latency.csv", costs),
        ("error_counts.csv", error_rows),
        ("risk_ranking.csv", rank_rows),
    ]:
        write_csv(output / filename, data)
    if case_example:
        save(output / "case_study.json", case_example)
    result = {
        "schema": 1,
        "stratum": "synthetic",
        "source_study_sha256": sha(study / "summary.json"),
        "protocol_sha256": read_json(study / "protocol.json")["protocol_sha256"],
        "heldout_seed_blocks": len(config["heldout_seeds"]),
        "heldout_sequences": len(held) // len(methods),
        "methods": methods,
        "comparisons": comparisons,
        "failure_cases_all_splits": failures,
        "real_hazard_evaluation": "BLOCKED; no independently reviewed labels",
        "controller_delivery": "virtual acceptance only; not physical ACK or vibration",
        "physical_metrics": None,
        "historical_negative": "23 versus20 missed/late retained in prior evidence",
        "interpretation": (
            "conditional template replication, no user/mobility/real-world superiority claim"
        ),
    }
    save(output / "summary.json", result)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--study", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    result = summarize(a.study, a.output)
    print(
        json.dumps(
            {
                "heldout_sequences": result["heldout_sequences"],
                "failure_cases": result["failure_cases_all_splits"],
            }
        )
    )


if __name__ == "__main__":
    main()
