"""Host compute benchmarks; unavailable capture/physical stages remain null."""

import argparse
import os
import resource
import time
from pathlib import Path

import numpy as np

from echotouch.edge.runtime import TimedDetector
from echotouch.jsonio import read_json
from echotouch.research.events import Snapshot, Track
from echotouch.research.intelligence import EvidenceFrame, HazardEngine
from echotouch.sensors.stream import process_usage
from echotouch.vision.backend import ModelConfig
from echotouch.vision.detector import YoloXNano
from echotouch.vision.recording import PNGRecording
from phase12.common import environment, save, sha
from phase12.evaluate import write_csv


def quantiles(values):
    return {f"p{p}": float(np.percentile(values, p)) for p in (50, 90, 95, 99)}


def profile(output, recording=None):
    config = read_json("configs/phase12/experiment.json")
    model_cfg = ModelConfig.load("configs/phase7/yolox_nano_threads2.json") if recording else None
    model = (
        {"name": model_cfg.model_id, "sha256": model_cfg.sha256, "provider": model_cfg.provider}
        if model_cfg
        else None
    )
    env = environment(
        output,
        {"warmup": 20, "samples": 200, "candidates": 128},
        dataset={
            "origin": "synthetic compute"
            if not recording
            else "synthetic compute + private recorded RGB",
            "recording_sha256": sha(recording) if recording else None,
        },
        seed=12077,
        model=model,
        calibration=None,
    )
    engine = HazardEngine()
    rows = []
    pending = 0
    wall = time.monotonic()
    cpu = time.process_time()
    for i in range(220):
        t = 1 + i * 0.05
        tracks = tuple(
            Track(str(j), ((j % 17 - 8) * 0.2, 1 + (j % 5) * 0.3), t, confidence=0.9)
            for j in range(128)
        )
        result = engine.step(EvidenceFrame.synthetic(Snapshot(t, tracks, "sparse", True), str(i)))
        pending = max(pending, result["queue"]["pending"])
        if any(v > 0.5 + 1e-9 for v in result["duty"]["reserved_per_motor_s"]):
            raise RuntimeError("duty bound violated")
        if i >= 20:
            rows.append(
                {
                    "stage": "hazard_scheduler_virtual",
                    "sample": i - 20,
                    "duration_ms": result["processing_ns"] / 1e6,
                    "origin": "synthetic CPU",
                }
            )
    elapsed = time.monotonic() - wall
    cpu_percent = 100 * (time.process_time() - cpu) / elapsed
    stage_summary = {"hazard_scheduler_virtual": quantiles([r["duration_ms"] for r in rows])}
    if recording:
        detector = YoloXNano(
            Path(model_cfg.path),
            model_cfg.sha256,
            model_cfg.threshold,
            provider=model_cfg.provider,
            threads=model_cfg.threads,
            allow_cpu_fallback=False,
        )
        timed = TimedDetector(detector)
        # Explicit warmups outside measurement; same pinned model/preprocess/decode.
        for _ in range(2):
            timed.detect(np.zeros((480, 640, 3), np.uint8))
        samples = PNGRecording(Path(recording))
        iterator = iter(samples)
        for i in range(30):
            start = time.perf_counter_ns()
            try:
                frame = next(iterator)
            except StopIteration:
                break
            rows.append(
                {
                    "stage": "recorded_decode_not_capture",
                    "sample": i,
                    "duration_ms": (time.perf_counter_ns() - start) / 1e6,
                    "origin": "recorded CPU",
                }
            )
            timed.detect(frame.rgb)
            for key, duration in timed.last_timings.items():
                rows.append(
                    {
                        "stage": key.removesuffix("_ns"),
                        "sample": i,
                        "duration_ms": duration / 1e6,
                        "origin": "recorded CPU",
                    }
                )
        for key in {r["stage"] for r in rows}:
            stage_summary[key] = quantiles([r["duration_ms"] for r in rows if r["stage"] == key])
        del timed, detector
    write_csv(output / "raw_metrics.csv", rows)
    write_csv(
        output / "latencies.csv",
        [
            {"stage": key, "unit": "ms", "samples": sum(r["stage"] == key for r in rows), **v}
            for key, v in stage_summary.items()
        ],
    )
    summary = {
        "schema": 1,
        "source_sha256": env["source_sha256"],
        "stages_ms": stage_summary,
        "performance_smoke_limit_ms": config["performance_smoke_p99_ms"],
        "performance_smoke_status": "PASS"
        if stage_summary["hazard_scheduler_virtual"]["p99"] <= config["performance_smoke_p99_ms"]
        else "FAIL",
        "synthetic_cpu_percent": cpu_percent,
        "synthetic_wall_s": elapsed,
        "synthetic_processed_fps": 220 / elapsed,
        "process_usage": process_usage(os.getpid()),
        "peak_rss_raw": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "peak_rss_units": "bytes macOS / KiB Linux; not current RSS or endurance",
        "max_synthetic_pending": pending,
        "actual_rgb_capture_latency_ms": None,
        "actual_depth_latency_ms": None,
        "physical_actuation_latency_ms": None,
        "power_w": None,
        "temperature_c": None,
        "long_run_stability": "NOT TESTED",
        "physical_output": False,
        "scope": "Host software smoke, not target deadlines or physical latency",
    }
    save(output / "summary.json", summary)
    return summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--recording", type=Path)
    a = p.parse_args()
    status = profile(a.output, a.recording)["performance_smoke_status"]
    print(status)
    if status != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
