"""Analyze whole synthetic sequences with template-clustered descriptive uncertainty."""

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path("results/local/matplotlib").resolve()))
os.environ.setdefault("XDG_CACHE_HOME", str(Path("results/local/cache").resolve()))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from echotouch.research.scenarios import FAMILIES
from echotouch.research.study import write_csv


def read_rows(path: Path) -> list[dict]:
    with path.open() as stream:
        return list(csv.DictReader(stream))


def aggregate(rows: list[dict]) -> dict:
    totals = {
        key: sum(int(r[key]) for r in rows)
        for key in (
            "hazards",
            "detected",
            "missed",
            "deadline_misses",
            "cues",
            "true_cues",
            "false_cues",
            "redundant_cues",
        )
    }
    totals.update(
        n_sequences=len(rows),
        precision=totals["true_cues"] / totals["cues"] if totals["cues"] else None,
        recall=totals["detected"] / totals["hazards"] if totals["hazards"] else None,
        alerts_per_min=float(np.mean([float(r["alerts_per_min"]) for r in rows])),
        motor_duty=float(np.mean([float(r["motor_duty"]) for r in rows])),
        mean_latency_s=(
            sum(
                float(r["mean_latency_s"]) * int(r["detected"])
                for r in rows
                if r["mean_latency_s"] != ""
            )
            / totals["detected"]
            if totals["detected"]
            else None
        ),
        median_sequence_step_p95_us=float(np.median([float(r["step_p95_us"]) for r in rows])),
    )
    return totals


def select_development(rows: list[dict], prefix: str) -> str:
    systems = sorted(
        {r["system"] for r in rows if r["system"] == prefix or r["system"].startswith(prefix + "_")}
    )
    values = {
        system: aggregate(
            [r for r in rows if r["split"] == "development" and r["system"] == system]
        )
        for system in systems
    }
    return min(
        systems,
        key=lambda s: (
            values[s]["deadline_misses"],
            values[s]["missed"],
            values[s]["false_cues"],
            values[s]["cues"],
            s,
        ),
    )


def paired_cluster_interval(
    rows: list[dict], comparator: str, metric: str, rng: np.random.Generator, replicates: int
) -> dict:
    deltas = []
    for family in FAMILIES:
        a = {
            r["sequence_id"]: float(r[metric])
            for r in rows
            if r["system"] == "C" and r["family"] == family
        }
        b = {
            r["sequence_id"]: float(r[metric])
            for r in rows
            if r["system"] == comparator and r["family"] == family
        }
        if a.keys() != b.keys() or not a:
            raise ValueError("paired comparison missing sequences")
        deltas.append(np.mean([a[k] - b[k] for k in sorted(a)]))
    # Resample family means, not frames or repeated seeds treated as new conditions.
    samples = np.asarray(deltas)[rng.integers(0, len(deltas), (replicates, len(deltas)))].mean(1)
    lo, hi = np.percentile(samples, (2.5, 97.5))
    return {
        "contrast": f"C minus {comparator}",
        "metric": metric,
        "mean_delta": float(np.mean(deltas)),
        "lower_95": float(lo),
        "upper_95": float(hi),
        "clusters": len(deltas),
        "interpretation": "synthetic template-mixture sensitivity only",
    }


def save_figure(fig, output: Path, name: str) -> None:
    fig.savefig(output / f"{name}.png", dpi=180, bbox_inches="tight")
    fig.savefig(output / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)


