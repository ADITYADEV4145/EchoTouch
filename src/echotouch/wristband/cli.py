"""Read-only diagnostics by default. Motor self-test is explicitly operator gated."""

import argparse
import asyncio
import json
import subprocess
import time
from dataclasses import asdict
from pathlib import Path

from echotouch.wearable.transport import Client, NativeLink
from echotouch.wristband.host import Host
from echotouch.wristband.native import NativeController
from echotouch.wristband.protocol import Op
from echotouch.wristband.transport import BleLink, SerialLink


def build_native(output):
    root = Path(__file__).resolve().parents[3]
    output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-O2",
            "-shared",
            "-fPIC",
            str(root / "firmware/phase15/native.cpp"),
            "-o",
            str(output),
        ],
        check=True,
    )
    return output


async def run(args):
    if args.mode == "scan":
        from bleak import BleakScanner

        devices = await BleakScanner.discover(timeout=5, return_adv=True)
        return {
            "scope": "radio advertisements only; no pairing/actuation",
            "devices": [
                {"address": d.address, "name": d.name, "services": a.service_uuids}
                for d, a in devices.values()
            ],
        }
    core = None
    if args.mode == "virtual":
        library = args.native_library or build_native(Path("results/local/phase15-cli/core.so"))
        core = NativeController(library)
        link = NativeLink(core)
    elif args.mode == "serial":
        if not args.port:
            raise ValueError("explicit --port required")
        link = SerialLink(args.port)
    else:
        if not args.address or args.device is None:
            raise ValueError("BLE requires explicit bonded --address and expected --device")
        link = BleLink(args.address)
    client = Client(
        link,
        Host(
            expected_device=args.device,
            physical_authorized=args.electrical_approved and args.self_test,
        ),
    )
    report = {"mode": args.mode, "scope": "software diagnostic; no physical timing inferred"}
    try:
        cap = await client.open()
        report["capabilities"] = asdict(cap)
        report["firmware_version"] = "0.15.0" if cap.duration_ms == 1500 else "incompatible"
        report["dry_run"] = bool(cap.flags & 1)
        report["status"] = asdict(await client.command(Op.DEVICE_STATUS))
        names = ("BOOT", "SAFE_IDLE", "CONNECTED", "BENCH_TEST", "ENABLED", "FAULT", "SHUTDOWN")
        report["mcu_state"] = names[report["status"]["duration_ms"]]
        report["battery"] = None
        report["rssi_dbm"] = None
        report["quality_scope"] = (
            "ACK/timeout/identity diagnostics only; no RF link-quality measurement"
        )
        if args.self_test:
            if not cap.flags & 1:
                if not cap.flags & 2 or not args.electrical_approved:
                    raise PermissionError(
                        "controller physical-ready and electrical approval required"
                    )
                expected = f"TEST MOTOR {args.motor}"
                if input(f"Off-body, current-limited bench only. Type {expected!r}: ") != expected:
                    raise PermissionError("motor test not confirmed")
            await client.command(Op.ENABLE)
            result = await client.command(
                Op.START_PATTERN,
                source_ms=client.clock(),
                pattern=1,
                mask=1 << args.motor,
                duration_ms=60,
                intensity=51,
                bench=True,
            )
            report["self_test_result"] = asdict(result)
            await asyncio.sleep(0.07)
            await client.command(Op.STOP_ALL)
        end = time.monotonic() + args.watch
        report["status_samples"] = []
        while time.monotonic() < end:
            sample = await client.command(Op.DEVICE_STATUS)
            report["status_samples"].append(asdict(sample))
            await client.acknowledge_buttons()
            print(
                json.dumps(
                    {
                        "connection": client.host.state,
                        "mask": sample.mask,
                        "flags": sample.flags,
                        "fault": sample.value,
                    }
                ),
                flush=True,
            )
            await asyncio.sleep(0.05)
        await client.acknowledge_buttons()
        report["connection_state"] = client.host.state
        report["events"] = list(client.host.logs)
        report["physical_output_measured"] = False
        return report
    finally:
        await client.close()
        if core:
            core.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode", choices=("virtual", "serial", "ble", "scan"), default="virtual")
    p.add_argument("--port")
    p.add_argument("--address")
    p.add_argument("--device", type=lambda v: int(v, 0))
    p.add_argument("--native-library", type=Path)
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--motor", type=int, choices=range(4), default=0)
    p.add_argument("--electrical-approved", action="store_true")
    p.add_argument("--output", type=Path)
    p.add_argument("--watch", type=float, default=0, help="Read-only status polling,0–60 seconds")
    args = p.parse_args()
    if not 0 <= args.watch <= 60:
        p.error("--watch must be0–60 seconds")
    try:
        report = asyncio.run(run(args))
    except Exception as error:
        p.exit(2, f"diagnostic failed: {type(error).__name__}: {error}\n")
    encoded = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x") as stream:
            stream.write(encoded + "\n")
    print(encoded)


if __name__ == "__main__":
    main()
