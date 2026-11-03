"""Analyze explicitly labelled instrument exports; no acquisition or hardware claims."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path


def number(row: dict, field: str) -> float:
    value = float(row[field])
    if not math.isfinite(value):
        raise ValueError(f"nonfinite {field}")
    return value


def summarize(kind: str, rows: list[dict]) -> dict:
    if not rows:
        raise ValueError("empty telemetry")
    if kind == "latency":
        if len({r["event_id"] for r in rows}) != len(rows) or any(not r["event_id"] for r in rows):
            raise ValueError("event IDs must be nonempty and unique")
        latencies = []
        for row in rows:
            capture = number(row, "capture_ms")
            if capture < 0:
                raise ValueError("negative capture time")
            if row["onset_ms"] == "":
                continue
            latency = number(row, "onset_ms") - capture
            if latency < 0:
                raise ValueError("onset precedes capture; check clock alignment")
            latencies.append(latency)
        ordered = sorted(latencies)
        p95 = None
        if ordered:
            index = (len(ordered) - 1) * 0.95
            lo, hi = math.floor(index), math.ceil(index)
            p95 = ordered[lo] + (ordered[hi] - ordered[lo]) * (index - lo)
        return {
            "events": len(rows),
            "missed_events": len(rows) - len(latencies),
            "latency_mean_ms": sum(latencies) / len(latencies) if latencies else None,
            "latency_p95_ms": p95,
            "latency_max_ms": max(latencies) if latencies else None,
            "interpretation": "conditional on physical onset; misses are separate, not zero",
        }
    times = [number(row, "t_s") for row in rows]
    if (
        times[0] < 0
        or len(times) < 2
        or any(b <= a for a, b in zip(times, times[1:], strict=False))
    ):
        raise ValueError("at least two increasing nonnegative sample times required")
    duration = times[-1] - times[0]
    if kind == "power":
        voltages = [number(row, "voltage_v") for row in rows]
        currents = [number(row, "current_a") for row in rows]
        if min(voltages) < 0 or min(currents) < 0:
            raise ValueError("negative supply values unsupported by this input-power analysis")
        watts = [v * a for v, a in zip(voltages, currents, strict=True)]
        if not all(math.isfinite(w) for w in watts):
            raise ValueError("power multiplication overflow")
        joules = sum(
            (watts[i] + watts[i - 1]) / 2 * (times[i] - times[i - 1]) for i in range(1, len(rows))
        )
        return {
            "samples": len(rows),
            "duration_s": duration,
            "max_sample_gap_s": max(b - a for a, b in zip(times, times[1:], strict=False)),
            "mean_power_w": joules / duration,
            "peak_power_w": max(watts),
            "energy_wh": joules / 3600,
            "min_input_v": min(voltages),
            "interpretation": (
                "trapezoidal sample integration; sampled peak is not analog transient peak"
            ),
        }
    if kind == "thermal":
        return {
            "samples": len(rows),
            "duration_s": duration,
            **{
                f"{component}_max_c": max(number(row, f"{component}_c") for row in rows)
                for component in ("ambient", "board", "case", "battery")
            },
            "interpretation": "sample maxima only; no automatic contact-safety assessment",
        }
    raise ValueError("unknown telemetry kind")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("latency", "power", "thermal"))
    parser.add_argument("--csv", required=True, type=Path)
    parser.add_argument("--evidence-kind", choices=("physical", "simulation"), required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with args.csv.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            parser.error("missing/duplicate CSV headers")
        rows = list(reader)
    result = {
        "run_id": args.run_id,
        "evidence_kind": args.evidence_kind,
        "source_sha256": hashlib.sha256(args.csv.read_bytes()).hexdigest(),
        "acquisition": "external, operator-labelled; authenticity not verified by this analyzer",
        "metrics": summarize(args.kind, rows),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(f"Analyzed {args.evidence_kind} {args.kind} samples: {args.output}")


if __name__ == "__main__":
    main()
