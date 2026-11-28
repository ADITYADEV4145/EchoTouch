"""Read-only target preflight and manual diagnostic launch, never service installation."""

import argparse
import json
import os
import platform
import sys
import uuid
from pathlib import Path

from echotouch.runtime.config import RuntimeConfig
from echotouch.runtime.contracts import Mode
from echotouch.sensors.uvc import ASTRA_RGB, verify_identity
from echotouch.vision.backend import ModelConfig
from phase12.common import save, sha


def safe_config(config):
    if (
        config.mode != Mode.LIVE
        or config.input.kind != "live"
        or config.transport.kind != "none"
        or config.dashboard
        or config.faults
    ):
        raise PermissionError("deployment launcher permits headless live RGB diagnostics only")
    config.references()


def preflight(path):
    config = RuntimeConfig.load(path)
    safe_config(config)
    checks = []

    def add(name, status, evidence):
        checks.append({"requirement": name, "status": status, "evidence": evidence})

    target = platform.system() == "Linux" and platform.machine() in ("aarch64", "arm64")
    add(
        "target_os_architecture",
        "PASS" if target else "NOT TESTED",
        f"{platform.system()}/{platform.machine()}; architecture does not identify the exact board",
    )
    import onnxruntime as ort

    model = ModelConfig.load(config.input.model_config)
    try:
        correct = sha(model.path) == model.sha256
        add("model_checksum", "PASS" if correct else "FAIL", model.model_id)
    except OSError:
        add("model_checksum", "BLOCKED", "Pinned private model not installed")
    add(
        "execution_provider",
        "PASS" if model.provider in ort.get_available_providers() else "BLOCKED",
        model.provider + "; actual session/inference requires startup smoke",
    )
    try:
        identity = verify_identity(ASTRA_RGB)
        access = os.access(identity["resolved_node"], os.R_OK | os.W_OK)
        add(
            "exact_rgb_device_permissions",
            "PASS" if access else "BLOCKED",
            "Strict sysfs identity; read/write access checked without opening stream",
        )
    except (OSError, ValueError) as exc:
        add("exact_rgb_device_permissions", "BLOCKED" if target else "NOT TESTED", str(exc))
    add(
        "physical_guidance",
        "NOT APPLICABLE",
        "Launcher cannot activate wearable or physical guidance",
    )
    add("live_depth", "BLOCKED", "Astra driver/physical units/registration remain unqualified")
    required = {
        "target_os_architecture",
        "model_checksum",
        "execution_provider",
        "exact_rgb_device_permissions",
    }
    return {
        "schema": 1,
        "config_sha256": sha(path),
        "references": config.references(),
        "os": platform.platform(),
        "checks": checks,
        "diagnostic_ready": all(
            c["status"] == "PASS" for c in checks if c["requirement"] in required
        ),
        "physical_guidance": False,
        "board_identity": "NOT VERIFIED by architecture check",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("preflight", "launch"))
    parser.add_argument(
        "--config", type=Path, default=Path("configs/phase12/live_rgb_diagnostic.json")
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    a = parser.parse_args()
    os.umask(0o077)
    result = preflight(a.config)
    a.output.mkdir(parents=True, exist_ok=False, mode=0o700)
    save(a.output / "preflight.json", result)
    if a.command == "preflight":
        print(json.dumps(result, sort_keys=True))
        raise SystemExit(0 if result["diagnostic_ready"] else 2)
    argv = [
        sys.executable,
        "-m",
        "echotouch.run",
        "--runtime-config",
        str(a.config.resolve()),
        "--output",
        str((a.output / str(uuid.uuid4())).resolve()),
    ]
    save(a.output / "launch.json", {"argv": argv, "dry_run": a.dry_run, "physical_guidance": False})
    if a.dry_run:
        print(json.dumps({"argv": argv, "ready": result["diagnostic_ready"]}))
        return
    if not result["diagnostic_ready"]:
        raise SystemExit("Diagnostic preflight blocked; see private preflight.json")
    os.execv(sys.executable, argv)


if __name__ == "__main__":
    main()
