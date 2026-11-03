"""Read-only profile gates. A matching architecture never proves board compatibility."""

import argparse
import hashlib
import importlib.metadata
import json
import platform
from pathlib import Path


def diagnose(profiles=Path("configs/phase4/profiles.json")):
    target = json.loads(profiles.read_text())["ventuno_q"]
    packages = {}
    for name in ("numpy", "onnxruntime", "opencv-python-headless", "depthai", "bleak"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    model = Path(target["model"])
    return {
        "os": platform.system(),
        "architecture": platform.machine(),
        "packages": packages,
        "architecture_match": platform.machine() in ("aarch64", "arm64"),
        "os_match": platform.system() == target["required_os"],
        "model_hash_match": model.exists()
        and hashlib.sha256(model.read_bytes()).hexdigest() == target["model_sha256"],
        "actual_ventuno_identity": "not inspected",
        "target_activation_allowed": False,
        "remaining_gates": target["gates"],
        "warning": "diagnostics do not certify target/runtime/USB/BLE functionality",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    report = json.dumps(diagnose(), indent=2) + "\n"
    if a.output:
        with a.output.open("x") as stream:
            stream.write(report)
    else:
        print(report)
