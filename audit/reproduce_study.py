"""Rerun the frozen experiment into a separate local directory and compare endpoints."""

import argparse
import csv
import importlib.util
import io
import json
from contextlib import redirect_stdout
from pathlib import Path

from audit.probes import RESULTS, ROOT, file_hash, frozen_hashes
from echotouch.research.study import run_study


def csv_rows(path: Path, exclude: set[str]) -> list[dict]:
    with path.open() as stream:
        return [
            {k: v for k, v in row.items() if k not in exclude} for row in csv.DictReader(stream)
        ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to((ROOT / "audit/local").resolve()) or output.exists():
        parser.error("output must be a new directory beneath audit/local/")
    before = frozen_hashes()
    provenance = run_study(ROOT / "configs/research_engine.json", output)
    specification = importlib.util.spec_from_file_location(
        "audit_analysis", ROOT / "scripts/analyze_research.py"
    )
    analysis = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(analysis)
    with redirect_stdout(io.StringIO()):
        analysis.analyze(output)
    ignored = {"step_median_us", "step_p95_us"}
    metrics_match = csv_rows(output / "metrics.csv", ignored) == csv_rows(
        RESULTS / "metrics.csv", ignored
    )
    analysis_checks = {}
    for name in (
        "heldout_summary.csv",
        "family_summary.csv",
        "calibration_summary.csv",
        "heldout_family_calibration.csv",
        "paired_template_intervals.csv",
    ):
        analysis_checks[name] = csv_rows(
            output / name, {"median_sequence_step_p95_us"}
        ) == csv_rows(RESULTS / name, {"median_sequence_step_p95_us"})
    deterministic_artifacts = {
        name: file_hash(output / name) == file_hash(RESULTS / name)
        for name in (
            "inputs.jsonl.gz",
            "annotations.jsonl.gz",
            "calibrator.json",
            "effective_configs.json",
        )
    }
    source_unchanged = frozen_hashes() == before
    if (
        not metrics_match
        or not all(analysis_checks.values())
        or not all(deterministic_artifacts.values())
        or not source_unchanged
    ):
        raise RuntimeError("reproduction mismatch; do not replace original evidence")
    report = {
        "audited_commit": "0e42db363b13fcf4f29020bd0212daa48952d1a8",
        "kind": "same-implementation computational replication, not independent method validation",
        "sequences": provenance["sequences"],
        "runs": provenance["runs"],
        "variants": provenance["variants"],
        "environment": provenance["environment"],
        "non_timing_metric_rows_identical": metrics_match,
        "analysis_tables_non_timing_identical": analysis_checks,
        "deterministic_artifact_hashes_identical": deterministic_artifacts,
        "frozen_research_files_unchanged": source_unchanged,
        "figures_regenerated": len(list((output / "figures").glob("*.png"))) == 6,
        "figure_limit": "figure data/tables repeat; no PDF metadata or visual identity assertion",
        "timing_limit": "new wall timings vary; original measurements and hashes retained",
    }
    target = ROOT / "audit/evidence/reproduction.json"
    target.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Reproduced {provenance['runs']} runs without changing archived results")


if __name__ == "__main__":
    main()
