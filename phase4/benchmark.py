"""Recorded-data CPU profiling plus explicitly virtual transport/native firmware replay."""

import argparse
import hashlib
import json
import platform
import resource
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from time import perf_counter_ns

import numpy as np

from echotouch.edge.runtime import EdgeRuntime, Envelope, TimedDetector
from echotouch.edge.transport import MockLink, PatternHost
from echotouch.edge.wire import NativeWrist
from echotouch.vision.detector import YoloXNano
from echotouch.vision.recording import PNGRecording
from phase3.experiments import write_csv


def run(manifest, model, output):
    startup = perf_counter_ns()
    import cv2  # noqa: F401 -- initialization measured separately from per-frame preprocessing

    output.mkdir(parents=True, exist_ok=False)
    from phase4.provenance import snapshot

    snapshot(output)
    library = output / "wrist.so"
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-shared",
            "-fPIC",
            "firmware/core/wrist.cpp",
            "-o",
            str(library),
        ],
        check=True,
    )
    source = PNGRecording(manifest)
    now = [0]
    transitions = []
    core = NativeWrist(
        library.resolve(),
        lambda m, a: (
            transitions.append({"virtual_ms": now[0], "mask": m, "amplitude_code": a}) or 1
        ),
    )
    assert core.connect(1, authenticated=True)  # injected security, NOT real bonding
    link = MockLink(core)
    host = PatternHost(link.send, link.disconnect, 1)
    sha = "c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d"
    detector = TimedDetector(YoloXNano(model, sha))
    startup_ns = perf_counter_ns() - startup
    runtime = EdgeRuntime(source.camera, detector, host, link, lambda: now[0])
    samples, states, motion, count = defaultdict(list), defaultdict(int), defaultdict(int), 0
    iterator = iter(source)
    with (output / "trace.jsonl").open("x") as stream:
        while True:
            before = perf_counter_ns()
            try:
                frame = next(iterator)
            except StopIteration:
                break
            acquisition = perf_counter_ns() - before
            # Virtual capture clock follows recording offsets. CPU timings do NOT advance
            # this clock; this is no physical latency or throughput acceptance test.
            target = int(frame.timestamp_s * 1000)
            for ms in range(now[0] + 1, target + 1):
                now[0] = ms
                core.tick(ms)
            now[0] = target
            compute_start = perf_counter_ns()
            row = runtime.step(Envelope(frame, target, count))
            row.setdefault("timing_ns", {})["compute_total_ns"] = perf_counter_ns() - compute_start
            row.setdefault("timing_ns", {})["recording_acquisition_ns"] = acquisition
            for stage, ns in row["timing_ns"].items():
                samples[stage].append(ns / 1e6)
            states[row["state"]] += 1
            motion[row.get("motion", {}).get("state", "unavailable")] += 1
            stream.write(json.dumps(row) + "\n")
            count += 1
        # Verify host silence expires even with no new source calls.
        now[0] += 501
        host.tick(now[0])
        core.tick(now[0])
        assert core.mask == 0
    core.close()
    (output / "motor_transitions.json").write_text(json.dumps(transitions, indent=2))
    distributions = [
        {
            "stage": k,
            "n": len(v),
            "median_ms": float(np.median(v)),
            "p95_ms": float(np.percentile(v, 95)),
            "p99_ms": float(np.percentile(v, 99)),
            "max_ms": max(v),
        }
        for k, v in samples.items()
    ]
    write_csv(output / "latency.csv", distributions)
    # Partitioned detector stages overlap detector_total, which must not be added again.
    summary = {
        "kind": "recorded RGB-D CPU + virtual-clock native firmware/mock BLE",
        "frames": count,
        "states": dict(states),
        "motion_states": dict(motion),
        "guidance": "unavailable; body alignment/ground not verified",
        "hazard_accuracy": "unmeasured: no independent event labels",
        "optimization_conclusion": (
            "no optimization accepted without labeled perception/hazard comparison"
        ),
        "rss_peak_raw": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "rss_units": "bytes on macOS; KiB on Linux",
        "platform": platform.platform(),
        "python": sys.version,
        "model_sha256": sha,
        "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
        "firmware_source_sha256": hashlib.sha256(
            Path("firmware/core/wrist.cpp").read_bytes()
        ).hexdigest(),
        "transport": "mock only; injected authenticated session; physical latency unmeasured",
        "latency_caveat": (
            "wall-clock CPU distributions; virtual-clock freshness is separately "
            "tested; detector_total overlaps its three sub-stages; risk and "
            "scheduling combined"
        ),
        "target_board_tested": False,
        "motor_transition_count": len(transitions),
    }
    summary["initialization_ms"] = startup_ns / 1e6
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--manifest", type=Path, default=Path("data/phase3/tum-fr1-xyz-smoke-v2/manifest.json")
    )
    parser.add_argument("--model", type=Path, default=Path("data/phase3/yolox_nano.onnx"))
    parser.add_argument("--output", type=Path, required=True)
    a = parser.parse_args()
    run(a.manifest, a.model, a.output)
