"""Reproducible descriptive figures; no frame-level significance tests."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from phase3.experiments import write_csv


def analyze(regression, calibration, recorded, output):
    output.mkdir(parents=True, exist_ok=False)
    paired = list(csv.DictReader((regression / "paired_events.csv").open()))
    changes = Counter(
        (r["stage2"], r["stage3"]) for r in paired if r["split"] == "heldout" and r["budget"] == "4"
    )
    failures = []
    counts = {"scheduler": Counter(), "delivery": Counter()}
    with (regression / "events.jsonl").open() as stream:
        for line in stream:
            event = json.loads(line)
            if event["outcome"] == "timely":
                continue
            failures.append(
                {
                    "sequence": event["sequence"],
                    "split": event["split"],
                    "budget": event["budget"],
                    "system": event["system"],
                    "hazard": event["hazard"]["hazard_id"],
                    "outcome": event["outcome"],
                    "first_match_s": event["first_match_s"],
                    "absent_deadline_ticks": event["absent_deadline_ticks"],
                    "scheduler_reasons": json.dumps(event["scheduler_reasons"], sort_keys=True),
                    "delivery_reasons": json.dumps(event["delivery_reasons"], sort_keys=True),
                    "early_actor_cues": event["early_actor_cues"],
                    "wrong_sector_cues": event["active_actor_wrong_sector_cues"],
                }
            )
            if event["split"] == "heldout" and event["budget"] == 4 and event["system"] == "C":
                for name, key in [
                    ("scheduler", "scheduler_reasons"),
                    ("delivery", "delivery_reasons"),
                ]:
                    counts[name].update(k for k, n in event[key].items() if n > 0)
    write_csv(output / "failed_events.csv", failures)
    report = {
        "heldout_budget4_transitions": [
            {"stage2": a, "stage3": b, "hazards": n} for (a, b), n in sorted(changes.items())
        ],
        "failed_event_rows_all_splits_budgets_and_three_systems": len(failures),
        "heldout_stage3_budget4_reason_event_counts": {k: dict(v) for k, v in counts.items()},
        "interpretation": "reasons overlap; these are observations, not exclusive causal labels",
        "independence": (
            "fixed synthetic families/new seeds; 30 frames from ONE recording; no p-values"
        ),
    }
    (output / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    metrics = list(csv.DictReader((regression / "metrics.csv").open()))
    families = sorted({r["family"] for r in metrics})
    fig, ax = plt.subplots(figsize=(10, 4))
    x = np.arange(len(families))
    for i, name in enumerate(["C_stage2", "C"]):
        y = [
            sum(
                int(r["deadline_misses"])
                for r in metrics
                if r["family"] == f
                and r["split"] == "heldout"
                and r["budget"] == "4"
                and r["system"] == name
            )
            for f in families
        ]
        ax.bar(x + (i - 0.5) * 0.38, y, 0.38, label=name)
    ax.set_xticks(x, families, rotation=35, ha="right")
    ax.set_ylabel("Missed or late hazards")
    ax.set_title("Synthetic held-out templates, budget 4 per 8s; 5 seeds/family")
    ax.legend()
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(output / f"regression.{ext}", dpi=180)
    plt.close(fig)
    rows = list(csv.DictReader((calibration / "calibration_by_family.csv").open()))
    fig, ax = plt.subplots(figsize=(8, 4))
    names = ["raw", "global", "capped", "context"]
    for f in ["poor_depth", "camera_motion"]:
        ax.plot(
            names,
            [
                float(
                    next(
                        r["brier"]
                        for r in rows
                        if r["split"] == "heldout" and r["family"] == f and r["system"] == n
                    )
                )
                for n in names
            ],
            marker="o",
            label=f,
        )
    ax.set_ylabel("Observation-correctness Brier score (lower better)")
    ax.set_title("Synthetic calibration shift; not collision probability")
    ax.legend()
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(output / f"calibration.{ext}", dpi=180)
    plt.close(fig)
    rows = list(csv.DictReader((recorded / "latency.csv").open()))
    chosen = [
        r
        for r in rows
        if r["stage"]
        in (
            "recording_acquisition_ns",
            "preprocessing_ns",
            "inference_ns",
            "decode_ns",
            "depth_association_ns",
            "tracking_ns",
            "ego_motion_ns",
            "scene_ns",
            "spatial_reasoning_ns",
            "risk_scoring_ns",
            "alert_scheduling_ns",
            "transport_serialization_and_mock_ns",
            "mock_ack_ns",
        )
    ]
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.barh(
        [r["stage"].removesuffix("_ns") for r in chosen],
        [float(r["median_ms"]) for r in chosen],
        label="median",
    )
    ax.scatter(
        [float(r["p95_ms"]) for r in chosen],
        np.arange(len(chosen)),
        color="black",
        s=15,
        label="p95",
    )
    ax.set_xlabel("Local CPU wall time (ms); recording I/O, no physical BLE/motor latency")
    frame_count = json.loads((recorded / "summary.json").read_text())["frames"]
    ack_n = next(r["n"] for r in rows if r["stage"] == "mock_ack_ns")
    ax.set_title(f"{frame_count} input frames, one recording; mock ACK n={ack_n}")
    ax.legend()
    fig.tight_layout()
    for ext in ("png", "pdf"):
        fig.savefig(output / f"latency.{ext}", dpi=180)
    plt.close(fig)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--regression", type=Path, default=Path("results/phase4_regression_v3"))
    p.add_argument("--calibration", type=Path, default=Path("results/phase4_calibration_v2"))
    p.add_argument("--recorded", type=Path, default=Path("results/phase4_recorded_v7"))
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    analyze(a.regression, a.calibration, a.recorded, a.output)
