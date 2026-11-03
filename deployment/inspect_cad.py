"""Inspect a local binary STL envelope and associated STEP units, not assembly fit."""

import argparse
import hashlib
import json
import math
import re
import struct
from pathlib import Path


def inspect(stl: bytes, step: bytes) -> dict:
    if len(stl) < 84:
        raise ValueError("binary STL header missing")
    count = struct.unpack_from("<I", stl, 80)[0]
    if not count or len(stl) != 84 + 50 * count:
        raise ValueError("nonbinary, empty or invalid STL size")
    lower, upper = [math.inf] * 3, [-math.inf] * 3
    for index in range(count):
        vertices = struct.unpack_from("<12fH", stl, 84 + 50 * index)[3:12]
        for coordinate, value in enumerate(vertices):
            if not math.isfinite(value):
                raise ValueError("nonfinite STL vertex")
            axis = coordinate % 3
            lower[axis] = min(lower[axis], value)
            upper[axis] = max(upper[axis], value)
    compact = re.sub(r"\s+", "", step.decode("ascii", errors="replace"))
    return {
        "evidence": "manufacturer file inspection only; no assembly or physical fit",
        "stl_sha256": hashlib.sha256(stl).hexdigest(),
        "step_sha256": hashlib.sha256(step).hexdigest(),
        "triangles": count,
        "minimum": lower,
        "maximum": upper,
        "extent_coordinate_units": [b - a for a, b in zip(lower, upper, strict=True)],
        "associated_step_declares_mm": "SI_UNIT(.MILLI.,.METRE.)" in compact,
        "stl_units_intrinsically_known": False,
        "physical_revision_match_verified": False,
        "assembly_fit_checked": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stl", required=True, type=Path)
    parser.add_argument("--step", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    for path in (args.stl, args.step):
        if path.stat().st_size > 30_000_000:
            parser.error("inspection input exceeds 30 MB limit")
    result = inspect(args.stl.read_bytes(), args.step.read_bytes())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(f"Saved file inspection, not CAD fit: {args.output}")


if __name__ == "__main__":
    main()
