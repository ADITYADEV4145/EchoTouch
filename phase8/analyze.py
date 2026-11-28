"""Whole-study tables/figures, no selection of successful seeds or frame bootstrap."""

import argparse
import csv
import hashlib
import json
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    rows = list(csv.DictReader((a.run / "metrics.csv").open()))
    groups = {}
    for row in rows:
        if row["split"] != "heldout":
            continue
        key = (row["family"], row["method"])
        g = groups.setdefault(
            key,
            {
                "family": key[0],
                "method": key[1],
                "hazards": 0,
                "deadline_misses": 0,
                "false_cues": 0,
                "cues": 0,
            },
        )
        for k in ["hazards", "deadline_misses", "false_cues", "cues"]:
            g[k] += int(row[k])
    with (a.output / "heldout_by_family.csv").open("w") as stream:
        w = csv.DictWriter(stream, fieldnames=list(next(iter(groups.values()))))
        w.writeheader()
        w.writerows(groups.values())
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    summary = json.loads((a.run / "summary.json").read_text())
    methods = list(summary["heldout"])
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), layout="constrained", sharey=True)
    missed = [summary["heldout"][m]["missed"] for m in methods]
    late = [summary["heldout"][m]["late_alerts"] for m in methods]
    axes[0].barh(methods, missed, color="#333333", label="Missed entirely")
    axes[0].barh(methods, late, left=missed, color="#aaaaaa", label="Late")
    axes[0].legend(frameon=False, fontsize=9)
    axes[1].barh(methods, [summary["heldout"][m]["false_cues"] for m in methods], color="#777777")
    axes[0].set_xlabel("Missed or late hazards /32")
    axes[1].set_xlabel("False virtual cues")
    for axis in axes:
        axis.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Held-out synthetic inputs · 4 seed blocks · no real-world efficacy claim")
    fig.savefig(a.output / "tradeoff.png", dpi=170)
    plt.close(fig)
    (a.output / "analysis_manifest.json").write_text(
        json.dumps(
            {
                "analysis_source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "input_summary_sha256": hashlib.sha256(
                    (a.run / "summary.json").read_bytes()
                ).hexdigest(),
                "input_metrics_sha256": hashlib.sha256(
                    (a.run / "metrics.csv").read_bytes()
                ).hexdigest(),
                "figure_sha256": hashlib.sha256(
                    (a.output / "tradeoff.png").read_bytes()
                ).hexdigest(),
            },
            indent=2,
        )
    )
    # Full trace remains local; preserve a deterministic fault-to-decision example.
    with (a.run / "trace.jsonl").open() as stream:
        for line in stream:
            item = json.loads(line)
            if (
                item["split"] == "heldout"
                and item["method"] == "risk_gated"
                and item["trace"]["faults"]
            ):
                (a.output / "trace_example.json").write_text(json.dumps(item, indent=2))
                break


if __name__ == "__main__":
    main()
