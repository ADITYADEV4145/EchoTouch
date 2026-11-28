"""Paired hazard-outcome transitions; no inference from aggregate count differences."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("events", type=Path)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    rows = list(csv.DictReader(a.events.open()))
    groups = {}
    for r in rows:
        if r["split"] == "heldout":
            groups.setdefault((r["sequence"], r["hazard_id"]), {})[r["method"]] = r["outcome"]
    result = {}
    for comparator in ["risk_no_uncertainty", "risk_same_score_no_gate"]:
        transitions = Counter(v[comparator] + " -> " + v["risk_gated"] for v in groups.values())
        result[comparator + "_to_risk_gated"] = dict(sorted(transitions.items()))
    a.output.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
