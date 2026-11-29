"""Build this bounded Markdown manuscript, measured tables/figures and LaTeX/PDF.

Only the prose/equation/heading/figure/table forms used in paper.md are supported;
this is not a general Markdown renderer. No experiment or dependency mutation.
"""

import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
METHODS = [
    ("threshold", "Distance threshold"),
    ("fixed", "Fixed priority"),
    ("temporal", "Temporal threshold"),
    ("phase5_C_matched_budget", "Legacy adaptive"),
    ("risk_fixed", "Fixed risk"),
    ("risk_no_uncertainty", "Context risk"),
    ("risk_gated", "Uncertainty gated"),
    ("risk_same_score_no_gate", "Same score, no extra gate"),
    ("no_motion_gate", "No motion gate"),
    ("no_dedup", "No deduplication"),
]


def text(value):
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\~{}",
        "^": r"\^{}",
        "’": "'",
        "–": "--",
        "—": "---",
    }
    return "".join(replacements.get(c, c) for c in value)


def inline(value):
    parts = re.split(r"(\$[^$]+\$|`[^`]+`|https://[^\s]+)", value)
    out = []
    for part in parts:
        if part.startswith("$"):
            out.append(part)
        elif part.startswith("`"):
            out.append(r"\path{" + part[1:-1] + "}")
        elif part.startswith("https://"):
            url = part.rstrip(".,;")
            out.append(r"\url{" + url + "}" + text(part[len(url) :]))
        else:
            out.append(text(part))
    return "".join(out)


