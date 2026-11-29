"""Compile-only firmware matrix. No upload command exists in this tool."""

import argparse
import hashlib
import json
import os
import re
import secrets
import subprocess
from pathlib import Path


def verify_core(cli, config):
    inventory = json.loads(
        subprocess.check_output(
            [str(cli), "--config-file", str(config), "core", "list", "--format", "json"],
            text=True,
            timeout=20,
        )
    )
    selected = [row for row in inventory["platforms"] if row["id"] == "Seeeduino:nrf52"]
    if len(selected) != 1 or selected[0].get("installed_version") != "1.1.12":
        raise RuntimeError("Pinned Seeeduino:nrf52@1.1.12 is required; no automatic update")
    return {"id": selected[0]["id"], "installed_version": selected[0]["installed_version"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cli", type=Path, required=True)
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    verified_core = verify_core(a.cli, a.config)
    a.output.mkdir(parents=True, exist_ok=False)
    env = os.environ.copy()
    env["PATH"] = str(Path(".venv/bin").resolve()) + os.pathsep + env["PATH"]
    pin = str(secrets.randbelow(900000) + 100000)  # ephemeral compile fixture, never provisioned
    cases = {
        "usb_dry": "",
        "ble_dry": f'-DECHOTOUCH_BLE=1 -DECHOTOUCH_PRIVATE_BLE_PIN="{pin}"',
        "hal_no_actuation": "-DECHOTOUCH_PHYSICAL=1 -DECHOTOUCH_NO_ACTUATION_BUILD=1",
        "storage_compile_only": (
            "-DECHOTOUCH_PHYSICAL=1 -DECHOTOUCH_NO_ACTUATION_BUILD=1 "
            "-DECHOTOUCH_STORAGE_COMPILE_FIXTURE=1"
        ),
        "unapproved_physical_must_fail": "-DECHOTOUCH_PHYSICAL=1",
    }
    report = {
        "fqbn": "Seeeduino:nrf52:xiaonRF52840Sense",
        "core": "1.1.12",
        "verified_installed_core": verified_core,
        "cli": subprocess.check_output([str(a.cli), "version"], text=True).strip(),
        "scope": (
            "Compile only. No upload/flash/radio/motor execution; "
            "ephemeral BLE PIN not provisioned."
        ),
        "cases": {},
    }

    def firmware_hashes():
        return {
            str(f): hashlib.sha256(f.read_bytes()).hexdigest()
            for d in (Path("firmware/core"), Path("firmware/phase9"), Path("firmware/phase15"))
            for f in d.rglob("*")
            if f.is_file() and f.suffix in (".cpp", ".hpp", ".ino")
        }

    measured_sources = firmware_hashes()
    for name, flags in cases.items():
        result = subprocess.run(
            [
                str(a.cli),
                "--config-file",
                str(a.config),
                "compile",
                "--fqbn",
                report["fqbn"],
                "--build-property",
                "compiler.cpp.extra_flags=-std=gnu++17 " + flags,
                "--build-path",
                str(a.output / name),
                "firmware/phase15/wearable",
            ],
            capture_output=True,
            text=True,
            env=env,
        )
        log = (result.stdout + result.stderr).replace(pin, "<EPHEMERAL_COMPILE_PIN>")
        (a.output / (name + ".log")).write_text(log)
        expected_fail = name == "unapproved_physical_must_fail"
        passed = result.returncode != 0 if expected_fail else result.returncode == 0
        report["cases"][name] = {
            "status": "PASS" if passed else "FAIL",
            "exit": result.returncode,
            "size_lines": re.findall(r"(?:Sketch uses|Global variables use)[^\n]+", log),
            "log_sha256": hashlib.sha256(log.encode()).hexdigest(),
        }
        if expected_fail:
            report["cases"][name]["expected_error_found"] = "Electrical validation" in log
            passed &= "Electrical validation" in log
        print(name, "PASS" if passed else "FAIL", flush=True)
        if not passed:
            (a.output / "summary.json").write_text(json.dumps(report, indent=2))
            raise SystemExit(1)
    if firmware_hashes() != measured_sources:
        raise RuntimeError("Firmware source changed during compilation; do not credit this run")
    report["firmware_sources"] = measured_sources
    (a.output / "summary.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
