"""Standalone research figures; recorded smoke is never a hazard benchmark."""

from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def figures(output: Path, rows: list[dict], summaries: list[dict], calibration: list[dict]) -> None:
    for budget in sorted({r["budget"] for r in summaries}):
        selected = [r for r in summaries if r["budget"] == budget]
        fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), layout="constrained")
        repeated = {}
        for row in selected:
            axes[0].scatter(row["total_patterns"], row["missed_or_late"])
            point = (row["total_patterns"], row["missed_or_late"])
            offset = repeated.get(point, 0)
            axes[0].annotate(
                row["system"],
                (row["total_patterns"], row["missed_or_late"]),
                fontsize=8,
                xytext=(4, 4 + 10 * offset),
                textcoords="offset points",
            )
            repeated[point] = offset + 1
        axes[0].set_ylim(
            min(r["missed_or_late"] for r in selected) - 1,
            max(r["missed_or_late"] for r in selected) + 3,
        )
        axes[0].set_xlim(
            min(r["total_patterns"] for r in selected) - 5,
            max(r["total_patterns"] for r in selected) + 20,
        )
        axes[0].set(
            xlabel="Delivered patterns including health",
            ylabel="Missed-or-late hazards",
            title=f"Synthetic common ceiling {budget}/sequence",
        )
        names = [r["system"] for r in selected]
        axes[1].bar(names, [r["conditional_latency_s"] or 0 for r in selected])
        axes[1].tick_params(axis="x", labelrotation=50)
        axes[1].set(ylabel="Latency among detected hazards (s)", title="Interpret alongside misses")
        fig.savefig(output / f"budget_{budget}.png", dpi=160)
        fig.savefig(output / f"budget_{budget}.pdf")
        plt.close(fig)
    heldout = [r for r in calibration if r["split"] == "heldout"]
    fig, ax = plt.subplots(figsize=(10, 4.5), layout="constrained")
    x = np.arange(len(heldout))
    ax.bar(x - 0.2, [r["raw_brier"] for r in heldout], 0.4, label="Raw")
    ax.bar(x + 0.2, [r["calibrated_brier"] for r in heldout], 0.4, label="Development calibrated")
    ax.set_xticks(x, [r["family"] for r in heldout], rotation=40, ha="right")
    ax.set(
        ylabel="Observation-correctness Brier",
        title="Synthetic family shift; not hazard probability",
    )
    ax.legend()
    fig.savefig(output / "calibration_shift.png", dpi=160)
    fig.savefig(output / "calibration_shift.pdf")
    plt.close(fig)
    failure = [
        r
        for r in rows
        if r["split"] == "heldout" and r["system"] in {"A", "B", "C"} and r["budget"] == 4
    ]
    families = sorted({r["family"] for r in failure})
    image = np.array(
        [
            [
                sum(r["deadline_misses"] for r in failure if r["family"] == f and r["system"] == s)
                for s in "ABC"
            ]
            for f in families
        ]
    )
    fig, ax = plt.subplots(figsize=(6, 5.5), layout="constrained")
    artist = ax.imshow(image, cmap="OrRd", aspect="auto")
    ax.set_xticks(range(3), list("ABC"))
    ax.set_yticks(range(len(families)), families)
    for i in range(len(families)):
        for j in range(3):
            ax.text(j, i, str(image[i, j]), ha="center", va="center")
    ax.set_title("Synthetic missed-or-late hazards · ceiling 4")
    fig.colorbar(artist, ax=ax)
    fig.savefig(output / "failure_families.png", dpi=160)
    fig.savefig(output / "failure_families.pdf")
    plt.close(fig)
