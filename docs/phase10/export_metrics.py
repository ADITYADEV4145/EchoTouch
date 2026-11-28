"""Regenerate public latency CSV from measured JSON, without recomputing timings."""

import argparse
import csv
import json
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--synthetic", type=Path, default=Path("results/phase10_integrated_v1/summary.json")
    )
    p.add_argument(
        "--recorded", type=Path, default=Path("docs/phase10/evidence/recorded-replay.json")
    )
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    synthetic = json.loads(a.synthetic.read_text())["baseline_latency_ms"]
    recorded = json.loads(a.recorded.read_text())["latency_ms"]
    with a.output.open("x") as stream:
        w = csv.DictWriter(stream, fieldnames=["scope", "stage", "n", "p50_ms", "p95_ms", "p99_ms"])
        w.writeheader()
        for scope, data in (("synthetic_native", synthetic), ("recorded_cpu", recorded)):
            for stage, value in data.items():
                w.writerow(
                    dict(
                        scope=scope,
                        stage=stage,
                        n=value["n"],
                        p50_ms=value["p50"],
                        p95_ms=value["p95"],
                        p99_ms=value["p99"],
                    )
                )


if __name__ == "__main__":
    main()
