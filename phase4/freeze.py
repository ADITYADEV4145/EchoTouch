"""Freeze source and result provenance without committing or altering old experiments."""

import argparse
import hashlib
import json
import platform
import zipfile
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(root, output):
    output.mkdir(parents=True, exist_ok=False)
    patterns = [
        "src/**/*.py",
        "phase3/*.py",
        "phase4/*.py",
        "tests/**/*.py",
        "deployment/*.py",
        "deployment/tests/*.py",
        "firmware/core/*.cpp",
        "configs/**/*.json",
        "docs/phase4/**/*",
        "manuscript/latex/**/*.tex",
        "manuscript/latex/figures/phase4/*.pdf",
    ]
    paths = {
        p
        for pattern in patterns
        for p in root.glob(pattern)
        if p.is_file() and "__pycache__" not in p.parts and "build" not in p.parts
    }
    paths.update(
        root / p
        for p in [
            "pyproject.toml",
            "uv.lock",
            "README.md",
            "PROGRESS.md",
            ".gitignore",
            "deployment/requirements-phase4-hardware.txt",
        ]
    )
    source = {str(p.relative_to(root)): sha(p) for p in sorted(paths)}
    with zipfile.ZipFile(output / "source_snapshot.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for p in sorted(paths):
            archive.write(p, str(p.relative_to(root)))
        archive.writestr("SOURCE_MANIFEST.json", json.dumps(source, indent=2))
    historical = root / "results/local/phase4-baseline/protected.json"
    if historical.exists():
        baseline = json.loads(historical.read_text())
        changed = [p for p, digest in baseline.items() if sha(root / p) != digest]
        preserved = (
            sha(root / "manuscript/latex/history/phase3_main.tex")
            == baseline["manuscript/latex/main.tex"]
        )
        unexpected = [p for p in changed if p != "manuscript/latex/main.tex"]
        if unexpected or not preserved:
            raise RuntimeError("historical evidence not preserved")
        preservation = {
            "protected_files": len(baseline),
            "unchanged": len(baseline) - len(changed),
            "main_preserved_as_history": preserved,
            "unexpected_changes": unexpected,
        }
        (output / "PHASE3_BASELINE_HASHES.json").write_text(json.dumps(baseline, indent=2) + "\n")
    else:
        preservation = {"status": "local phase-start manifest unavailable; no assertion"}
    results = {
        str(p.relative_to(root)): sha(p)
        for p in sorted((root / "results").glob("phase4*/*"))
        if p.is_file() and p.suffix != ".so" and output not in p.parents
    }
    report = {
        "schema": 1,
        "source_files": source,
        "result_files": results,
        "preservation": preservation,
        "platform": platform.platform(),
        "hardware_tested": False,
        "git_commit_created": False,
        "source_archive_sha256": sha(output / "source_snapshot.zip"),
        "limits": (
            "CPU binaries excluded; regenerate locally. "
            "Physical hardware and security remain gated."
        ),
    }
    (output / "provenance.json").write_text(json.dumps(report, indent=2) + "\n")
    print(
        json.dumps(
            {"sources": len(source), "results": len(results), "preservation": preservation},
            indent=2,
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    freeze(Path.cwd(), a.output.resolve())
