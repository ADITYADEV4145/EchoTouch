"""Freeze exact executable inputs before a Phase 4 run, without a Git commit."""

import hashlib
import json
import zipfile
from pathlib import Path


def snapshot(output):
    root = Path(__file__).resolve().parents[1]
    patterns = [
        "src/**/*.py",
        "phase3/*.py",
        "phase4/*.py",
        "deployment/*.py",
        "firmware/core/*.cpp",
        "configs/**/*.json",
    ]
    paths = {p for pattern in patterns for p in root.glob(pattern) if p.is_file()}
    paths.update(root / p for p in ["pyproject.toml", "uv.lock"])
    manifest = {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)
    }
    with zipfile.ZipFile(output / "source_snapshot.zip", "x", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(paths):
            archive.write(path, str(path.relative_to(root)))
    (output / "source_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
