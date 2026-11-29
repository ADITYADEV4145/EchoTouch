"""Actual wall-clock lifecycle endurance of the existing synthetic Coordinator.

Not a paced continuous sensor run, MCU run, power test, or physical endurance test.
"""

import argparse
import asyncio
import csv
import gc
import json
import os
import subprocess
import time
from pathlib import Path

from echotouch.runtime.config import RuntimeConfig
from echotouch.runtime.coordinator import Coordinator


def assess(rows, elapsed):
    measured = len(rows) >= 5 and all(r["rss_bytes"] is not None for r in rows)
    if elapsed < 300 or not measured:
        return {"status": "INCOMPLETE", "reason": "requires >=300s and measured current RSS"}
    steady = rows[3:]  # three complete lifecycle warmups, not statistical independence
    growth = max(r["rss_bytes"] for r in steady) - steady[0]["rss_bytes"]
    fd_growth = max(r["fds"] for r in steady) - steady[0]["fds"]
    ok = (
        all(r["success"] for r in rows)
        and growth <= 32 * 1024**2
        and max(r["rss_bytes"] for r in rows) <= 512 * 1024**2
        and fd_growth <= 8
    )
    return {
        "status": "PASS" if ok else "FAIL",
        "post_warmup_rss_growth_bytes": growth,
        "post_warmup_fd_growth": fd_growth,
        "thresholds": {
            "rss_growth_bytes": 32 * 1024**2,
            "rss_max_bytes": 512 * 1024**2,
            "fd_growth": 8,
            "min_elapsed_s": 300,
        },
        "interpretation": "bounded lifecycle regression screen, not proof of no leaks",
    }


def metrics():
    try:
        p = subprocess.run(
            ["ps", "-o", "rss=", "-p", str(os.getpid())],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
        )
        rss = int(p.stdout.strip()) * 1024
    except (OSError, ValueError, subprocess.SubprocessError):
        rss = None
    directory = "/proc/self/fd" if Path("/proc/self/fd").exists() else "/dev/fd"
    return rss, len(os.listdir(directory))


async def run(output, duration):
    output.mkdir(parents=True, exist_ok=False)
    config = RuntimeConfig.load("configs/phase16/simulation.json")
    rows = []
    started = time.monotonic()
    while time.monotonic() - started < duration:
        n = len(rows)
        result = await Coordinator(config, output / f"session-{n:04d}", activate=False).execute()
        gc.collect()
        rss, fds = metrics()
        row = {
            "session": n,
            "elapsed_s": time.monotonic() - started,
            "rss_bytes": rss,
            "fds": fds,
            "success": result["success"],
        }
        rows.append(row)
        with (output / "samples.csv").open("w") as f:
            writer = csv.DictWriter(f, fieldnames=list(row))
            writer.writeheader()
            writer.writerows(rows)
        await asyncio.sleep(min(5, max(0, duration - (time.monotonic() - started))))
    elapsed = time.monotonic() - started
    report = {
        "scope": __doc__,
        "elapsed_s": elapsed,
        "sessions": len(rows),
        "physical_output": False,
        "assessment": assess(rows, elapsed),
    }
    (output / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    return report["assessment"]["status"] == "PASS"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--duration", type=int, default=300)
    a = p.parse_args()
    if not 300 <= a.duration <= 3600:
        p.error("duration must be 300..3600 actual seconds")
    raise SystemExit(0 if asyncio.run(run(a.output, a.duration)) else 2)


if __name__ == "__main__":
    main()
