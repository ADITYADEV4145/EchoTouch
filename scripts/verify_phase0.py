"""Execute and verify Phase 0 fixtures; preserve actual raw reports, no hazard claims."""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "results" / "phase0"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    output = parser.parse_args().output
    if output.resolve() == OUTPUT.resolve():
        parser.error("historical results are read-only; specify --output results/local/<new-run>")
    output.mkdir(parents=True, exist_ok=False)
    summary = {"generated_at_utc": datetime.now(UTC).isoformat(), "cases": {}}
    expected = {"approach": 40, "retreat": 21, "empty": 0, "multiple": 61, "dropout": 0}
    with tempfile.TemporaryDirectory() as temporary:
        recording = Path(temporary) / "scene.npz"
        for name in (*expected, "noisy", "replay"):
            path = output / f"{name}.json"
            command = [
                sys.executable,
                "-m",
                "echotouch.cli",
                "--config",
                str(ROOT / "configs" / "phase0.json"),
                "--output",
                str(path),
            ]
            if name == "replay":
                command.extend(["--recording", str(recording)])
            else:
                command.extend(["--scenario", name])
            if name == "multiple":
                command.extend(["--save-recording", str(recording)])
            subprocess.run(command, cwd=ROOT, check=True, capture_output=True, text=True)
            report = json.loads(path.read_text())
            if name in expected and report["alert_count"] != expected[name]:
                raise AssertionError(f"{name}: unexpected event count")
            if name == "dropout":
                assert report["status_count"] == 1
                assert len(report["pulses"]) == 8
            if name == "replay":
                original = json.loads((output / "multiple.json").read_text())
                for field in ("alerts", "status", "pulses", "input_sha256"):
                    assert report[field] == original[field], field
            summary["cases"][name] = {
                "frames": report["frame_count"],
                "alerts": report["alert_count"],
                "status": report["status_count"],
                "scheduler_median_ns": report["scheduler_timing_ns"]["median"],
                "scheduler_p95_ns": report["scheduler_timing_ns"]["p95"],
                "report_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
    summary["lock_sha256"] = hashlib.sha256((ROOT / "uv.lock").read_bytes()).hexdigest()
    summary["interpretation"] = (
        "Synthetic contract verification only; no measured assistive benefit."
    )
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
