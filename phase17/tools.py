"""Read-only sampling and analysis; never controls hardware or manufactures evidence."""

import argparse
import json
import time
from pathlib import Path

from echotouch.jsonio import read_json
from echotouch.runtime.config import reference_sha
from echotouch.runtime.reliability import HealthProfile, LinuxHealth, assess
from phase17.analysis import mechanical, power, wireless


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("sample", "mechanical", "power", "wireless"))
    p.add_argument("--input", type=Path)
    p.add_argument(
        "--profile", type=Path, default=Path("configs/phase17/health_observational.json")
    )
    p.add_argument("--samples", type=int, default=3)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        raise FileExistsError(a.output)
    if not 1 <= a.samples <= 60:
        p.error("samples1..60")
    if a.command == "sample":
        profile = HealthProfile.load(a.profile)
        reader = LinuxHealth()
        rows = []
        for i in range(a.samples):
            if i:
                time.sleep(profile.interval_s)
            row = reader.sample()
            row["assessment"] = assess(row, profile)
            rows.append(row)
        result = {
            "schema": 1,
            "scope": "current host read-only sampling; not VENTUNO qualification",
            "physical_validation": False,
            "rows": rows,
            "status": "FAIL"
            if any(r["assessment"]["status"] == "FAIL" for r in rows)
            else "BLOCKED"
            if any(r["assessment"]["status"] == "BLOCKED" for r in rows)
            else "PASS",
        }
    else:
        if not a.input:
            p.error("--input required")
        reference_sha(a.input)
        data = read_json(a.input)
        result = {"mechanical": mechanical, "power": power, "wireless": wireless}[a.command](data)
        result["input_sha256"] = reference_sha(a.input)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps({"status": result["status"], "output": str(a.output)}))
    if result["status"] == "FAIL":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
