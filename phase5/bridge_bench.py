"""Deploy/run the GPIO-free UNO Q software service and measure actual USB RPC."""

import argparse
import hashlib
import json
import subprocess
import time
import uuid
from pathlib import Path

import numpy as np

from echotouch.evidence import freeze_package
from echotouch.uno import AdbJSONTransport, UnoClient


def bench(adb, device, output, samples=100, keep_service=False):
    output.mkdir(parents=True, exist_ok=False)
    freeze_package(output)
    remote = f"/tmp/echotouch-phase5-{uuid.uuid4().hex}"
    local = Path("deployment/phase5/uno_service.py")

    def command(*args):
        return subprocess.run(
            [str(adb), "-s", device, *args], capture_output=True, text=True, timeout=10, check=True
        ).stdout

    command("shell", "mkdir", "-p", remote)
    client = None
    try:
        command("push", str(local), remote + "/uno_service.py")
        checksum = command("shell", "sha256sum", remote + "/uno_service.py").split()[0]
        assert checksum == hashlib.sha256(local.read_bytes()).hexdigest()
        client = UnoClient(AdbJSONTransport(adb, device, remote + "/uno_service.py"))
        identity = client.connect()
        client.command("arm", time.monotonic_ns() // 1000000)
        rows = []
        for index in range(samples):
            source = time.monotonic_ns() // 1000000
            start = time.perf_counter_ns()
            ack = client.command("status", source)
            rows.append(
                {
                    "sample": index,
                    "roundtrip_ms": (time.perf_counter_ns() - start) / 1e6,
                    "uno_processing_ns": ack["processing_ns"],
                    "physical_output": ack["physical_output"],
                }
            )
        times = [r["roundtrip_ms"] for r in rows]
        report = {
            "kind": "actual UNO Q USB/ADB RPC; virtual-only haptics",
            "board": identity["board"],
            "samples": len(rows),
            "physical_output": False,
            "median_ms": float(np.median(times)),
            "p90_ms": float(np.percentile(times, 90)),
            "p95_ms": float(np.percentile(times, 95)),
            "p99_ms": float(np.percentile(times, 99)),
            "max_ms": max(times),
            "service_sha256": checksum,
            "remote_service": remote + "/uno_service.py" if keep_service else "removed after test",
            "limits": (
                "No MCU/GPIO/I2C/motor tests. Transport measurements are not "
                "motor activation latency."
            ),
        }
        (output / "samples.json").write_text(json.dumps(rows, indent=2) + "\n")
        (output / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
        print(json.dumps(report, indent=2))
        return report
    except Exception as exc:
        (output / "FAILED.json").write_text(
            json.dumps({"error": str(exc), "physical_output": False}, indent=2)
        )
        raise
    finally:
        if client:
            client.close()
        if not keep_service:
            command("shell", "rm", "-r", remote)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--adb", type=Path, required=True)
    p.add_argument("--device", required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--samples", type=int, default=100)
    p.add_argument("--keep-service", action="store_true")
    a = p.parse_args()
    if not 1 <= a.samples <= 10000:
        p.error("samples must be 1..10000")
    bench(a.adb, a.device, a.output, a.samples, a.keep_service)