def measured():
    path = ROOT / "results/phase18_analysis_v2/baseline_table.csv"
    rows = {r["method"]: r for r in csv.DictReader(path.open())}
    if set(rows) != {m for m, _ in METHODS}:
        raise ValueError("unexpected methods")
    for r in rows.values():
        if int(r["hazards"]) != 160 or int(r["sequences"]) != 200:
            raise ValueError("unexpected denominator")
    lines = [
        r"\begin{table}[htbp]\centering\small",
        r"\caption{Held-out synthetic outcomes;160 hazard episodes per method. "
        r"Cues/min normalizes short sequences, not sustained deployment.}",
        r"\begin{tabular}{lrrrrr}\toprule",
        r"Method & Missed & Late & Missed+late & False cues & Cues/min\\\midrule",
    ]
    md = [
        "Table 1. Held-out synthetic outcomes; 160 hazard episodes per method.",
        "",
        "| Method | Missed | Late | Missed + late | False cues | Cues/min |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for method, label in METHODS:
        r = rows[method]
        values = [
            int(r["missed"]),
            int(r["late"]),
            int(r["missed"]) + int(r["late"]),
            int(r["false_cues"]),
            f"{float(r['alerts_per_min']):.2f}",
        ]
        lines.append(text(label) + " & " + " & ".join(map(str, values)) + r"\\")
        md.append("| " + " | ".join(map(str, [label, *values])) + " |")
    lines.extend([r"\bottomrule\end{tabular}\end{table}"])
    (HERE / "results_table.tex").write_text("\n".join(lines) + "\n")
    return rows, "\n".join(md)


def figures(rows):
    folder = HERE / "figures"
    folder.mkdir(exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "pdf.fonttype": 42,
        }
    )
    fig, ax = plt.subplots(figsize=(7, 2.8))
    ax.set(xlim=(0, 10), ylim=(0, 4))
    ax.axis("off")
    boxes = [
        (0.15, 2, 2.0, "Noisy synthetic\nobservations"),
        (2.7, 2, 2.0, "Evidence gates\nand risk score"),
        (5.2, 2, 2.0, "Scheduling and\nvirtual admission"),
        (7.7, 2, 2.0, "Accepted cues\nand outcomes"),
        (0.15, 0.3, 3.2, "Noiseless labels: evaluation only"),
        (4.1, 0.3, 5.6, "Separate pending gates: real depth, calibration, motors"),
    ]
    for x, y, width, label in boxes:
        ax.add_patch(Rectangle((x, y), width, 0.85, fill=False, edgecolor="0.2", lw=1))
        ax.text(x + width / 2, y + 0.425, label, ha="center", va="center", fontsize=8.5)
    for left, right in ((2.15, 2.7), (4.7, 5.2), (7.2, 7.7)):
        ax.add_patch(
            FancyArrowPatch(
                (left, 2.425), (right, 2.425), arrowstyle="->", mutation_scale=10, color="0.2"
            )
        )
    ax.annotate(
        "",
        xy=(8.7, 1.95),
        xytext=(1.75, 1.2),
        arrowprops={
            "arrowstyle": "->",
            "connectionstyle": "angle,angleA=90,angleB=180,rad=4",
            "color": "0.4",
            "linestyle": "--",
        },
    )
    ax.text(5.0, 3.35, "Measured scheduling study", ha="center", fontsize=10)
    fig.tight_layout(pad=0.4)
    for suffix in ("png", "pdf"):
        fig.savefig(folder / f"evidence-boundary.{suffix}", dpi=200, bbox_inches="tight")
    plt.close(fig)
    selected = ["fixed", "risk_fixed", "risk_same_score_no_gate", "risk_gated"]
    labels = ["B", "R", "U0", "U1"]
    fig, axes = plt.subplots(1, 3, figsize=(7, 3.1))
    x = range(4)
    missed = [int(rows[m]["missed"]) for m in selected]
    late = [int(rows[m]["late"]) for m in selected]
    axes[0].bar(x, missed, color="0.2", label="Complete miss")
    axes[0].bar(x, late, bottom=missed, color="0.8", edgecolor="0.35", label="Late")
    axes[0].set_ylim(0, 160)
    axes[0].set_ylabel("Hazard episodes (of 160)")
    axes[0].legend(frameon=False, fontsize=7, loc="upper right")
    for axis, key, ylabel in (
        (axes[1], "false_cues", "False accepted cues"),
        (axes[2], "alerts_per_min", "Accepted cues / minute"),
    ):
        values = [float(rows[m][key]) for m in selected]
        axis.bar(x, values, color=["0.7", "0.55", "0.4", "0.2"], edgecolor="0.3")
        axis.set_ylabel(ylabel)
        axis.set_ylim(0, max(values) * 1.23)
        for i, v in enumerate(values):
            axis.text(
                i,
                v + max(values) * 0.025,
                f"{v:.2f}" if key == "alerts_per_min" else str(int(v)),
                ha="center",
                fontsize=7,
            )
    for axis in axes:
        axis.set_xticks(list(x), labels, fontsize=6.5)
        axis.tick_params(axis="y", labelsize=8)
    fig.tight_layout(w_pad=1.1, rect=(0, 0.09, 1, 1))
    fig.text(
        0.5,
        0.015,
        "B: fixed priority   R: fixed risk   U0: same score, no extra gate   U1: uncertainty gated",
        ha="center",
        fontsize=7,
    )
    for suffix in ("png", "pdf"):
        fig.savefig(folder / f"policy-tradeoff.{suffix}", dpi=200, bbox_inches="tight")
    plt.close(fig)


