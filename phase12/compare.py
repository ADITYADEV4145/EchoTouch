"""Exact logical outputs/inputs and event outcomes; never compare noisy CPU durations."""

import argparse
from pathlib import Path

from echotouch.jsonio import read_json
from phase12.common import save


def compare(first, second):
    a, b = read_json(first / "summary.json"), read_json(second / "summary.json")
    checks = {
        "logical_trace_identical": a["logical_sha256"] == b["logical_sha256"],
        "heldout_metrics_identical": a["heldout"] == b["heldout"],
        "inputs_and_labels_identical": read_json(first / "inputs.json")
        == read_json(second / "inputs.json"),
        "episode_outcomes_identical": (first / "events.csv").read_bytes()
        == (second / "events.csv").read_bytes(),
    }
    if not all(checks.values()):
        raise ValueError(f"replay mismatch: {checks}")
    return {
        "schema": 1,
        "status": "PASS",
        "checks": checks,
        "scope": "same-host serialized synthetic replay; CPU timings excluded",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("first", type=Path)
    p.add_argument("second", type=Path)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    result = compare(a.first, a.second)
    if a.output:
        if a.output.exists():
            raise FileExistsError(a.output)
        save(a.output, result)
    print(result)


if __name__ == "__main__":
    main()
