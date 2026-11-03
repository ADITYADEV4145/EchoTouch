"""Produce a deterministic protocol trace. No BLE, electrical or physical results."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from deployment.mock import Host, Wrist
from deployment.protocol import Op


def trace() -> dict:
    host, wrist = Host(7), Wrist()
    wrist.connect(7, 0, authorized=True)
    events = []

    def exchange(payload: bytes, at: int, drop_ack: bool = False) -> None:
        ack = wrist.receive(payload, at)
        events.append({"virtual_ms": at, "payload_hex": payload.hex(), "ack": ack.result.name})
        if not drop_ack:
            host.acknowledge(ack.pack(), at)

    host.observe(0)
    exchange(host.prepare(Op.ARM, 0), 0)
    exchange(host.prepare(Op.ALERT, 0, duration_ms=150, mask=1, amplitude=80), 0, True)
    exchange(host.tick(100), 100)
    wrist.tick(150)
    host.observe(200)
    exchange(host.prepare(Op.ALERT, 200, duration_ms=300, mask=2, amplitude=80), 200)
    exchange(host.tick(450), 450)  # source silence closes the supervisor
    wrist.disconnect(460)
    wrist.connect(8, 470, authorized=True)
    assert not wrist.armed and not wrist.bus.enabled
    return {
        "evidence": "deterministic software mock only; no physical hardware tests",
        "virtual_clock": True,
        "clock_mapping": "injected zero offset; real synchronization not implemented",
        "events": events,
        "logical_pulses": [asdict(p) for p in wrist.pulses],
        "final": wrist.status(),
        "i2c_model": wrist.bus.log,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("deployment/results/mock_trace.json"))
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(trace(), indent=2) + "\n")
    print(f"Wrote virtual software trace: {args.output}")


if __name__ == "__main__":
    main()
