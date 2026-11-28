"""Matched private RGB inputs, isolated model cases; latency evidence, not accuracy."""

import argparse
import csv
import hashlib
import json
import platform
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

from echotouch.live import LivePipeline
from echotouch.sensors.recording import replay
from echotouch.sensors.stream import process_usage
from echotouch.vision.backend import IsolatedDetector, ModelConfig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recording", type=Path, required=True)
    parser.add_argument("--models", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    rows = []
    cases = []
    for model_path in args.models:
        for threads in (1, 2):
            config = replace(ModelConfig.load(model_path), threads=threads, inference_timeout_s=2)
            entry = {"config": config.__dict__, "errors": [], "machine": platform.platform()}
            start = time.monotonic()
            worker = None
            try:
                worker = IsolatedDetector(config)
                pipe = LivePipeline(worker)
                for i, obs in enumerate(replay(args.recording)):
                    if i >= 45:
                        break
                    t = time.perf_counter_ns()
                    row = pipe.process(obs)
                    end = time.perf_counter_ns()
                    item = {
                        "case": f"{config.model_id}-t{threads}",
                        "frame_id": obs.rgb.sequence,
                        "input_sha256": row["perception"]["input_sha256"],
                        "total_ns": end - t,
                        **row["timing_ns"],
                    }
                    rows.append(item)
                    if row["perception"]["status"] != "ok":
                        entry["errors"].append(row["perception"]["status"])
                entry["worker"] = process_usage(worker.process.pid)
                entry["provenance"] = worker.provenance
            except Exception as exc:
                entry["errors"].append(f"{type(exc).__name__}: {exc}")
            finally:
                if worker:
                    worker.close()
            entry["elapsed_s"] = time.monotonic() - start
            case_rows = [v for v in rows if v["case"] == f"{config.model_id}-t{threads}"]
            entry["frames"] = len(case_rows)
            entry["timing_ms"] = {
                k: {
                    f"p{p}": float(np.percentile([r[k] / 1e6 for r in case_rows if k in r], p))
                    for p in (50, 90, 95, 99)
                }
                for k in {key for r in case_rows for key in r if key.endswith("_ns")}
            }
            cases.append(entry)
    with (args.output / "frames.csv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=sorted({k for r in rows for k in r}))
        writer.writeheader()
        writer.writerows(rows)
    report = {
        "schema": 1,
        "input_index_sha256": hashlib.sha256(
            (args.recording / "index.jsonl").read_bytes()
        ).hexdigest(),
        "cases": cases,
        "limits": (
            "45 correlated frames from one private recording; fixed case order, "
            "no accuracy labels; no statistical superiority claim"
        ),
    }
    (args.output / "summary.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
