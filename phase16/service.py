"""Optional service entry: safe diagnostics through the existing Coordinator only."""

import argparse
import asyncio
import os
import uuid
from pathlib import Path

from echotouch.runtime.config import RuntimeConfig
from echotouch.runtime.contracts import Mode
from echotouch.runtime.coordinator import Coordinator


def service_config(path):
    c = RuntimeConfig.load(path)
    if (
        c.schema != 2
        or c.mode != Mode.LIVE_RGB_DIAGNOSTIC
        or c.transport.kind != "none"
        or c.dashboard
        or c.faults
        or c.input.kind != "live"
    ):
        raise PermissionError("service only permits unactivated live RGB diagnostics")
    return c


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--output-root", type=Path, required=True)
    a = p.parse_args()
    os.umask(0o077)
    c = service_config(a.config)
    result = asyncio.run(Coordinator(c, a.output_root / uuid.uuid4().hex).execute())
    raise SystemExit(0 if result["success"] else 2)


if __name__ == "__main__":
    main()
