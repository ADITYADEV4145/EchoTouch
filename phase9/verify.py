"""Native and PTY-serial software round trips; never touches a physical device."""

import argparse
import asyncio
import csv
import json
import os
import platform
import pty
import subprocess
import time
from pathlib import Path

import numpy as np

from echotouch.evidence import freeze_package
from echotouch.wearable.cli import build_native
from echotouch.wearable.host import Host
from echotouch.wearable.native import NativeController
from echotouch.wearable.protocol import Framer, Op
from echotouch.wearable.transport import Client, NativeLink, SerialLink


async def measure(
    kind,
    output,
    *,
    core_factory=NativeController,
    serial_factory=SerialLink,
    host_factory=Host,
    framer_factory=Framer,
):
    core = core_factory(output / "core.so")
    master = slave = None
    device_task = None
    rows = []
    if kind == "native":
        link = NativeLink(core)
    else:
        master, slave = pty.openpty()
        os.set_blocking(master, False)
        link = serial_factory(os.ttyname(slave))
        origin = time.monotonic()

        async def device():
            framer = framer_factory()
            tick = 1000
            while True:
                now = 1000 + int((time.monotonic() - origin) * 1000)
                for t in range(tick + 1, now + 1):
                    core.tick(t)
                tick = now
                try:
                    data = os.read(master, 80)
                except BlockingIOError:
                    data = b""
                if data:
                    for packet in framer.feed(data, now):
                        response = core.exchange(packet.pack(), now)
                        written = os.write(master, response)
                        if written != len(response):
                            raise RuntimeError("PTY write incomplete")
                await asyncio.sleep(0.001)

        device_task = asyncio.create_task(device())
    client = Client(link, host_factory(expected_device=123))
    try:
        await client.open()
        # No enable/start needed for latency measurements.
        for i in range(220):
            started = time.perf_counter_ns()
            response = await client.command(Op.DEVICE_STATUS)
            elapsed = time.perf_counter_ns() - started
            if i >= 20:
                rows.append(
                    {
                        "transport": kind,
                        "iteration": i - 20,
                        "rtt_ns": elapsed,
                        "response_op": response.op.name,
                        "active_mask": response.mask,
                    }
                )
        with (output / (kind + ".csv")).open("x") as stream:
            w = csv.DictWriter(stream, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        return {
            "measured": len(rows),
            "warmup": 20,
            "errors": 0,
            "rtt_ms": {
                f"p{p}": float(np.percentile([r["rtt_ns"] / 1e6 for r in rows], p))
                for p in (50, 95, 99)
            },
            "maximum_mask": max(r["active_mask"] for r in rows),
        }
    finally:
        await client.close()
        if device_task:
            device_task.cancel()
            try:
                await device_task
            except asyncio.CancelledError:
                pass
        core.close()
        if master is not None:
            os.close(master)
            os.close(slave)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    digest = freeze_package(a.output)
    build_native(a.output / "core.so")
    summary = {
        "source_digest": digest,
        "platform": platform.platform(),
        "python": platform.python_version(),
        "compiler": subprocess.check_output(["c++", "--version"], text=True).splitlines()[0],
        "native": asyncio.run(measure("native", a.output)),
        "pty_serial": asyncio.run(measure("pty_serial", a.output)),
        "physical_serial_latency": None,
        "ble_latency": None,
        "motor_latency": None,
        "scope": (
            "Measured software RTT to compiled native core; PTY is not USB hardware. "
            "No motors/MCU/radio."
        ),
    }
    (a.output / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
