"""Replayable CLI with JSON provenance and raw simulator output."""

import argparse
import hashlib
import json
import platform
from dataclasses import asdict
from pathlib import Path

import numpy as np

from echotouch import __version__
from echotouch.config import Config
from echotouch.input import load_recording, save_recording
from echotouch.pipeline import run
from echotouch.synthetic import Obstacle, Scene, SyntheticSource


def source_digest() -> str:
    digest = hashlib.sha256()
    for path in sorted(Path(__file__).parent.glob("*.py")):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--frames", type=int, default=60)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument(
        "--scenario",
        choices=("approach", "retreat", "empty", "multiple", "dropout", "noisy"),
        default="approach",
    )
    parser.add_argument("--recording", type=Path, help="Replay registered RGB-D NPZ")
    parser.add_argument("--save-recording", type=Path)
    parser.add_argument("--output", type=Path, help="Full JSON report (otherwise stdout)")
    args = parser.parse_args()
    config = Config.load(args.config) if args.config else Config()
    obstacles = {
        "retreat": (Obstacle(3, 1, 0.5),),
        "empty": (),
        "multiple": (Obstacle(0, 3, -0.5), Obstacle(3, 1, 0.5)),
    }.get(args.scenario, (Obstacle(),))
    scene = Scene(
        frames=args.frames,
        seed=args.seed,
        obstacles=obstacles,
        dropout_probability=1.0 if args.scenario == "dropout" else 0.0,
        noise_std_m=0.03 if args.scenario == "noisy" else 0.0,
    )
    frames = list(load_recording(args.recording) if args.recording else SyntheticSource(scene))
    if args.save_recording:
        args.save_recording.parent.mkdir(parents=True, exist_ok=True)
        save_recording(args.save_recording, frames)
    result = run(frames, config)
    input_hash = hashlib.sha256()
    for frame in frames:
        input_hash.update(np.asarray(frame.timestamp_s, dtype="<f8").tobytes())
        for array in (frame.rgb, frame.depth_m, frame.confidence):
            input_hash.update(str((array.shape, array.dtype.str)).encode())
            input_hash.update(array.tobytes())
    report = {
        "schema_version": 1,
        "system": "A_distance_threshold",
        "software_version": __version__,
        "source_sha256": source_digest(),
        "input_sha256": input_hash.hexdigest(),
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "platform": platform.platform(),
            "machine": platform.machine(),
        },
        "config": config.to_dict(),
        "scene": asdict(scene) if not args.recording else None,
        "input_kind": "recorded_rgbd" if args.recording else "synthetic",
        "frame_count": result.frame_count,
        "alert_count": len(result.alerts),
        "status_count": len(result.status),
        "scheduler_timing_ns": {
            "samples": result.scheduler_ns,
            "median": float(np.median(result.scheduler_ns)),
            "p95": float(np.percentile(result.scheduler_ns, 95)),
            "scope": "schedule() only; Python wall clock; includes cold first call",
        },
        "alerts": [asdict(a) for a in result.alerts],
        "status": [asdict(s) for s in result.status],
        "pulses": [asdict(p) for p in result.simulator.events],
        "motor_samples": [
            {"timestamp_s": f.timestamp_s, "intensities": result.simulator.state_at(f.timestamp_s)}
            for f in frames
        ],
    }
    encoded = json.dumps(report, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded)
        print(
            json.dumps(
                {
                    "output": str(args.output),
                    "frames": result.frame_count,
                    "alerts": len(result.alerts),
                    "status": len(result.status),
                }
            )
        )
    else:
        print(encoded, end="")


if __name__ == "__main__":
    main()
