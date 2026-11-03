"""Extract only a deterministic development smoke subset, never tar.extractall."""

import argparse
import hashlib
import json
import tarfile
from pathlib import Path

from echotouch.vision.recording import associate, checked_path, indexed


def prepare(archive: Path, destination: Path, count: int = 30, stride: int = 3) -> dict:
    if type(count) is not int or not 1 <= count <= 1000 or type(stride) is not int or stride < 1:
        raise ValueError("invalid subset size or stride")
    destination.mkdir(parents=True, exist_ok=False)
    prefix = "rgbd_dataset_freiburg1_xyz/"
    with tarfile.open(archive, "r:gz") as source:

        def read(name: str) -> bytes:
            item = source.getmember(prefix + name)
            if not item.isfile() or item.size > 5_000_000:
                raise ValueError("invalid archive member")
            with source.extractfile(item) as stream:
                return stream.read()

        rgb = indexed(read("rgb.txt").decode())
        depth = indexed(read("depth.txt").decode())
        pairs = associate(rgb, depth)[::stride][:count]
        if len(pairs) != count:
            raise ValueError("insufficient associated frames")
        rows = []
        for time, color, depth_time, depth_name in pairs:
            row = {
                "timestamp_s": time,
                "depth_timestamp_s": depth_time,
                "rgb": color,
                "depth": depth_name,
            }
            for kind in ("rgb", "depth"):
                data = read(row[kind])
                path = checked_path(destination, row[kind])
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                row[kind + "_sha256"] = hashlib.sha256(data).hexdigest()
            rows.append(row)
    with archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    manifest = {
        "schema_version": 1,
        "kind": "real_recorded_rgbd",
        "dataset": "TUM RGB-D freiburg1_xyz",
        "source": "https://cvg.cit.tum.de/data/datasets/rgbd-dataset",
        "license": "CC BY 4.0 unless otherwise stated; no override found for selected sequence",
        "citation": "Sturm et al., A Benchmark for the Evaluation of RGB-D SLAM Systems, IROS 2012",
        "archive_sha256": digest,
        "split": "development integration smoke only; not held-out evaluation",
        "selection": {"first_pairs": count, "stride": stride, "max_association_s": 0.02},
        "registered": True,
        "depth_units_per_m": 5000,
        "depth_confidence": "binary validity proxy only, not measured/calibrated confidence",
        "motion": "unknown; handheld moving camera, no object velocity or world map inferred",
        "calibration_limit": "TUM ROS-default approximation; no metric accuracy certification",
        "camera": {
            "width": 640,
            "height": 480,
            "fx": 525.0,
            "fy": 525.0,
            "cx": 319.5,
            "cy": 239.5,
            "calibration_id": "TUM-recommended-ROS-default-approximation",
        },
        "hazard_annotations": None,
        "frames": rows,
    }
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--frames", type=int, default=30)
    args = parser.parse_args()
    result = prepare(args.archive, args.output, args.frames)
    print(json.dumps({"frames": len(result["frames"]), "archive_sha256": result["archive_sha256"]}))


if __name__ == "__main__":
    main()
