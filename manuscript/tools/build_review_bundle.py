"""Build a deterministic local review archive without publishing or changing evidence."""

import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "manuscript" / "reproducibility"


def main() -> None:
    selected = set()
    for directory in (
        "src",
        "tests",
        "scripts",
        "configs",
        "docs",
        "results/research_engine",
        "manuscript/tools",
        "manuscript/latex",
    ):
        for path in (ROOT / directory).rglob("*"):
            if not path.is_file() or any(
                p in {"__pycache__", "build", ".tex-cache"} for p in path.parts
            ):
                continue
            if path.suffix in {
                ".py",
                ".md",
                ".json",
                ".csv",
                ".gz",
                ".tex",
                ".bib",
                ".pdf",
                ".png",
            }:
                selected.add(path)
    for name in (
        "README.md",
        "ARCHITECTURE.md",
        "RESEARCH_PLAN.md",
        "HARDWARE.md",
        "EXPERIMENTS.md",
        "PROGRESS.md",
        "DECISIONS.md",
        "LIMITATIONS.md",
        "AGENTS.md",
        ".gitattributes",
        "pyproject.toml",
        "uv.lock",
        ".python-version",
        "manuscript/README.md",
        "manuscript/VALIDATION.md",
        "manuscript/methodology.md",
        ".github/workflows/ci.yml",
    ):
        selected.add(ROOT / name)
    pdf = ROOT / "output/pdf/echotouch-research-draft.pdf"
    if pdf.exists():
        selected.add(pdf)
    files = sorted(selected)
    manifest = {
        "kind": "local synthetic research review snapshot; no public release asserted",
        "files": {
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
        },
    }
    OUTPUT.mkdir(exist_ok=True)
    path = OUTPUT / "echotouch-review-package.zip"
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for source in files:
            info = zipfile.ZipInfo(str(source.relative_to(ROOT)))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, source.read_bytes())
        info = zipfile.ZipInfo("REVIEW_MANIFEST.json")
        info.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(info, json.dumps(manifest, indent=2).encode())
    with zipfile.ZipFile(path) as archive:
        stored = json.loads(archive.read("REVIEW_MANIFEST.json"))
        for name, expected in stored["files"].items():
            if hashlib.sha256(archive.read(name)).hexdigest() != expected:
                raise ValueError(f"archive verification failed: {name}")
    (OUTPUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Verified {len(files)} files in {path.relative_to(ROOT)} ({path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
