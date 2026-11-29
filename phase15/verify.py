"""Native and PTY-serial software round trips; never touches a physical device."""

import argparse
import asyncio
import json
import platform
import subprocess
from pathlib import Path

from echotouch.evidence import freeze_package
from echotouch.wristband.cli import build_native
from echotouch.wristband.host import Host
from echotouch.wristband.native import NativeController
from echotouch.wristband.protocol import Framer
from echotouch.wristband.transport import SerialLink
from phase9.verify import measure as base_measure


async def measure(kind, output):
    return await base_measure(
        kind,
        output,
        core_factory=NativeController,
        serial_factory=SerialLink,
        host_factory=Host,
        framer_factory=Framer,
    )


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
