"""Append-only raw Astra observations; absent streams stay absent, never fabricated."""

import hashlib
import json
from pathlib import Path

import numpy as np

from echotouch.sensors.orbbec import Observation, Sample


class ObservationRecorder:
    def __init__(
        self,
        root,
        metadata,
        *,
        compression="compressed",
        max_frames=300,
        max_bytes=256 * 1024 * 1024,
    ):
        if compression not in ("compressed", "none"):
            raise ValueError("recording compression must be compressed or none")
        if (
            type(max_frames) is not int
            or not 1 <= max_frames <= 1000000
            or type(max_bytes) is not int
            or max_bytes < 1024
        ):
            raise ValueError("positive bounded recording frame/byte limits required")
        self.compression, self.max_frames, self.max_bytes = compression, max_frames, max_bytes
        self.bytes_written = 0
        self.stopped_reason = None
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=False)
        self.count = 0
        (self.root / "manifest.json").write_text(
            json.dumps(
                {
                    "schema": 1,
                    "metadata": metadata,
                    "format": "npz",
                    "compression": compression,
                    "retention": {"max_frames": max_frames, "max_bytes": max_bytes},
                    "timestamp_policy": "original source clocks retained",
                },
                indent=2,
            )
        )
        self.bytes_written = (self.root / "manifest.json").stat().st_size
        if self.bytes_written > self.max_bytes:
            (self.root / "manifest.json").unlink()
            self.root.rmdir()
            raise ValueError("recording manifest exceeds byte limit")

    def append(self, observation):
        if self.stopped_reason:
            return False
        if self.count >= self.max_frames:
            self.stopped_reason = "frame_limit"
            return False
        arrays = {}
        meta = {
            "epoch": observation.epoch,
            "status": observation.status,
            "pairing": observation.pairing,
            "dropped": observation.dropped,
            "source_kind": observation.input_kind,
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
        pending = path.with_suffix(".pending")
        try:
            with pending.open("xb") as stream:
                save = np.savez_compressed if self.compression == "compressed" else np.savez
                save(stream, **arrays)
            size = pending.stat().st_size
            meta.update(file=path.name, sha256=hashlib.sha256(pending.read_bytes()).hexdigest())
            line = (json.dumps(meta, allow_nan=False) + "\n").encode("utf-8")
            if self.bytes_written + size + len(line) > self.max_bytes:
                self.stopped_reason = "byte_limit"
                return False
            pending.rename(path)
            self.bytes_written += size + len(line)
        finally:
            pending.unlink(missing_ok=True)
        with (self.root / "index.jsonl").open("ab") as index:
            index.write(line)
        self.count += 1
        return True

    def status(self):
        return {
            "frames": self.count,
            "bytes": self.bytes_written,
            "stopped_reason": self.stopped_reason,
            "max_frames": self.max_frames,
            "max_bytes": self.max_bytes,
        }


def replay(root):
    root = Path(root)
    if json.loads((root / "manifest.json").read_text())["schema"] != 1:
        raise ValueError("recording schema")
    previous = {}
    last_drop = -1
    with (root / "index.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line)
            if type(row["dropped"]) is not int or row["dropped"] < last_drop:
                raise ValueError("recording drop counts regressed")
            last_drop = row["dropped"]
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
                        if key in previous and (
                            sample.host_s <= previous[key][0] or sample.sequence <= previous[key][1]
                        ):
                            raise ValueError("recording disorder")
                        previous[key] = (sample.host_s, sample.sequence)
                        samples[name] = sample
            yield Observation(
                samples.get("rgb"),
                samples.get("depth"),
                row["epoch"],
                row["status"],
                row["pairing"],
                row["dropped"],
                "recorded_rgb" if "depth" not in row else "recorded_rgbd",
            )
