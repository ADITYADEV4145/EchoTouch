"""Initialize hardware-test ledgers and verify evidence structure; never invent runs."""

import argparse
import hashlib
import json
import math
from pathlib import Path


def new_ledger(suite: dict) -> dict:
    return {
        "schema_version": 1,
        "kind": "hardware verification ledger",
        "physical_tests_performed": False,
        "run_id": None,
        "operator": None,
        "device_id": None,
        "hardware_revision": None,
        "os_image": None,
        "runtime_versions": None,
        "instrument_calibration": None,
        "tests": [
            {
                "id": test["id"],
                "status": "not_run",
                "evidence_kind": "none",
                "measurements": {},
                "approved_criteria": {},
                "criteria_review_id": None,
                "failure_reason": None,
                "artifacts": [],
                "notes": "No physical device or instrument measurement was made.",
            }
            for test in suite["tests"]
        ],
    }


def validate(suite: dict, ledger: dict, base: Path) -> dict:
    """Validate provenance/criteria structure, NOT evidence authenticity or physical safety."""
    definitions = {test["id"]: test for test in suite["tests"]}
    if len(definitions) != len(suite["tests"]):
        raise ValueError("duplicate suite IDs")
    rows = ledger["tests"]
    if len(rows) != len(definitions) or {row["id"] for row in rows} != set(definitions):
        raise ValueError("test coverage/IDs do not match suite")
    counts = {s: 0 for s in ("not_run", "blocked", "pass", "fail")}
    performed = False
    for row in rows:
        status = row["status"]
        if status not in counts:
            raise ValueError("invalid status")
        counts[status] += 1
        if status in ("not_run", "blocked"):
            if row["evidence_kind"] not in ("none", "simulation"):
                raise ValueError("unperformed test cannot assert physical evidence")
            if row["measurements"]:
                raise ValueError("unperformed test must not contain measured outcomes")
            continue
        performed = True
        if row["evidence_kind"] != "physical":
            raise ValueError("a physical pass/fail cannot derive from simulation")
        required_metadata = (
            "run_id",
            "operator",
            "device_id",
            "hardware_revision",
            "os_image",
            "runtime_versions",
            "instrument_calibration",
        )
        if not all(ledger.get(key) for key in required_metadata):
            raise ValueError("physical run metadata incomplete")
        required = definitions[row["id"]]["required_measurements"]
        measured = row["measurements"]
        if status == "pass" and not set(required) <= measured.keys():
            raise ValueError("missing required measurements")
        if status == "fail" and not row.get("failure_reason"):
            raise ValueError("failed runs need an explicit failure reason")
        for key in measured:
            value = measured[key]
            if type(value) not in (float, int) or not math.isfinite(value):
                raise ValueError("measurements must be finite numbers")
        criteria = row["approved_criteria"]
        if not row.get("criteria_review_id") or not criteria or not row["artifacts"]:
            raise ValueError("missing reviewed criteria or physical artifacts")
        # Require a reviewed criterion for each required endpoint; no cherry-picking.
        if set(criteria) != set(required):
            raise ValueError("criteria must cover every required measurement")
        satisfies = set(required) <= measured.keys()
        for key, rule in criteria.items():
            comparator, limit = rule["op"], rule["limit"]
            if type(limit) not in (int, float) or not math.isfinite(limit):
                raise ValueError("criterion must have a finite numeric limit")
            if comparator not in ("le", "ge", "eq"):
                raise ValueError("unknown comparator")
            if key not in measured:
                continue  # failed hardware runs may terminate before all measurements
            value = measured[key]
            satisfies &= {"le": value <= limit, "ge": value >= limit, "eq": value == limit}[
                comparator
            ]
        if status == "pass" and not satisfies:
            raise ValueError("reported outcome contradicts approved criteria")
        for artifact in row["artifacts"]:
            relative = Path(artifact["path"])
            path = (base / relative).resolve()
            if relative.is_absolute() or not path.is_relative_to(base.resolve()):
                raise ValueError("artifact must remain inside the run directory")
            if hashlib.sha256(path.read_bytes()).hexdigest() != artifact["sha256"]:
                raise ValueError("artifact hash mismatch")
    if ledger.get("physical_tests_performed") is not performed:
        raise ValueError("physical-run flag inconsistent with results")
    return {
        "counts": counts,
        "physical_tests_performed": performed,
        "scope": "structure/hash/criteria validation only, not physical authenticity or safety",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("init", "validate"))
    parser.add_argument("--suite", type=Path, default=Path("deployment/bench_suite.json"))
    parser.add_argument("--ledger", type=Path, required=True)
    args = parser.parse_args()
    suite = json.loads(args.suite.read_text())
    if args.action == "init":
        if args.ledger.exists():
            parser.error("refusing to overwrite an existing ledger")
        args.ledger.parent.mkdir(parents=True, exist_ok=True)
        args.ledger.write_text(json.dumps(new_ledger(suite), indent=2) + "\n")
    result = validate(suite, json.loads(args.ledger.read_text()), args.ledger.parent)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
