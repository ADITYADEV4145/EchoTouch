"""Bench-record completeness is not approval, observation authentication or gate release."""

import argparse
import json
from pathlib import Path

from echotouch.jsonio import read_json
from echotouch.runtime.config import reference_sha
from phase12.annotations import required_text, valid_hash

STATUSES = ("PASS", "FAIL", "BLOCKED", "NOT TESTED", "NOT APPLICABLE")
FIELDS = {
    "schema",
    "test_id",
    "status",
    "scope",
    "session_id",
    "assembly_id",
    "operator",
    "criteria_sha256",
    "instrument_ids",
    "raw_evidence_sha256",
    "expected",
    "observed",
    "timing_ms",
    "notes",
}


def validate_record(row):
    if set(row) != FIELDS or row["schema"] != 1 or row["status"] not in STATUSES:
        raise ValueError("exact bench record schema1/allowed status required; no approval fields")
    if not required_text(row["test_id"]) or row["scope"] not in ("physical", "simulation"):
        raise ValueError("test identity and explicit scope required")
    if not isinstance(row["instrument_ids"], list) or not isinstance(
        row["raw_evidence_sha256"], list
    ):
        raise ValueError("instrument/raw evidence lists required")
    if row["status"] in ("PASS", "FAIL"):
        if (
            not all(
                required_text(row[k])
                for k in ("session_id", "assembly_id", "operator", "expected", "observed", "notes")
            )
            or not valid_hash(row["criteria_sha256"])
            or not row["raw_evidence_sha256"]
            or not all(valid_hash(h) for h in row["raw_evidence_sha256"])
            or not row["instrument_ids"]
            or not all(required_text(v) for v in row["instrument_ids"])
            or type(row["timing_ms"]) not in (int, float)
            or not 0 <= row["timing_ms"] < float("inf")
        ):
            raise ValueError(
                "Claimed result requires criteria, assembly, instrument, "
                "raw evidence and measured timing"
            )
    else:
        if row["timing_ms"] is not None or row["observed"] is not None:
            raise ValueError("unperformed/blocked record cannot claim measured values")
    return row


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record", type=Path, required=True)
    a = p.parse_args()
    reference_sha(a.record)
    r = validate_record(read_json(a.record))
    print(
        json.dumps(
            {
                "status": r["status"],
                "schema_valid": True,
                "formal_approval_or_gate_granted": False,
                "scope": "record completeness only; human/instrument evidence not authenticated",
            }
        )
    )


if __name__ == "__main__":
    main()
