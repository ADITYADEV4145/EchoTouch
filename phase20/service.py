"""Static diagnostic service audit plus optional Linux unit syntax verification.

Never installs/starts/enables a service or checks real device access.
"""

import argparse
import configparser
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from phase16.service import service_config


def inspect(path=Path("deployment/phase16/echotouch-diagnostic.service")):
    text = path.read_text()
    unit = configparser.ConfigParser(interpolation=None, strict=True)
    unit.optionxform = str
    unit.read_string(text)
    service = unit["Service"]
    expected = {
        "User": "arduino",
        "Restart": "no",
        "TimeoutStopSec": "10",
        "UMask": "0077",
        "KillMode": "control-group",
        "NoNewPrivileges": "true",
        "PrivateTmp": "true",
        "ProtectSystem": "strict",
        "ProtectHome": "read-only",
        "ReadWritePaths": "/home/arduino/projects/EchoTouch/results/local",
        "WorkingDirectory": "/home/arduino/projects/EchoTouch",
        "ExecStart": "/home/arduino/projects/EchoTouch/.venv/bin/python -m phase16.service "
        "--config configs/phase16/live_rgb.json --output-root results/local/phase16-service",
    }
    if any(service.get(k) != v for k, v in expected.items()):
        raise ValueError("diagnostic service contract changed; review before use")
    service_config(Path("configs/phase16/live_rgb.json"))
    analyzer = shutil.which("systemd-analyze")
    result = {
        "static_contract": "PASS",
        "live_config": "PASS",
        "linux_unit_syntax": "UNAVAILABLE",
        "target_service": "NOT TESTED",
        "scope": __doc__,
        "warnings": [],
    }
    if analyzer:
        with tempfile.TemporaryDirectory() as directory:
            # Only executable availability is substituted, never claimed as target validation.
            fixture = Path(directory) / "echotouch-diagnostic.service"
            fixture.write_text(text.replace(service["ExecStart"], sys.executable + " -V"))
            p = subprocess.run(
                [analyzer, "verify", "--man=no", str(fixture)],
                capture_output=True,
                text=True,
                timeout=20,
            )
            result.update(
                linux_unit_syntax="PASS" if p.returncode == 0 else "FAIL",
                analyzer_exit=p.returncode,
                analyzer_log=p.stdout + p.stderr,
                substitution="ExecStart executable fixture only; target paths unchanged",
            )
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--require-linux", action="store_true")
    a = p.parse_args()
    report = inspect()
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    ok = report["linux_unit_syntax"] == "PASS" if a.require_linux else True
    raise SystemExit(0 if ok else 2)


if __name__ == "__main__":
    main()