def render(source, references):
    lines = source.splitlines()
    title = lines[0][2:]
    body = "\n".join(lines[5:])
    abstract, body = body.split("## 1. Introduction", 1)
    abstract = abstract.replace("## Abstract", "").strip()
    abstract, keywords = abstract.split("Keywords:", 1)
    output = [
        r"\documentclass[11pt,letterpaper]{article}",
        r"\usepackage[T1]{fontenc}",
        r"\usepackage[margin=0.95in]{geometry}\usepackage{amsmath,amssymb,booktabs,graphicx}",
        r"\usepackage{microtype}\usepackage[hidelinks]{hyperref}\usepackage{xurl}",
        r"\setlength{\emergencystretch}{2em}\setlength{\parskip}{0.2em}",
        r"\title{" + text(title) + "}",
        r"\author{Aditya Punjani\\University of Wisconsin--Madison}",
        r"\date{Initial research draft --- November 29, 2026\\Not submitted}",
        r"\begin{document}\maketitle\begin{abstract}",
        inline(abstract.strip()),
        r"\end{abstract}\noindent\textbf{Keywords:} " + inline(keywords.strip()),
        r"\section{Introduction}",
    ]
    declarations = False
    for block in re.split(r"\n\s*\n", body.strip()):
        block = block.strip()
        if block.startswith("$$"):
            output.append(r"\[" + block[2:-2].strip() + r"\]")
        elif block.startswith("### "):
            title = re.sub(r"^\d+\.\d+\s+", "", block[4:])
            output.append(
                (r"\subsection*{" if declarations else r"\subsection{") + text(title) + "}"
            )
        elif block.startswith("## "):
            title = re.sub(r"^\d+\.\s+", "", block[3:])
            declarations = title == "Declarations"
            output.append((r"\section*{" if declarations else r"\section{") + text(title) + "}")
        elif block == "{{RESULTS_TABLE}}":
            output.append(r"\input{results_table.tex}")
        elif block.startswith("!["):
            m = re.fullmatch(r"!\[(.*)\]\(([^)]+)\)", block)
            if not m:
                raise ValueError("invalid figure")
            caption = re.sub(r"^Figure \d+\.\s*", "", m[1])
            path = str(Path(m[2]).with_suffix(".pdf"))
            output.append(
                r"\begin{figure}[htbp]\centering\includegraphics[width=\linewidth]{"
                + path
                + r"}\caption{"
                + inline(caption)
                + r"}\end{figure}"
            )
        else:
            output.append(inline(block))
    output.append(
        r"\begin{thebibliography}{9}\footnotesize\setlength{\itemsep}{2pt}\setlength{\parskip}{0pt}"
    )
    for ref in references:
        entry = f"{ref['authors']}, ``{ref['title']},'' "
        output.append(
            r"\bibitem{"
            + ref["id"]
            + "}"
            + text(entry)
            + r"\emph{"
            + text(ref["venue"])
            + "}, "
            + text(ref["details"])
            + f", {ref['year']}. "
            + r"\url{"
            + ref["url"]
            + "}"
        )
    output.append(r"\end{thebibliography}\end{document}")
    return "\n\n".join(output) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compile", action="store_true")
    a = parser.parse_args()
    rows, table_md = measured()
    figures(rows)
    source = (HERE / "paper.md").read_text()
    references = json.loads((HERE / "references.json").read_text())
    used = set(map(int, re.findall(r"\[(\d+)\]", source)))
    if used != {r["number"] for r in references}:
        raise ValueError("missing or unused reference")
    (HERE / "main.tex").write_text(render(source, references))
    reference_md = "\n\n## References\n\n" + "\n\n".join(
        f"[{r['number']}] {r['authors']}. {r['title']}. {r['venue']}, {r['details']}, "
        f"{r['year']}. {r['url']}"
        for r in references
    )
    (HERE / "draft.md").write_text(
        source.replace("{{RESULTS_TABLE}}", table_md) + reference_md + "\n"
    )
    if a.compile:
        build = ROOT / "tmp/pdfs/phase21-build"
        build.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["tectonic", "--keep-logs", "--outdir", str(build), "main.tex"],
            cwd=HERE,
            check=True,
            timeout=180,
        )
        destination = ROOT / "output/pdf/echotouch-initial-paper.pdf"
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(build / "main.pdf", destination)
    paths = [
        HERE / "paper.md",
        HERE / "references.json",
        HERE / "build.py",
        HERE / "main.tex",
        ROOT / "results/phase18_analysis_v2/baseline_table.csv",
        ROOT / "results/phase18_analysis_v2/summary.json",
        ROOT / "results/phase18_analysis_v2/calibration.json",
        ROOT / "configs/phase18/experiment.json",
        ROOT / "configs/phase8/policy.json",
        ROOT / "src/echotouch/research/risk.py",
        ROOT / "src/echotouch/research/scheduling.py",
        ROOT / "src/echotouch/research/intelligence.py",
        ROOT / "phase12/evaluate.py",
        ROOT / "phase18/calibration.py",
        ROOT / "docs/phase18/PROTOCOL.md",
    ]
    manifest = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    (HERE / "source_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(
        json.dumps(
            {
                "references": len(used),
                "methods": len(rows),
                "study_runs": 2400,
                "draft_words": len(source.split()),
                "new_experiments": False,
            }
        )
    )


if __name__ == "__main__":
    main()
