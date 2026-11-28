"""Explicit experiment environment, hashes and private output creation."""

import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

from echotouch.evidence import freeze_package


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1048576), b""):
            h.update(block)
    return h.hexdigest()


def git(*args):
    return subprocess.check_output(["git", *args], text=True, timeout=10).strip()


def save(path, value):
    Path(path).write_text(json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n")


def environment(output, config, *, dataset, seed, calibration=None, model=None, firmware=None):
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    manifest = {
        "schema": 1,
        "git_commit": git("rev-parse", "HEAD"),
        "git_dirty": bool(git("status", "--porcelain")),
        "source_sha256": freeze_package(output),
        "os": platform.platform(),
        "machine": platform.machine(),
        "cpu": platform.processor(),
        "cpu_count": os.cpu_count(),
        "python": sys.version,
        "executable": sys.executable,
        "runtime_versions": {
            n: importlib.metadata.version(n)
            for n in ("numpy", "onnxruntime", "opencv-python-headless", "bleak")
        },
        "execution_provider": "not_applicable_no_model" if model is None else model["provider"],
        "config": config,
        "seed": seed,
        "dataset": dataset,
        "calibration": calibration,
        "model": model,
        "controller_firmware": firmware,
        "lock_sha256": sha("uv.lock"),
        "physical_output": False,
    }
    save(output / "environment.json", manifest)
    return manifest
