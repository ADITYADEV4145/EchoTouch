"""Append-only raw Astra observations; absent streams stay absent, never fabricated."""

import hashlib
import json
from pathlib import Path

import numpy as np

from echotouch.sensors.orbbec import Observation, Sample


class ObservationRecorder:
    def __init__(self, root, metadata):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=False)
        self.count = 0
        (self.root / "manifest.json").write_text(
            json.dumps({"schema": 1, "metadata": metadata}, indent=2)
        )

    def append(self, observation):
        arrays = {}
        meta = {
            "epoch": observation.epoch,
            "status": observation.status,
            "pairing": observation.pairing,
            "dropped": observation.dropped,
        }
        for name in ("rgb", "depth"):
            sample = getattr(observation, name)
            if sample is not None:
                arrays[name] = sample.image
                meta[name] = {
                    k: getattr(sample, k)
                    for k in ("host_s", "sequence", "device_s", "units_m", "clock_domain")
                }
        path = self.root / f"{self.count:08d}.npz"
        with path.open("xb") as stream:
            np.savez_compressed(stream, **arrays)
        meta.update(file=path.name, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        with (self.root / "index.jsonl").open("a") as index:
            index.write(json.dumps(meta, allow_nan=False) + "\n")
        self.count += 1


def replay(root):
    root = Path(root)
    if json.loads((root / "manifest.json").read_text())["schema"] != 1:
        raise ValueError("recording schema")
    previous = {}
    with (root / "index.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line)
            path = root / row["file"]
            if not path.resolve().is_relative_to(root.resolve()):
                raise ValueError("unsafe recording path")
            if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
                raise ValueError("recording hash")
            samples = {}
            with np.load(path, allow_pickle=False) as data:
                for name in ("rgb", "depth"):
                    if name in row:
                        sample = Sample(data[name], **row[name])
                        key = (row["epoch"], name)
                        if key in previous and sample.host_s <= previous[key]:
                            raise ValueError("recording disorder")
                        previous[key] = sample.host_s
                        samples[name] = sample
            yield Observation(
                samples.get("rgb"),
                samples.get("depth"),
                row["epoch"],
                row["status"],
                row["pairing"],
                row["dropped"],
            )
