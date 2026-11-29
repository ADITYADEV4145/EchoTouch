"""Publication figures sourced only from measured study/analysis artifacts."""

import argparse
import csv
from pathlib import Path

from echotouch.jsonio import read_json
from phase12.common import save


def csv_rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def figures(study, analysis, output):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    output.mkdir(parents=True, exist_ok=False)
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    rows = csv_rows(analysis / "baseline_table.csv")
    methods = read_json(analysis / "summary.json")["methods"]
    by_method = {r["method"]: r for r in rows}
    rows = [by_method[m] for m in methods]
    labels = {m: chr(65 + i) for i, m in enumerate(methods)}

    def finish(fig, name):
        fig.savefig(output / f"{name}.png", dpi=170, bbox_inches="tight")
        fig.savefig(output / f"{name}.pdf", bbox_inches="tight")
        plt.close(fig)

    fig, ax = plt.subplots(1, 2, figsize=(9, 4), layout="constrained")
    x = np.arange(len(rows))
    ax[0].bar(x, [int(r["missed"]) for r in rows], color=".25", label="Missed")
    ax[0].bar(
        x,
        [int(r["late"]) for r in rows],
        bottom=[int(r["missed"]) for r in rows],
        color=".7",
        label="Late",
    )
    ax[0].set(ylabel="Hazard episodes", title="Synthetic held-out failures")
    ax[0].legend(frameon=False)
    ax[1].bar(x, [float(r["alerts_per_min"]) for r in rows], color=".4")
    ax[1].set(ylabel="Accepted virtual cues/min", title="Alert burden")
    for a in ax:
        a.set_xticks(x, [labels[m] for m in methods])
        a.set_xlabel("Method key: see method_key.csv")
    finish(fig, "comparison")
    with (output / "method_key.csv").open("x", newline="") as stream:
        w = csv.writer(stream)
        w.writerow(["key", "method"])
        w.writerows([(v, k) for k, v in labels.items()])
    fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
    events = csv_rows(study / "events.csv")
    for i, m in enumerate(methods):
        values = sorted(
            float(r["first_alert_s"]) - float(r["onset_s"])
            for r in events
            if r["split"] == "heldout" and r["method"] == m and r["first_alert_s"]
        )
        if values:
            ax.step(
                values,
                np.arange(1, len(values) + 1) / len(values),
                where="post",
                label=labels[m],
                color=str(0.1 + i * 0.07),
                linestyle=["-", "--", ":"][i % 3],
            )
    ax.set(
        xlabel="First matched virtual cue latency (s)",
        ylabel="Conditional empirical CDF",
        title="Detected episodes only; misses excluded and counted separately",
    )
    ax.legend(title="Method", ncol=5, frameon=False)
    finish(fig, "virtual_latency")
    errors = csv_rows(analysis / "error_counts.csv")
    cats = list(dict.fromkeys(r["category"] for r in errors))
    matrix = np.array(
        [
            [
                next(
                    int(r["episodes_with_candidate"])
                    for r in errors
                    if r["method"] == m and r["category"] == c
                )
                for c in cats
            ]
            for m in methods
        ]
    )
    fig, ax = plt.subplots(figsize=(9, 4.8), layout="constrained")
    im = ax.imshow(matrix, cmap="Greys", aspect="auto")
    fig.colorbar(im, ax=ax, label="Episodes; overlapping inferred tags")
    ax.set_yticks(range(len(methods)), [labels[m] for m in methods])
    ax.set_xticks(
        range(len(cats)),
        [c.replace("_FAILURE", "").replace("_", " ") for c in cats],
        rotation=40,
        ha="right",
    )
    ax.set_title("Cause candidates require review; zero does not validate an unobserved stage")
    finish(fig, "error_candidates")
    fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")
    coincident = {}
    for m in ("risk_gated", "risk_same_score_no_gate", "no_dedup", "no_motion_gate"):
        if m not in by_method:
            continue
        r = by_method[m]
        point = (float(r["false_cues_per_min"]), int(r["missed"]) + int(r["late"]))
        coincident.setdefault(point, []).append(labels[m])
    for point, keys in coincident.items():
        ax.scatter(*point, color=".2")
        ax.annotate("/".join(keys), point, xytext=(4, 4), textcoords="offset points")
    ax.set(
        xlabel="False virtual cues/min",
        ylabel="Missed or late episodes",
        title="Matched ablations; shared points have combined labels",
    )
    finish(fig, "ablations")
    calibration = read_json(analysis / "calibration.json")
    fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")
    ax.plot([0, 1], [0, 1], ":", color=".6")
    for i, family in enumerate(("all", "poor_depth", "camera_motion")):
        bins = [r for r in calibration["heldout"][family]["bins"] if r["n"]]
        ax.plot(
            [r["predicted"] for r in bins],
            [r["observed"] for r in bins],
            marker="o",
            color=str(0.1 + i * 0.3),
            linestyle=["-", "--", ":"][i],
            label=family,
        )
    ax.set(
        xlim=(0, 1),
        ylim=(0, 1),
        xlabel="Development-fitted correctness probability",
        ylabel="Observed synthetic correctness fraction",
        title="Measurement correctness; not hazard probability",
    )
    ax.legend(frameon=False)
    finish(fig, "calibration")
    selective = csv_rows(analysis / "coverage_risk.csv")
    fig, ax = plt.subplots(figsize=(6, 4), layout="constrained")
    for i, family in enumerate(("all", "poor_depth", "camera_motion")):
        selected = [r for r in selective if r["family"] == family and r["error_rate"]]
        ax.plot(
            [float(r["coverage"]) for r in selected],
            [float(r["error_rate"]) for r in selected],
            marker="o",
            color=str(0.1 + i * 0.3),
            linestyle=["-", "--", ":"][i],
            label=family,
        )
    ax.set(
        xlabel="Retained observation fraction",
        ylabel="Synthetic measurement error fraction",
        title="Raw-confidence selection; no probability assumption",
    )
    ax.legend(frameon=False)
    finish(fig, "coverage_risk")
    sensitivity = csv_rows(analysis / "deadline_sensitivity.csv")
    fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
    for i, m in enumerate(methods):
        totals = [
            sum(
                int(r["missed"]) + int(r["late"])
                for r in sensitivity
                if r["method"] == m and float(r["deadline_offset_s"]) == d
            )
            for d in (0.4, 0.8, 1.2)
        ]
        ax.plot(
            [0.4, 0.8, 1.2],
            totals,
            label=labels[m],
            color=str(0.1 + i * 0.07),
            linestyle=["-", "--", ":"][i % 3],
        )
    ax.set(
        xlabel="Deadline offset from onset (s)",
        ylabel="Missed or late episodes",
        title="Fixed accepted cues; scoring sensitivity",
    )
    ax.legend(ncol=5, title="Method", frameon=False)
    finish(fig, "deadline_sensitivity")
    if (analysis / "case_study.json").exists():
        case = read_json(analysis / "case_study.json")
        ev = case["evidence"]
        fig, ax = plt.subplots(figsize=(8, 3), layout="constrained")
        ax.plot(
            [r["timestamp_s"] for r in ev],
            [int(r["actor_observed"]) for r in ev],
            "-o",
            color=".2",
            label="Actor observation present",
        )
        ax.axvline(case["deadline_s"], color=".4", linestyle="--", label="Deadline")
        if case["first_alert_s"] is not None:
            ax.axvline(case["first_alert_s"], color=".6", linestyle=":", label="First matched cue")
        else:
            ax.text(0.98, 0.45, "No matched cue in episode", transform=ax.transAxes, ha="right")
        ax.set(
            ylim=(-0.1, 1.2),
            xlabel="Scenario time (s)",
            ylabel="Observation presence",
            title=f"{case['method']}: {case['outcome']} / {case['sequence']}",
        )
        ax.legend(frameon=False)
        finish(fig, "case_timeline")
    save(
        output / "manifest.json",
        {
            "scope": "all figures derived from actual synthetic study outputs",
            "method_keys": labels,
            "physical_data_plotted": False,
            "risk_score_probability_claim": False,
        },
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--study", type=Path, required=True)
    p.add_argument("--analysis", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    figures(a.study, a.analysis, a.output)


if __name__ == "__main__":
    main()
