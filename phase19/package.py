"""Research bundle with explicit external synthetic data and private-asset exclusion."""

import argparse
import hashlib
import io
import json
import platform
import subprocess
import sys
import zipfile
from pathlib import Path

from echotouch.evidence import freeze_package
from echotouch.jsonio import loads, read_json
from phase12.common import save
from phase19.assurance import ROOT, audit


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def versions():
    return {
        "schema": 1,
        "python": sys.version,
        "host_os": platform.system(),
        "host_arch": platform.machine(),
        "lock_sha256": digest(ROOT / "uv.lock"),
        "model": read_json(ROOT / "configs/phase7/yolox_nano_threads2.json"),
        "firmware_wire_version": 4,
        "firmware_capability_id": 1500,
        "historical_compile_target": {
            "fqbn": "Seeeduino:nrf52:xiaonRF52840Sense",
            "core": "Seeeduino:nrf52@1.1.12",
            "scope": "prior compile-only evidence, not currently installed target firmware",
        },
        "actual_board_firmware_id": None,
        "actual_controller_revision": None,
        "source_firmware_sha256": {
            str(p.relative_to(ROOT)): digest(p)
            for p in sorted((ROOT / "firmware/phase15").rglob("*"))
            if p.is_file() and p.suffix in (".cpp", ".hpp", ".ino")
        },
        "physical_or_institutional_acceptance": False,
    }


def build(output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    (output / "source").mkdir()
    source = freeze_package(output / "source")
    report = audit()
    save(output / "audit.json", report)
    save(output / "versions.json", versions())
    own = [
        p
        for folder in (ROOT / "docs/phase19", ROOT / "configs/phase19")
        for p in folder.rglob("*")
        if p.is_file()
        and "evidence" not in p.relative_to(folder).parts
        and p.suffix in (".md", ".html", ".txt", ".csv", ".json")
    ]
    evidence = {ROOT / ref for r in report["capabilities"] for ref in r["evidence_refs"]}
    for p in (
        ROOT / "docs/phase19/evidence/checks.json",
        ROOT / "docs/phase19/evidence/sources.json",
    ):
        if p.exists():
            evidence.add(p)
    selected = (
        set(own)
        | evidence
        | {
            ROOT / "AGENTS.md",
            ROOT / "docs/PROJECT_DIRECTIVE.md",
            ROOT / "README.md",
            ROOT / "PROGRESS.md",
            ROOT / "LIMITATIONS.md",
            ROOT / "ARCHITECTURE.md",
            ROOT / "docs/phase18/IMPLEMENTATION_REPORT.md",
            ROOT / "docs/phase18/INTERPRETATION_NOTES.md",
            ROOT / "results/phase18_report_v2/REPORT.md",
        }
    )
    internal = {}
    for path in sorted(selected):
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
            raise ValueError("unsafe bundle path")
        if path.stat().st_size > 4194304:
            raise ValueError("large artifacts must be explicitly external")
        internal[str(path.relative_to(ROOT))] = digest(path)
    external = []
    for name in (
        "sequences.jsonl.gz",
        "trace.jsonl.gz",
        "inputs.json",
        "metrics.csv",
        "events.csv",
    ):
        p = ROOT / "results/phase18_study_v1" / name
        external.append(
            {
                "path": str(p.relative_to(ROOT)),
                "sha256": digest(p),
                "bytes": p.stat().st_size,
                "included": False,
                "origin": "synthetic",
                "repository_commit": "5de8f6a",
            }
        )
    manifest = {
        "schema": 1,
        "scope": (
            "software-only research release; no physical certification or participant authorization"
        ),
        "git_parent": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "git_dirty": bool(
            subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True).strip()
        ),
        "source_manifest_sha256": source,
        "included_files": internal,
        "generated_files": {
            name: digest(output / name)
            for name in (
                "source/source_snapshot.zip",
                "source/source_manifest.json",
                "audit.json",
                "versions.json",
            )
        },
        "external_synthetic_artifacts": external,
        "excluded": [
            "private recordings/identifiable footage",
            "model weights",
            "SDK binaries",
            "compiled firmware/native binaries",
            "credentials/passkeys",
            "actual participant/consent/contact data",
        ],
        "physical_guidance_available": False,
        "supervised_research_available": False,
        "institution": "TBD",
        "principal_investigator": "TBD",
    }
    save(output / "manifest.json", manifest)
    with zipfile.ZipFile(output / "research-release.zip", "x", zipfile.ZIP_DEFLATED) as archive:
        for name in internal:
            archive.write(ROOT / name, "repository/" + name)
        for name in (
            "source/source_snapshot.zip",
            "source/source_manifest.json",
            "audit.json",
            "versions.json",
            "manifest.json",
        ):
            archive.write(output / name, name)
    verify_bundle(output)
    return manifest


