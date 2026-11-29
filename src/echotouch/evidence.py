"""Freeze exact installed package sources and external adapter sources, without Git writes."""

import hashlib
import json
import zipfile
from pathlib import Path


def freeze_package(output):
    package = Path(__file__).parent
    root = package.parents[1]
    paths = {
        p for pattern in ("**/*.py", "**/*.html") for p in package.glob(pattern) if p.is_file()
    }
    for directory in (
        root / "deployment/phase5",
        root / "phase5",
        root / "configs/phase6",
        root / "configs/phase7",
        root / "configs/phase8",
        root / "configs/phase10",
        root / "phase10",
        root / "phase11",
        root / "phase12",
        root / "phase13",
        root / "phase14",
        root / "phase15",
        root / "phase16",
        root / "phase17",
        root / "phase18",
        root / "phase19",
        root / "phase20",
        root / "configs/phase19",
        root / "configs/phase18",
        root / "configs/phase17",
        root / "configs/phase16",
        root / "deployment/phase16",
        root / "configs/phase15",
        root / "configs/phase14",
        root / "configs/phase13",
        root / "deployment/phase13",
        root / "tests/fixtures/phase13",
        root / "configs/phase12",
        root / "deployment/phase12",
        root / "configs/phase11",
        root / "fixtures/phase11",
        root / "phase8",
        root / "phase7",
    ):
        if directory.exists():
            paths.update(
                p
                for p in directory.glob("*")
                if p.is_file()
                and p.suffix
                in (".py", ".cpp", ".swift", ".txt", ".json", ".service", ".html", ".h")
            )
    for directory in (
        root / "firmware/core",
        root / "firmware/phase9",
        root / "firmware/phase15",
        root / "phase9",
    ):
        if directory.exists():
            paths.update(
                p
                for p in directory.rglob("*")
                if p.is_file() and p.suffix in (".py", ".cpp", ".hpp", ".ino", ".json")
            )
    for extra in ("tests/test_phase20_hygiene.py", "deployment/phase20_sanitizer.cpp"):
        if (root / extra).exists():
            paths.add(root / extra)
    if (root / "tests/test_phase19_release.py").exists():
        paths.add(root / "tests/test_phase19_release.py")
    if (root / "tests/test_phase18_research.py").exists():
        paths.add(root / "tests/test_phase18_research.py")
    if (root / "tests/test_phase17_reliability.py").exists():
        paths.add(root / "tests/test_phase17_reliability.py")
    if (root / "tests/test_phase16_integration.py").exists():
        paths.add(root / "tests/test_phase16_integration.py")
    if (root / "tests/test_phase15_wristband.py").exists():
        paths.add(root / "tests/test_phase15_wristband.py")
    if (root / "tests/test_phase14_metrology.py").exists():
        paths.add(root / "tests/test_phase14_metrology.py")
    if (root / "pyproject.toml").exists():
        paths.add(root / "pyproject.toml")
    if (root / "uv.lock").exists():
        paths.add(root / "uv.lock")
    manifest = {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)
    }
    with zipfile.ZipFile(
        Path(output) / "source_snapshot.zip", "x", zipfile.ZIP_DEFLATED
    ) as archive:
        for path in sorted(paths):
            archive.write(path, str(path.relative_to(root)))
    encoded = json.dumps(manifest, sort_keys=True, indent=2) + "\n"
    (Path(output) / "source_manifest.json").write_text(encoded)
    return hashlib.sha256(encoded.encode()).hexdigest()
