"""Render scoped software latency reports; never stack separate runs into physical latency."""

import argparse
import csv
from pathlib import Path

from echotouch.jsonio import read_json
from phase12.common import save, sha


def report(source, output):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    data = read_json(source / "summary.json")
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    rows = []
    groups = {"synthetic_native_pattern": data["pattern_delivery_latency"]}
    if data["recorded"]:
        groups["recorded_cpu"] = data["recorded"]["stage_report"]
    for group, stages in groups.items():
        for name, values in stages.items():
            rows.append(dict(dataset=group, stage=name, **values))
    with (output / "latency.csv").open("x", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    recorded = data["recorded"]
    if recorded:
        stages = ["inference", "tracking", "decision"]
        fig, ax = plt.subplots(figsize=(7, 4))
        x = list(range(len(stages)))
        width = 0.35
        ax.bar(
            [v - width / 2 for v in x],
            [recorded["stage_report"][s]["p50_ms"] for s in stages],
            width,
            color=".25",
            label="P50",
        )
        ax.bar(
            [v + width / 2 for v in x],
            [recorded["stage_report"][s]["p95_ms"] for s in stages],
            width,
            color=".7",
            label="P95",
        )
        ax.set(
            xticks=x,
            xticklabels=["Detector host call", "Post-inference scene", "Hazard/supervisor"],
            ylabel="Host duration (ms)",
            title="Recorded CPU diagnostics: 30 dependent frames",
        )
        ax.legend(frameon=False)
        fig.tight_layout()
        svg = output / "recorded_latency.svg"
        fig.savefig(svg)
        svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n")
        fig.savefig(output / "recorded_latency.png", dpi=160)
        plt.close(fig)
    save(
        output / "report.json",
        {
            "schema": 1,
            "source_summary_sha256": sha(source / "summary.json"),
            "origin": "synthetic native controls and one real recorded sequence, separate paths",
            "physical_actuation_measured": False,
            "physical_actuation_latency_ms": None,
            "sample_policy": "P50 n>0; P95 n>=20; P99 n>=100; descriptive only",
            "limitations": (
                "One session; dependent samples. No superiority or physical latency inference."
            ),
        },
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    report(a.source, a.output)


if __name__ == "__main__":
    main()