def verify_bundle(output):
    output = Path(output)
    manifest = read_json(output / "manifest.json")
    if (
        manifest.get("physical_guidance_available") is not False
        or manifest.get("supervised_research_available") is not False
    ):
        raise ValueError("No physical or participant authorization in this release")
    with zipfile.ZipFile(output / "research-release.zip") as archive:
        expected = {"repository/" + name for name in manifest["included_files"]}
        expected.update(manifest["generated_files"])
        expected.add("manifest.json")
        names = archive.namelist()
        if len(names) != len(set(names)) or set(names) != expected:
            raise ValueError("Unexpected or duplicate bundle members")
        if sum(info.file_size for info in archive.infolist()) > 33554432:
            raise ValueError("Bundle uncompressed-size limit")
        if archive.read("manifest.json") != (output / "manifest.json").read_bytes():
            raise ValueError("Manifest copies differ")
        for name, h in manifest["included_files"].items():
            if hashlib.sha256(archive.read("repository/" + name)).hexdigest() != h:
                raise ValueError("Bundle file checksum mismatch")
        for name, h in manifest["generated_files"].items():
            if hashlib.sha256(archive.read(name)).hexdigest() != h:
                raise ValueError("Generated metadata/source checksum mismatch")
        source_bytes = archive.read("source/source_manifest.json")
        if hashlib.sha256(source_bytes).hexdigest() != manifest["source_manifest_sha256"]:
            raise ValueError("Source identity mismatch")
        source = loads(source_bytes)
        with zipfile.ZipFile(io.BytesIO(archive.read("source/source_snapshot.zip"))) as nested:
            if (
                set(nested.namelist()) != set(source)
                or len(nested.namelist()) != len(source)
                or sum(info.file_size for info in nested.infolist()) > 33554432
            ):
                raise ValueError("Nested source manifest/size mismatch")
            for name, h in source.items():
                if (
                    name.startswith("/")
                    or ".." in Path(name).parts
                    or ":" in name
                    or "\\" in name
                    or Path(name).suffix
                    in (".onnx", ".so", ".bin", ".elf", ".jpg", ".jpeg", ".mp4")
                ):
                    raise ValueError("Excluded nested source path")
                if hashlib.sha256(nested.read(name)).hexdigest() != h:
                    raise ValueError("Nested source checksum mismatch")
        for name in names:
            if name.startswith("/") or ".." in Path(name).parts or ":" in name or "\\" in name:
                raise ValueError("Unsafe archive member")
            if Path(name).suffix in (".onnx", ".so", ".elf", ".bin", ".jpeg", ".jpg", ".mp4"):
                raise ValueError("Excluded binary/media in release")
    return {"status": "PASS", "scope": "bundle integrity, not physical/institutional acceptance"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    m = build(a.output)
    print(
        json.dumps(
            {
                "included_files": len(m["included_files"]),
                "external_artifacts": len(m["external_synthetic_artifacts"]),
                "physical_guidance": False,
                "supervised_research": False,
            }
        )
    )


if __name__ == "__main__":
    main()
