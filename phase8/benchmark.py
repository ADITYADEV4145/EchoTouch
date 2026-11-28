"""Bounded worst-capacity synthetic compute smoke; no physical timing guarantee."""

import argparse
import json
import platform
import time
from pathlib import Path

import numpy as np

from echotouch.evidence import freeze_package
from echotouch.research.events import Snapshot, Track
from echotouch.research.intelligence import EvidenceFrame, HazardEngine
from echotouch.sensors.stream import process_usage


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    source = freeze_package(a.output)
    engine = HazardEngine()
    times = []
    max_pending = 0
    start = time.monotonic()
    cpu = time.process_time()
    for i in range(220):
        now = 1 + i * 0.05
        tracks = tuple(
            Track(str(j), ((j % 17 - 8) * 0.2, 1 + (j % 5) * 0.3), now, confidence=0.9)
            for j in range(128)
        )
        trace = engine.step(EvidenceFrame.synthetic(Snapshot(now, tracks, "sparse", True), str(i)))
        if i >= 20:
            times.append(trace["processing_ns"] / 1e6)
        max_pending = max(max_pending, trace["queue"]["pending"])
        if any(v > 0.5 + 1e-9 for v in trace["duty"]["reserved_per_motor_s"]):
            raise ValueError("duty violation")
    elapsed = time.monotonic() - start
    import os

    result = dict(
        machine=platform.platform(),
        source_digest=source,
        candidates=128,
        history_cap=32,
        warmup=20,
        frames=len(times),
        processing_ms={f"p{p}": float(np.percentile(times, p)) for p in (50, 90, 95, 99)},
        max_pending=max_pending,
        cpu_percent=100 * (time.process_time() - cpu) / elapsed,
        process=process_usage(os.getpid()),
        physical_output=False,
        scope=(
            "synthetic128-candidate CPU smoke, no real sensor/transport or hard real-time guarantee"
        ),
    )
    (a.output / "summary.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
