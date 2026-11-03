"""Streaming selected, hashed PNG RGB-D pairs; no prediction-derived labels."""

import bisect
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from echotouch.input import Frame
from echotouch.vision.contracts import CameraModel


def indexed(text: str) -> list[tuple[float, str]]:
    rows = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        fields = line.split()
        if len(fields) != 2:
            raise ValueError("timestamp index requires time and path")
        time = float(fields[0])
        path = Path(fields[1])
        if not math.isfinite(time) or time < 0 or path.is_absolute() or ".." in path.parts:
            raise ValueError("invalid timestamp or unsafe recording path")
        if rows and time <= rows[-1][0]:
            raise ValueError("index timestamps must strictly increase")
        rows.append((time, fields[1]))
    if not rows:
        raise ValueError("empty recording index")
    return rows


def associate(
    rgb: list[tuple[float, str]], depth: list[tuple[float, str]], max_delta_s: float = 0.02
) -> list[tuple]:
    if not math.isfinite(max_delta_s) or max_delta_s <= 0:
        raise ValueError("positive association tolerance required")
    times = [t for t, _ in depth]
    output, last = [], -1
    for time, path in rgb:
        center = bisect.bisect_left(times, time)
        candidates = [
            i
            for i in (center - 1, center, center + 1)
            if last < i < len(times) and abs(times[i] - time) <= max_delta_s
        ]
        if candidates:
            index = min(candidates, key=lambda i: (abs(times[i] - time), times[i]))
            output.append((time, path, times[index], depth[index][1]))
            last = index
    return output


def checked_path(root: Path, name: str) -> Path:
    path = root / name
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("recording path escapes root")
    return path


class PNGRecording:
    """Manifest declares provenance/calibration; each consumed file is hash checked."""

    def __init__(self, manifest: Path) -> None:
        self.root = manifest.parent
        self.metadata = json.loads(manifest.read_text())
        if (
            self.metadata.get("schema_version") != 1
            or self.metadata.get("depth_units_per_m") != 5000
        ):
            raise ValueError("requires schema1 registered TUM PNG depth units5000")
        if self.metadata.get("registered") is not True:
            raise ValueError("explicit registration declaration required")
        self.camera = CameraModel(**self.metadata["camera"])
        self.rows = self.metadata["frames"]
        if not self.rows:
            raise ValueError("empty recording")
        previous = -math.inf
        for row in self.rows:
            t, depth_t = row["timestamp_s"], row["depth_timestamp_s"]
            if not math.isfinite(t) or t < 0 or t <= previous or not math.isfinite(depth_t):
                raise ValueError("invalid recording time")
            if abs(depth_t - t) > 0.02:
                raise ValueError("unsynchronized depth")
            for kind in ("rgb", "depth"):
                checked_path(self.root, row[kind])
            previous = t

    def __iter__(self):
        from PIL import Image

        start = self.rows[0]["timestamp_s"]
        for row in self.rows:
            arrays = {}
            for kind in ("rgb", "depth"):
                path = checked_path(self.root, row[kind])
                if hashlib.sha256(path.read_bytes()).hexdigest() != row[kind + "_sha256"]:
                    raise ValueError("recording image SHA256 mismatch")
                with Image.open(path) as image:
                    arrays[kind] = np.asarray(
                        image.convert("RGB") if kind == "rgb" else image
                    ).copy()
            raw = arrays["depth"]
            if raw.dtype != np.uint16 or raw.shape != (self.camera.height, self.camera.width):
                raise ValueError("depth must be registered uint16 PNG at declared resolution")
            depth = raw.astype(np.float32) / 5000
            depth[raw == 0] = np.nan
            yield Frame(
                row["timestamp_s"] - start,
                arrays["rgb"],
                depth,
                np.where(raw > 0, 1.0, 0.0).astype(np.float32),
            )
