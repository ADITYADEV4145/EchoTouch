"""Prepare traceable review exports, references and manuscript tables from existing evidence.

This script never reruns experiments or changes their artifacts. Run from any directory
with the locked EchoTouch Python environment.
"""

import argparse
import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT / "docs" / "research"
PAPER = ROOT / "manuscript" / "latex"
RESULTS = ROOT / "results" / "research_engine"


def tex(value: str) -> str:
    replacements = {
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "ı": r"{\i}",
        "ü": r"\"{u}",
        "é": r"\'{e}",
        "–": "--",
        "—": "---",
    }
    return "".join(replacements.get(c, c) for c in str(value))


def read_csv(path: Path) -> list[dict]:
    with path.open() as stream:
        return list(csv.DictReader(stream))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def measured_source_digest(root: Path, ref: str | None = None) -> str:
    """Verify historical implementation without claiming it is the current source."""
    digest = hashlib.sha256()
    if ref is None:
        for path in sorted([*root.glob("src/**/*.py"), *root.glob("scripts/*.py")]):
            digest.update(str(path.relative_to(root)).encode())
            digest.update(path.read_bytes())
    else:
        require(re.fullmatch(r"[0-9a-f]{40}", ref) is not None, "use a full measured commit SHA")
        names = subprocess.check_output(
            ["git", "ls-tree", "-r", "--name-only", ref, "--", "src", "scripts"],
            cwd=root,
            text=True,
        ).splitlines()
        names = sorted(
            p for p in names if p.endswith(".py") and (p.startswith("src/") or p.count("/") == 1)
        )
        require(bool(names), "no measured sources in commit")
        for name in names:
            digest.update(name.encode())
            digest.update(subprocess.check_output(["git", "show", f"{ref}:{name}"], cwd=root))
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measured-source-ref", help="full historical implementation commit SHA")
    args = parser.parse_args()
    records = json.loads((REVIEW / "literature_register.json").read_text())["records"]
    required = {
        "id",
        "authors",
        "title",
        "year",
        "venue",
        "url",
        "read_level",
        "research_question",
        "hardware",
        "algorithm",
        "dataset",
        "participants",
        "metrics",
        "findings",
        "limitations",
        "relevance",
    }
    require(len({r["id"] for r in records}) == len(records), "duplicate literature IDs")
    PAPER.mkdir(exist_ok=True)
    (PAPER / "generated").mkdir(exist_ok=True)
    details, matrix, bibliography, bibtex = [], [], [], []
    matrix.extend(
        [
            "# Comparison matrix",
            "",
            "Read coverage is explicit; missing extraction does not mean a feature is absent.",
            "",
            "| ID | System/focus | Sensing/output | Decision method | Evaluation | Implication |",
            "|---|---|---|---|---|---|",
        ]
    )
    for r in records:
        require(required <= r.keys(), r["id"])
        require(r["url"].startswith("https://"), r["id"])
        require(all(r[key] for key in required), r["id"])
        authors = "; ".join(r["authors"])
        reference = f"{authors} ({r['year']}). {r['title']}. {r['venue']}"
        for key, label in (("volume", "vol."), ("issue", "issue"), ("pages", "pages/article")):
            if r.get(key):
                reference += f", {label} {r[key]}"
        reference += "."
        r["full_reference"] = reference
        details.extend(
            [
                f"## {r['id']}",
                "",
                reference,
                f"\n[Verified source]({r['url']})"
                + (f" · DOI: [{r['doi']}](https://doi.org/{r['doi']})" if r.get("doi") else ""),
                f"\nStatus: {r['publication_status']}. Coverage: {r['read_level']}.\n",
            ]
        )
        for key in (
            "research_question",
            "hardware",
            "algorithm",
            "dataset",
            "participants",
            "metrics",
            "findings",
            "limitations",
            "relevance",
        ):
            details.append(f"- **{key.replace('_', ' ').capitalize()}:** {r[key]}")
        details.append("")
        values = (
            r["id"],
            r["title"],
            r["hardware"],
            r["algorithm"],
            r["participants"],
            r["relevance"],
        )
        matrix.append(
            "| " + " | ".join(v.replace("|", "/").replace("\n", " ") for v in values) + " |"
        )
        link = "https://doi.org/" + r["doi"] if r.get("doi") else r["url"]
        bibliography.append(
            r"\bibitem{" + r["id"] + "} " + tex(reference) + r" \url{" + link + "}."
        )
        kind = (
            "article"
            if r.get("doi") and r["id"] not in ("wang2017", "zhang2026")
            else "inproceedings"
        )
        if r["id"] == "kozlov2026":
            kind = "misc"
        fields = {
            "author": " and ".join(r["authors"]),
            "title": "{" + r["title"] + "}",
            "year": str(r["year"]),
            "url": link,
            "journal" if kind == "article" else "booktitle": r["venue"],
        }
        for key in ("doi", "volume", "pages"):
            if r.get(key):
                fields[key] = str(r[key]).replace("-", "--") if key == "pages" else str(r[key])
        if r.get("issue"):
            fields["number"] = r["issue"]
        bibtex.append(
            "@"
            + kind
            + "{"
            + r["id"]
            + ",\n"
            + ",\n".join(
                "  "
                + k
                + " = {"
                + (v if k in {"url", "doi"} else tex(v).replace(r"\{", "{").replace(r"\}", "}"))
                + "}"
                for k, v in fields.items()
            )
            + "\n}\n"
        )
    fieldnames = list(records[0])
    for record in records:
        fieldnames.extend(k for k in record if k not in fieldnames)
    with (REVIEW / "literature_register.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(
            {k: "; ".join(v) if isinstance(v, list) else v for k, v in r.items()} for r in records
        )
    (REVIEW / "EVIDENCE_TABLE.md").write_text(
        ("# Structured paper extraction\n\n" + "\n".join(details)).rstrip() + "\n"
    )
    (REVIEW / "COMPARISON_MATRIX.md").write_text("\n".join(matrix) + "\n")
    (PAPER / "references.tex").write_text(
        r"\begin{thebibliography}{99}"
        + "\n"
        + "\n".join(bibliography)
        + "\n"
        + r"\end{thebibliography}"
        + "\n"
    )
    (PAPER / "references.bib").write_text("\n".join(bibtex))
    # Check immutable experiment/analysis artifacts before quoting any result.
    for manifest in ("provenance.json", "analysis_provenance.json"):
        evidence = json.loads((RESULTS / manifest).read_text())
        for name, expected in evidence["artifacts"].items():
            require(hashlib.sha256((RESULTS / name).read_bytes()).hexdigest() == expected, name)
    measurement = json.loads((RESULTS / "provenance.json").read_text())
    require(
        measured_source_digest(ROOT, args.measured_source_ref) == measurement["source_sha256"],
        "measured source changed; explicitly select the historical measured commit",
    )
    lock_bytes = (
        subprocess.check_output(["git", "show", f"{args.measured_source_ref}:uv.lock"], cwd=ROOT)
        if args.measured_source_ref
        else (ROOT / "uv.lock").read_bytes()
    )
    require(
        hashlib.sha256(lock_bytes).hexdigest() == measurement["lock_sha256"],
        "measured dependency lock changed",
    )
    for image in (PAPER / "images").glob("*.pdf"):
        require(image.read_bytes() == (RESULTS / "figures" / image.name).read_bytes(), image.name)
    summary = {r["system"]: r for r in read_csv(RESULTS / "heldout_summary.csv")}
    table = [
        r"\begin{tabular}{lrrrrrr}",
        r"\toprule",
        r"Policy & Cues/min & Missed & Late/missed & Precision & Recall & Latency (s)\\",
        r"\midrule",
    ]
    names = {
        "A": "A (2 m)",
        "B": "B (0.6 s)",
        "C": "C (stage 3)",
        "A_distance_3.0": "A (3 m; dev.)",
        "C_stage1": "C stage 1",
        "C_stage2": "C stage 2",
    }
    for key, label in names.items():
        r = summary[key]
        table.append(
            label
            + " & "
            + " & ".join(
                [
                    f"{float(r['alerts_per_min']):.2f}",
                    r["missed"],
                    r["deadline_misses"],
                    f"{float(r['precision']):.3f}",
                    f"{float(r['recall']):.3f}",
                    f"{float(r['mean_latency_s']):.3f}",
                ]
            )
            + r"\\"
        )
    table.extend([r"\bottomrule", r"\end{tabular}"])
    (PAPER / "generated" / "results_table.tex").write_text("\n".join(table) + "\n")
    # Preserve a separate manuscript provenance boundary; do not rewrite study manifests.
    files = [
        REVIEW / "literature_register.json",
        RESULTS / "heldout_summary.csv",
        RESULTS / "heldout_family_calibration.csv",
        RESULTS / "paired_template_intervals.csv",
        RESULTS / "provenance.json",
        RESULTS / "analysis_provenance.json",
    ]
    provenance = {
        "paper_count": len(records),
        "measurement_kind": "synthetic only",
        "inputs": {
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
        },
    }
    (PAPER / "generated" / "source_manifest.json").write_text(
        json.dumps(provenance, indent=2) + "\n"
    )
    print(
        f"Prepared {len(records)} verified literature entries and checked historical manuscript "
        f"result table; measured source: {args.measured_source_ref or 'current tree'}"
    )


if __name__ == "__main__":
    main()
