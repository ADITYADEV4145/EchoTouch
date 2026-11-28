"""Isolated host component timings and native ACK exports, not sensor/actuator latency."""

import argparse
import time
from pathlib import Path

from echotouch.jsonio import read_json
from echotouch.research.events import Snapshot, Track
from echotouch.research.risk import assess
from echotouch.research.scheduling import EventScheduler, SchedulerConfig
from echotouch.vision.contracts import CameraMotion, Detection
from echotouch.vision.depth import BoxObservation
from echotouch.vision.tracking import Tracker
from phase12.common import environment, save
from phase12.evaluate import write_csv
from phase12.profile import quantiles


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--runtime", type=Path, required=True)
    a = p.parse_args()
    env = environment(
        a.output,
        {"samples": 200, "warmup": 20, "objects": 16},
        dataset="analytic component inputs",
        seed=12077,
    )
    tracker = Tracker()
    cfg = SchedulerConfig()
    scheduler = EventScheduler("C", cfg)
    rows = []
    for n in range(220):
        t = 1 + n * 0.05
        boxes = tuple(
            BoxObservation(
                Detection((i * 10 + 1, 10, i * 10 + 9, 30), "obstacle", 0.9),
                ((i - 8) * 0.1, 0.0, 2.0),
                0.05,
                1.0,
                40,
                "valid",
            )
            for i in range(16)
        )
        tracks = tuple(Track(str(i), ((i - 8) * 0.1, 2.0), t, confidence=0.9) for i in range(16))
        for stage, call in (
            ("tracking", lambda t=t, boxes=boxes: tracker.update(t, boxes, CameraMotion.UNKNOWN)),
            ("risk_scoring", lambda tracks=tracks: [assess(x, "sparse", 16, cfg) for x in tracks]),
            (
                "scheduler",
                lambda t=t, tracks=tracks: scheduler.step(Snapshot(t, tracks, "sparse", True)),
            ),
        ):
            start = time.perf_counter_ns()
            call()
            duration = (time.perf_counter_ns() - start) / 1e6
            if n >= 20:
                rows.append(
                    {
                        "stage": stage,
                        "sample": n - 20,
                        "duration_ms": duration,
                        "scope": "analytic host compute,16 objects",
                    }
                )
    write_csv(a.output / "component_raw.csv", rows)
    summary = {
        key: quantiles([r["duration_ms"] for r in rows if r["stage"] == key])
        for key in {r["stage"] for r in rows}
    }
    runtime = read_json(a.runtime)
    write_csv(
        a.output / "component_latencies.csv",
        [{"stage": key, "unit": "ms", "n": 200, **v} for key, v in summary.items()],
    )
    save(
        a.output / "summary.json",
        {
            "schema": 1,
            "source_sha256": env["source_sha256"],
            "component_ms": summary,
            "native_software_latencies": runtime["baseline_latency_ms"],
            "actual_rgb_capture_ms": None,
            "actual_depth_ms": None,
            "actual_ble_ms": None,
            "physical_actuation_ms": None,
            "power_w": None,
            "temperature_c": None,
            "scope": "Host analytic components and in-process native ACK; no hardware timing",
        },
    )
    print(summary)


if __name__ == "__main__":
    main()
