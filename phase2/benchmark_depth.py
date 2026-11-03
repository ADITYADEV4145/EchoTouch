"""Local CPU microbenchmark of corrected sector reduction, not a device benchmark."""

import argparse
import json
import platform
from pathlib import Path
from time import perf_counter_ns

import numpy as np

from echotouch.config import Config
from echotouch.input import Frame
from echotouch.perception import observe


def benchmark() -> dict:
    rows = []
    config = Config()
    for height, width in ((12, 16), (240, 320), (480, 640)):
        frame = Frame(
            0,
            np.zeros((height, width, 3), np.uint8),
            np.full((height, width), 3.0, np.float32),
            np.ones((height, width), np.float32),
        )
        observe(frame, config)
        samples = []
        for _ in range(30):
            start = perf_counter_ns()
            observe(frame, config)
            samples.append(perf_counter_ns() - start)
        rows.append(
            {
                "shape": [height, width],
                "samples_ns": samples,
                "median_ms": float(np.median(samples) / 1e6),
                "p95_ms": float(np.percentile(samples, 95) / 1e6),
            }
        )
    return {
        "scope": "observe only, one warmup, 30 calls per shape, uniform synthetic depth",
        "physical_hardware_test": False,
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "platform": platform.platform(),
        },
        "config": config.to_dict(),
        "measurements": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    output = parser.parse_args().output
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x") as stream:
        json.dump(benchmark(), stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(output)


if __name__ == "__main__":
    main()
