"""Reproduce integrated synthetic decisions and fault cases, never physical guidance."""

import argparse
import asyncio
import json
from dataclasses import replace
from pathlib import Path

from echotouch.runtime.config import InputConfig, RuntimeConfig
from echotouch.runtime.contracts import Mode
from echotouch.runtime.coordinator import Coordinator


async def verify(output):
    output.mkdir(parents=True, exist_ok=False)
    c = RuntimeConfig.load(Path("configs/phase10/simulation.json"))
    baseline = await Coordinator(c, output / "baseline", activate=True).execute()
    if not baseline["success"]:
        raise RuntimeError(baseline["errors"])
    replay_config = replace(
        c,
        mode=Mode.REPLAY,
        input=InputConfig(kind="evidence_replay", path=str(output / "baseline/inputs.jsonl")),
    )
    repeated = await Coordinator(replay_config, output / "replay", activate=True).execute()
    if not repeated["success"]:
        raise RuntimeError(repeated["errors"])
    identical = (
        baseline["inputs_sha256"] == repeated["inputs_sha256"]
        and baseline["logical_decision_sha256"] == repeated["logical_decision_sha256"]
    )
    if not identical:
        raise RuntimeError("integrated replay mismatch")
    cases = {}
    delivery_faults = ("disconnect", "lost_ack", "controller_reset", "queue_full")
    for kind in (
        "camera_loss",
        "missing_depth",
        "slow_inference",
        "frozen",
        "empty",
        "malformed",
        *delivery_faults,
        "resources",
        "excessive_alerts",
    ):
        cfg = replace(c, faults=({"frame": 22 if kind in delivery_faults else 4, "kind": kind},))
        report = await Coordinator(cfg, output / kind, activate=True).execute()
        no_guidance = all(t["to"] != "GUIDANCE_ENABLED" for t in report["safety_history"])
        rows = [json.loads(s) for s in (output / kind / "trace.jsonl").read_text().splitlines()]
        injected = next(r for r in rows if r["injected_faults"])
        cases[kind] = {
            "frames": report["frames"],
            "counts": report["counts"],
            "errors": report["errors"],
            "state_at_injection": injected["safety_state"],
            "fault_detection_software_ms": injected["fault_detection_software_ns"] / 1e6,
            "no_physical_guidance": no_guidance,
            "log_complete": report["log"]["complete"],
        }
        if not no_guidance or not report["log"]["complete"]:
            raise RuntimeError("fault case safety/trace failed")
        if kind in delivery_faults and report["counts"].get("delivery_failed") != 1:
            raise RuntimeError("delivery fault did not reach an actual native command")
    result = {
        "source_sha256": baseline["source_sha256"],
        "baseline_frames": baseline["frames"],
        "baseline_native_acknowledged": baseline["counts"].get("native_acknowledged", 0),
        "inputs_sha256": baseline["inputs_sha256"],
        "logical_decision_sha256": baseline["logical_decision_sha256"],
        "replay_identical": identical,
        "baseline_latency_ms": baseline["latency_ms"],
        "cases": cases,
        "scope": (
            "single synthetic template/seed, native simulated controller; "
            "source/model inference bypassed; no physical timing or efficacy"
        ),
    }
    (output / "summary.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    asyncio.run(verify(args.output))


if __name__ == "__main__":
    main()
