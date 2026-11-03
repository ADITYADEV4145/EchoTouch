"""Synthetic post-detection geometry/tracking CPU timing; no inference benchmark."""

import argparse
import json
import platform
from pathlib import Path

import numpy as np

from echotouch.input import Frame
from echotouch.vision.contracts import CameraModel, Detection
from echotouch.vision.pipeline import PerceptionPipeline


def benchmark() -> dict:
    camera = CameraModel(320, 240, 300, 300, 160, 120, "synthetic-fixture-v1")
    pipeline = PerceptionPipeline(camera)
    detections = tuple(Detection((i * 30, 40, i * 30 + 20, 160), "person", 0.9) for i in range(10))
    samples = []
    for i in range(31):
        frame = Frame(
            i * 0.1,
            np.zeros((240, 320, 3), np.uint8),
            np.full((240, 320), 3.0, np.float32),
            np.ones((240, 320), np.float32),
        )
        result = pipeline.process(frame, detections)
        if i:
            samples.append(result.processing_ns)
    return {
        "evidence": "synthetic fixtures, post-detection CPU only; no real recordings or hardware",
        "scope": "320x240, ten provided boxes, unknown camera motion, one warmup, 30 samples",
        "excludes": ["detector inference", "recording IO", "scheduler", "BLE", "motors"],
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "platform": platform.platform(),
        },
        "samples_ns": samples,
        "median_ms": float(np.median(samples) / 1e6),
        "p95_ms": float(np.percentile(samples, 95) / 1e6),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    path = parser.parse_args().output
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        json.dump(benchmark(), stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(path)


if __name__ == "__main__":
    main()