def analyze(output: Path) -> None:
    rows = read_rows(output / "metrics.csv")
    provenance = json.loads((output / "provenance.json").read_text())
    config = provenance["study_config"]
    heldout = [r for r in rows if r["split"] == "heldout"]
    # Verify the identical-input comparison invariant before generating any summary.
    for key in {r["sequence_id"] for r in rows}:
        hashes = {r["input_sha256"] for r in rows if r["sequence_id"] == key}
        if len(hashes) != 1:
            raise ValueError("algorithms received different input sequences")
    systems = sorted({r["system"] for r in heldout})
    summaries = [
        {"system": system, **aggregate([r for r in heldout if r["system"] == system])}
        for system in systems
    ]
    by_system = {r["system"]: r for r in summaries}
    write_csv(output / "heldout_summary.csv", summaries)
    selected = {prefix: select_development(rows, prefix) for prefix in ("A", "B")}
    (output / "development_selection.json").write_text(
        json.dumps(
            {
                "objective": "lexicographic deadline_misses, missed, false_cues, cues, name",
                "fit_split": "development only",
                "selected": selected,
            },
            indent=2,
        )
        + "\n"
    )
    rng = np.random.default_rng(config["bootstrap_seed"])
    contrasts = [
        paired_cluster_interval(heldout, system, metric, rng, config["bootstrap_replicates"])
        for system in sorted({"A", "B", *selected.values()})
        for metric in ("deadline_misses", "missed", "redundant_cues", "alerts_per_min")
    ]
    write_csv(output / "paired_template_intervals.csv", contrasts)
    family_summary = [
        {
            "system": system,
            "family": family,
            **aggregate([r for r in heldout if r["system"] == system and r["family"] == family]),
        }
        for system in ("A", "B", "C")
        for family in FAMILIES
    ]
    write_csv(output / "family_summary.csv", family_summary)
    figure_dir = output / "figures"
    figure_dir.mkdir(exist_ok=True)
    plt.rcParams.update(
        {"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42}
    )
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    colors = ["#64748b", "#2563eb", "#b45309"]
    for i, system in enumerate(("A", "B", "C")):
        row = by_system[system]
        axes[0].bar(i, row["alerts_per_min"], color=colors[i])
        axes[1].bar(i - 0.18, row["missed"], width=0.35, color=colors[i], label=f"{system}: missed")
        axes[1].bar(
            i + 0.18, row["deadline_misses"], width=0.35, color=colors[i], alpha=0.45, hatch="//"
        )
    for ax in axes:
        ax.set_xticks(range(3), ("A", "B", "C"))
    axes[0].set_ylabel("Proximity cues per minute")
    axes[1].set_ylabel("Hazard events (100 held-out sequences)")
    axes[0].set_title("Notification burden")
    axes[1].set_title("Solid: missed; hatched: missed or late")
    fig.suptitle("Synthetic planar-track benchmark — no real recordings")
    fig.tight_layout()
    save_figure(fig, figure_dir, "burden_and_failures")

    fig, ax = plt.subplots(figsize=(10.5, 4.5))
    matrix = np.array(
        [
            [
                next(r for r in family_summary if r["system"] == system and r["family"] == family)[
                    "deadline_misses"
                ]
                for family in FAMILIES
            ]
            for system in ("A", "B", "C")
        ]
    )
    im = ax.imshow(matrix, cmap="YlOrRd", vmin=0)
    ax.set_xticks(range(10), [f.replace("_", "\n") for f in FAMILIES], rotation=30, ha="right")
    ax.set_yticks(range(3), ("A", "B", "C"))
    for y in range(3):
        for x in range(10):
            ax.text(x, y, str(matrix[y, x]), ha="center", va="center", color="#172033")
    fig.colorbar(im, ax=ax, label="Missed or late hazards")
    ax.set_title("Synthetic held-out failures by scenario family (10 seeds each)")
    fig.tight_layout()
    save_figure(fig, figure_dir, "failure_matrix")

    fig, ax = plt.subplots(figsize=(9.5, 5))
    seen = set()
    for row in summaries:
        name = row["system"]
        group = (
            "Main A/B/C"
            if name in ("A", "B", "C")
            else "C feature ablation"
            if name.startswith("C_no_")
            else "C stage/raw score"
            if name.startswith("C_")
            else "A/B sweep"
        )
        color, marker = {
            "Main A/B/C": ("#111827", "o"),
            "C feature ablation": ("#b45309", "x"),
            "C stage/raw score": ("#a21caf", "D"),
            "A/B sweep": ("#2563eb", "s"),
        }[group]
        ax.scatter(
            row["alerts_per_min"],
            row["deadline_misses"],
            color=color,
            s=40,
            marker=marker,
            label=group if group not in seen else None,
        )
        seen.add(group)
        if name in ("A", "B", "C", "A_distance_3.0", "B_refresh_1.2"):
            ax.annotate(
                name,
                (row["alerts_per_min"], row["deadline_misses"]),
                xytext=(5, 6),
                textcoords="offset points",
                fontsize=9,
            )
    ax.legend(loc="upper right")
    ax.set_xlabel("Proximity cues per minute (lower is fewer cues)")
    ax.set_ylabel("Missed or late hazards (lower is better)")
    ax.set_title("Synthetic tradeoffs: all stages, feature ablations and baseline sweeps")
    ax.margins(x=0.15, y=0.2)
    fig.tight_layout()
    save_figure(fig, figure_dir, "tradeoffs")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    for ax, metric in zip(axes, ("deadline_misses", "alerts_per_min"), strict=True):
        subset = [r for r in contrasts if r["metric"] == metric]
        estimate = np.array([r["mean_delta"] for r in subset])
        ax.errorbar(
            estimate,
            range(len(subset)),
            xerr=[
                estimate - [r["lower_95"] for r in subset],
                np.array([r["upper_95"] for r in subset]) - estimate,
            ],
            fmt="o",
            color="#b45309",
            capsize=4,
        )
        ax.set_yticks(range(len(subset)), [r["contrast"] for r in subset])
        ax.axvline(0, color="#64748b", linewidth=1)
        ax.set_xlabel(
            "Difference per sequence" if metric == "deadline_misses" else "Difference in cues/min"
        )
        ax.set_title(metric.replace("_", " "))
    fig.suptitle("Paired 95% template bootstrap intervals — synthetic mixture only")
    fig.tight_layout()
    save_figure(fig, figure_dir, "paired_intervals")

    fig, axes = plt.subplots(1, 2, figsize=(11, 5.5))
    ablations = [
        r
        for r in summaries
        if r["system"].startswith("C_no_") or r["system"] in ("C_stage1", "C_stage2", "C_raw")
    ]
    for ax, metric, title in zip(
        axes,
        ("deadline_misses", "alerts_per_min"),
        ("Change in missed/late hazards", "Change in cues/min"),
        strict=True,
    ):
        values = [r[metric] - by_system["C"][metric] for r in ablations]
        ax.barh(range(len(ablations)), values, color="#64748b")
        ax.set_yticks(range(len(ablations)), [r["system"].replace("C_", "") for r in ablations])
        ax.axvline(0, color="#111827", linewidth=0.8)
        ax.set_title(title)
    fig.suptitle("Synthetic ablations versus C; zero means no aggregate change")
    fig.tight_layout()
    save_figure(fig, figure_dir, "ablations")

    calibration = read_rows(output / "calibration.csv")
    cal_summary = []
    for split in ("development", "validation", "heldout"):
        subset = [r for r in calibration if r["split"] == split and r["n_observations"] != "0"]
        n = sum(int(r["n_observations"]) for r in subset)
        cal_summary.append(
            {
                "split": split,
                "n_observations": n,
                **{
                    key: sum(float(r[key]) * int(r["n_observations"]) for r in subset) / n
                    for key in ("raw_brier", "calibrated_brier")
                },
            }
        )
    write_csv(output / "calibration_summary.csv", cal_summary)
    family_calibration = []
    for family in FAMILIES:
        subset = [
            r
            for r in calibration
            if r["split"] == "heldout" and r["family"] == family and int(r["n_observations"]) > 0
        ]
        n = sum(int(r["n_observations"]) for r in subset)
        family_calibration.append(
            {
                "family": family,
                "n_observations": n,
                **{
                    key: sum(float(r[key]) * int(r["n_observations"]) for r in subset) / n
                    for key in ("raw_brier", "calibrated_brier")
                },
            }
        )
    write_csv(output / "heldout_family_calibration.csv", family_calibration)
    fig, ax = plt.subplots(figsize=(7, 4))
    for offset, key, color in (
        (-0.17, "raw_brier", "#64748b"),
        (0.17, "calibrated_brier", "#b45309"),
    ):
        ax.bar(
            np.arange(3) + offset,
            [r[key] for r in cal_summary],
            width=0.34,
            label=key.replace("_", " "),
            color=color,
        )
    ax.set_xticks(range(3), ("Development (fit)", "Validation", "Held-out"))
    ax.set_ylabel("Observation-correctness Brier score (lower is better)")
    ax.set_title("Synthetic calibration; not hazard probability")
    ax.legend()
    fig.tight_layout()
    save_figure(fig, figure_dir, "calibration")

    report = [
        "# Synthetic research engine results",
        "",
        "200 generated sequences; 50 development, 50 validation, 100 held-out. "
        "Ten reused scenario templates; 21 variants, 4200 total replay runs. "
        "No real recordings or human participants.",
        "",
        "## Held-out defaults",
        "",
        "| System | Precision | Recall | Missed | Missed/late | Redundant cues | Cues/min |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name in ("A", "B", "C"):
        row = by_system[name]
        report.append(
            f"| {name} | {row['precision']:.3f} | {row['recall']:.3f} | "
            f"{row['missed']} | {row['deadline_misses']} | {row['redundant_cues']} | "
            f"{row['alerts_per_min']:.2f} |"
        )
    report.extend(
        [
            "",
            "Precision counts direction-compatible physical cues; recall counts "
            "annotated hazard episodes. They have different units and are not combined "
            "into an F1 score. Missed/late includes all misses. Health status events "
            "are excluded from cue burden. Motor duty is logical proximity output only.",
            "",
            "## Development-selected alternatives",
            "",
            f"A selected **{selected['A']}**, B selected **{selected['B']}** using only "
            "development sequences and the frozen lexicographic objective. "
            "All held-out sweep outcomes are retained; do not choose a new winner from them.",
        ]
    )
    for name in selected.values():
        row = by_system[name]
        report.append(
            f"- {name}: {row['deadline_misses']} missed/late, {row['missed']} missed, "
            f"{row['alerts_per_min']:.2f} cues/min, precision {row['precision']:.3f}."
        )
    report.extend(["", "## Error analysis and unsuccessful components", ""])
    for family in FAMILIES:
        values = {r["system"]: r for r in family_summary if r["family"] == family}
        report.append(
            f"- {family}: missed/late A={values['A']['deadline_misses']}, "
            f"B={values['B']['deadline_misses']}, C={values['C']['deadline_misses']}; "
            f"C false cues={values['C']['false_cues']}."
        )
    report.extend(["", "Ablations (same held-out input, no retuning):", ""])
    for row in ablations:
        delta = row["deadline_misses"] - by_system["C"]["deadline_misses"]
        burden = row["alerts_per_min"] - by_system["C"]["alerts_per_min"]
        report.append(
            f"- {row['system']}: missed/late change {delta:+d}; cues/min change {burden:+.2f}."
        )
    report.extend(
        [
            "",
            "A zero or adverse ablation change does not demonstrate that a feature "
            "is useful. Several terms may be dominated by urgency overrides or correlated "
            "inputs. Calibration is fitted to synthetic observation correctness, "
            "not hazards; report per-family failures before any deployment.",
            "",
            "## Calibration",
            "",
        ]
    )
    for row in cal_summary:
        report.append(
            f"- {row['split']}: raw Brier {row['raw_brier']:.4f}; "
            f"calibrated {row['calibrated_brier']:.4f} ({row['n_observations']} observations)."
        )
    report.extend(
        [
            "",
            "## Computational cost",
            "",
            "Per-step wall time includes risk, health checks and scheduling; excludes "
            "perception, recording IO, transport and user response. Values below are the "
            "median across sequences of each sequence's p95 step time (not a pooled p95). "
            "Runs are serial and timing is host/load/order dependent, not a real-time bound.",
        ]
    )
    for name in ("A", "B", "C"):
        report.append(f"- {name}: {by_system[name]['median_sequence_step_p95_us']:.2f} µs.")
    report.extend(
        [
            "",
            "## Statistical scope and limitations",
            "",
            "paired_template_intervals.csv uses 4000 seeded paired bootstrap resamples "
            "of ten template-family mean differences. Seeds within a template are averaged "
            "before resampling. These intervals describe sensitivity to this artificial "
            "template mixture; templates are hand-designed, not a random real-world sample. "
            "No p-values, clinical noninferiority claim or frame-level independent-subject "
            "analysis is made. Conditional latency excludes misses and must be read alongside "
            "miss/deadline counts. Observations have oracle identities/classes/context and "
            "noisy ground-truth-derived velocities: this is a scheduler test, not a "
            "perception or tracking benchmark. All variants saw exactly the same input hash.",
            "",
            "The ten templates are reused across splits: this tests new generator seeds, "
            "not unseen environment classes. Poor-depth and camera-motion families expose "
            "shift, but are not external-distribution validation. No lightweight learned "
            "prioritization or personalization was trained. Real sensor/transport failure "
            "handling, user recognition, ethics approval and hardware measurements remain open.",
            "",
            "See docs/RESEARCH_ENGINE_METHODS.md for formulas, annotation definitions, "
            "feature-ablation scope and dataset acquisition gates.",
        ]
    )
    (output / "REPORT.md").write_text("\n".join(report) + "\n")
    artifact_names = [
        "heldout_summary.csv",
        "development_selection.json",
        "paired_template_intervals.csv",
        "family_summary.csv",
        "calibration_summary.csv",
        "heldout_family_calibration.csv",
        "REPORT.md",
    ]
    artifacts = [
        *(output / name for name in artifact_names),
        *figure_dir.glob("*.png"),
        *figure_dir.glob("*.pdf"),
    ]
    (output / "analysis_provenance.json").write_text(
        json.dumps(
            {
                "analysis_script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "evaluation_provenance_sha256": hashlib.sha256(
                    (output / "provenance.json").read_bytes()
                ).hexdigest(),
                "artifacts": {
                    str(p.relative_to(output)): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in sorted(artifacts)
                },
            },
            indent=2,
        )
        + "\n"
    )
    print("\n".join(report[:16]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/research_engine"))
    analyze(parser.parse_args().output)
