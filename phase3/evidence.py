"""Freeze exact executable sources locally without making a Git commit."""

import hashlib
import json
import zipfile
from pathlib import Path


def freeze_sources(root: Path, output: Path) -> str:
    paths = sorted(
        set(
            [
                *root.glob("src/**/*.py"),
                *root.glob("phase3/*.py"),
                *root.glob("configs/*.json"),
                root / "pyproject.toml",
                root / "uv.lock",
            ]
        )
    )
    digest = hashlib.sha256()
    manifest = {}
    with zipfile.ZipFile(output / "source_snapshot.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            name = str(path.relative_to(root))
            data = path.read_bytes()
            digest.update(name.encode())
            digest.update(data)
            manifest[name] = hashlib.sha256(data).hexdigest()
            archive.writestr(name, data)
        archive.writestr("SOURCE_MANIFEST.json", json.dumps(manifest, indent=2))
    return digest.hexdigest()
