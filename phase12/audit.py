"""Audit every upstream acceptance entry without silently upgrading its evidence."""

import argparse
from collections import Counter
from pathlib import Path

from echotouch.jsonio import read_json
from phase12.common import save, sha
from phase12.evaluate import write_csv

STATUSES = {"PASS", "FAIL", "NOT TESTED", "BLOCKED", "NOT APPLICABLE"}


def normalize(status):
    status = status.upper()
    if status in STATUSES:
        return status
    if status.startswith("PASS"):
        return "PASS"
    if status in ("UNAVAILABLE", "NOT ESTABLISHED"):
        return "BLOCKED"
    if status.startswith("NOT "):
        return "NOT TESTED"
    raise ValueError(f"unknown acceptance status: {status}")


def audit(output):
    output.mkdir(parents=True, exist_ok=False)
    rows = []
    for phase in range(6, 12):
        path = Path(f"docs/phase{phase}/evidence/acceptance.json")
        if not path.exists():
            rows.append(
                {
                    "requirement": f"phase{phase}:missing_acceptance",
                    "implementation_status": "FAIL",
                    "source": str(path),
                    "owner_next_action": "research lead: restore evidence",
                }
            )
            continue
        data = read_json(path)
        entries = (
            data if isinstance(data, list) else [dict(v, gate=k) for k, v in data["checks"].items()]
        )
        for entry in entries:
            evidence = entry.get("evidence", entry.get("evidence_or_limit", ""))
            rows.append(
                {
                    "requirement": f"phase{phase}:" + entry["gate"],
                    "implementation_status": normalize(entry["status"]),
                    "original_status": entry["status"],
                    "automated_test_evidence": "Historical report; not a fresh rerun",
                    "hardware_test_evidence": "Historical source only; no current requalification",
                    "performance_evidence": evidence,
                    "remaining_risk": "Scope/provenance must be read before qualification",
                    "owner_next_action": "systems lead: preserve failures, attach fresh receipts",
                    "source": str(path),
                    "source_sha256": sha(path),
                }
            )
    write_csv(output / "upstream_acceptance.csv", rows)
    report = {
        "schema": 1,
        "entries": len(rows),
        "statuses": dict(Counter(r["implementation_status"] for r in rows)),
        "rows": rows,
        "scope": "Historical acceptance; PASS is evidence-limited, not new hardware evidence",
    }
    save(output / "upstream_acceptance.json", report)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    report = audit(a.output)
    print(report["statuses"])


if __name__ == "__main__":
    main()
