"""Evidence-based research prose and LaTeX tables, without predetermined conclusions."""

import argparse
import csv
from pathlib import Path

from echotouch.jsonio import read_json

NAMES = {
    "threshold": "Distance threshold",
    "fixed": "Fixed priority",
    "temporal": "Temporal threshold",
    "phase5_C_matched_budget": "Legacy Phase5 C",
    "risk_fixed": "Fixed risk",
    "risk_no_uncertainty": "Context risk (Stage2)",
    "risk_gated": "Uncertainty gated",
    "risk_same_score_no_gate": "Same score, no extra gate",
    "no_motion_gate": "No motion gate",
    "no_dedup": "No deduplication",
}


def report(study, analysis, output):
    output.mkdir(parents=True, exist_ok=False)
    s = read_json(analysis / "summary.json")
    raw = read_json(study / "summary.json")
    with (analysis / "baseline_table.csv").open() as stream:
        table = {r["method"]: r for r in csv.DictReader(stream)}
    methods = s["methods"]
    first = table[methods[0]]
    lines = [
        "# Phase18 measured synthetic replication",
        "",
        f"{raw['runs']} configuration runs over {raw['sequences']} sequences; "
        f"{s['heldout_sequences']} heldout sequences, {s['heldout_seed_blocks']} seed blocks, "
        f"{first['hazards']} hazard episodes per method. "
        "Known templates, not new real environments.",
        "",
        "| Method | Missed | Late | False cues | Cues/min |",
        "|---|---:|---:|---:|---:|",
    ]
    tex = [
        "\\begin{tabular}{lrrrr}\\toprule",
        "Method & Missed & Late & False cues & Cues/min\\\\\\midrule",
    ]
    for m in methods:
        r = table[m]
        values = [r["missed"], r["late"], r["false_cues"], f"{float(r['alerts_per_min']):.2f}"]
        lines.append("| " + NAMES[m] + " | " + " | ".join(values) + " |")
        tex.append(NAMES[m] + " & " + " & ".join(values) + "\\\\")
    tex.append("\\bottomrule\\end{tabular}")
    lines += [
        "",
        "Paired block differences (first minus comparator); conditional95% intervals:",
        "",
    ]
    text = []
    for key, r in s["comparisons"].items():
        delta = r["mean_difference"]
        ci = r["interval_95"]
        value = "undefined" if delta is None else f"{delta:.6f}"
        interval = "undefined" if ci is None else f"[{ci[0]:.6f}, {ci[1]:.6f}]"
        lines.append(f"- {key}: {r['metric']}, {value}, interval {interval}; {r['blocks']} blocks.")
        text.append(
            f"{key.replace('_', ' ')} ({r['metric'].replace('_', ' ')}): "
            f"{value}, interval {interval}."
        )
    lines += [
        "",
        "No confirmatory superiority decision is made. Miss and late outcomes remain separate; "
        "the historical23-versus20 adverse result is not replaced. Negative/guard-violating "
        "contrasts remain in the table. These conditional template findings do not establish "
        "real hazard accuracy, user recognition, mobility safety, accessibility benefit "
        "or alert fatigue reduction.",
        "",
        f"Failure database: {s['failure_cases_all_splits']} missed/late cases across all splits; "
        "cause candidates are inferred and overlapping, requiring independent review.",
        "",
        "Probability calibration concerns development-fitted estimates of synthetic measurement "
        "correctness, not heuristic risk, raw confidence or hazard probability. "
        "Real/hardware/participant "
        "metrics remain unavailable. No physical timing is inferred from virtual delivery.",
        "",
        "See protocol, raw traces, block metrics, coverage/deadline sensitivity and case evidence.",
    ]
    (output / "REPORT.md").write_text("\n".join(lines) + "\n")
    (output / "results_table.tex").write_text("\n".join(tex) + "\n")
    (output / "results_text.tex").write_text("\n".join(text) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--study", type=Path, required=True)
    p.add_argument("--analysis", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    report(a.study, a.analysis, a.output)


if __name__ == "__main__":
    main()
