"""Acquire verified-source research assets locally; no assets are staged in Git."""

import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

ASSETS = {
    "yolox_nano.onnx": "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_nano.onnx",
    "yolox_tiny.onnx": "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_tiny.onnx",
    "rgbd_dataset_freiburg1_xyz.tgz": "https://cvg.cit.tum.de/rgbd/dataset/freiburg1/rgbd_dataset_freiburg1_xyz.tgz",
}


def download(url: str, path: Path) -> dict:
    if not url.startswith("https://"):
        raise ValueError("HTTPS asset source required")
    path.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    size = 0
    partial = path.with_suffix(path.suffix + ".partial")
    with urllib.request.urlopen(url, timeout=60) as response, partial.open("xb") as output:
        while chunk := response.read(1 << 20):
            size += len(chunk)
            if size > 800_000_000:
                raise ValueError("asset exceeds acquisition size limit")
            output.write(chunk)
            digest.update(chunk)
    if path.exists():
        raise FileExistsError(path)
    partial.rename(path)
    return {
        "url": url,
        "bytes": size,
        "sha256": digest.hexdigest(),
        "hash_scope": "locally computed; no publisher checksum/signature verified",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", choices=ASSETS)
    parser.add_argument("--directory", type=Path, default=Path("data/phase3"))
    args = parser.parse_args()
    path = args.directory / args.asset
    if path.exists():
        parser.error("asset exists; verify its saved manifest rather than overwrite it")
    manifest = download(ASSETS[args.asset], path)
    path.with_suffix(path.suffix + ".json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest))


if __name__ == "__main__":
    main()
