"""Controlled integration checks through Coordinator; no hardware or service action."""

import argparse
import asyncio
import json
from dataclasses import replace
from pathlib import Path

from echotouch.runtime.config import InputConfig, RuntimeConfig
from echotouch.runtime.contracts import Mode
from echotouch.runtime.coordinator import Coordinator
from phase12.common import environment, save
from phase16.tools import compare, fault_export

FAULTS = {
    "camera_loss": "DEGRADED",
    "depth_unavailable": "GUIDANCE_UNAVAILABLE",
    "calibration_invalid": "GUIDANCE_UNAVAILABLE",
    "corrupt_frame": "FAULT",
    "frozen": "DEGRADED",
    "slow_inference": "DEGRADED",
    "cpu_overload": "DEGRADED",
    "memory_pressure": "DEGRADED",
    "disconnect": "FAULT",
    "stale_packet": "FAULT",
    "duplicate_packet": "READY_FOR_VALIDATION",
    "lost_ack": "FAULT",
    "controller_reset": "FAULT",
    "scheduler_overload": "DEGRADED",
    "emergency_disable": "FAULT",
    "process_termination": "DEGRADED",
}


async def verify(output, recording=False):
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    base = RuntimeConfig.load("configs/phase16/simulation.json")
    metadata = environment(
        output / "source",
        base.json(),
        dataset="same frozen synthetic observations, no hazard accuracy labels",
        seed=base.input.seed,
        calibration="synthetic fixture only",
        firmware="native v4 virtual callbacks",
    )
    original = await Coordinator(base, output / "simulation", activate=True).execute()
    if not original["success"] or original["counts"].get("native_acknowledged", 0) == 0:
        raise AssertionError(original["errors"])
    replay = replace(
        base,
        mode=Mode.REPLAY,
        input=InputConfig(kind="evidence_replay", path=str(output / "simulation/inputs.jsonl")),
    )
    repeated = await Coordinator(replay, output / "replay", activate=True).execute()
    comparison = compare(output / "simulation", output / "replay")
    if not repeated["success"] or comparison["status"] != "PASS":
        raise AssertionError("equivalent abstract replay mismatch")
    save(output / "replay-comparison.json", comparison)
    baseline = [json.loads(x) for x in (output / "simulation/trace.jsonl").read_text().splitlines()]
    window = next(r for r in baseline if r.get("causal", {}).get("frame_id") == "16")
    if not window["delivery"]:
        raise AssertionError("transport fault window did not reach a command")
    cases = []
    for kind, expected in FAULTS.items():
        c = replace(base, faults=({"frame": 16, "kind": kind},))
        report = await Coordinator(c, output / kind, activate=True).execute()
        states = [r["to"] for r in report["safety_history"]]
        if (
            expected not in states
            or report["physical_output"]
            or report["final_state"] != "SHUTDOWN"
        ):
            raise AssertionError((kind, expected, states))
        case = dict(
            fault=kind,
            expected_state=expected,
            observed_states=states,
            counts=report["counts"],
            errors=report["errors"],
            queue=report["transport_queue"],
            physical_output=False,
            source="synthetic same-input correctness control",
            recovery="new session/operator activation after source/controller faults",
            mechanism="actual native packet/transport operation"
            if kind
            in ("disconnect", "stale_packet", "duplicate_packet", "lost_ack", "controller_reset")
            else "explicit simulated health/stop flag; not actual physical resource/sensor failure",
        )
        cases.append(case)
        save(output / kind / "fault-report.json", fault_export(output / kind / "trace.jsonl"))
    try:
        RuntimeConfig(schema=2, mode=Mode.VALIDATED_GUIDANCE)
    except PermissionError:
        cases.append(
            dict(
                fault="unsafe_configuration",
                expected_state="rejected before resource startup",
                physical_output=False,
                mechanism="actual constructor rejection",
            )
        )
    else:
        raise AssertionError("guidance config bypass")
    recorded = None
    if recording:
        cfg = RuntimeConfig.load("configs/phase16/recorded_rgbd.json")
        report = await Coordinator(cfg, output / "recorded").execute()
        if not report["success"]:
            raise AssertionError(report["errors"])
        records = [
            json.loads(x) for x in (output / "recorded/trace.jsonl").read_text().splitlines()
        ]
        frames = [r for r in records if r.get("causal")]
        if any(
            r["causal"]["depth_status"]["diagnostics"]["qualified_distance_m"] is not None
            for r in frames
        ):
            raise AssertionError("unqualified recorded depth promoted")
        recorded = dict(
            frames=len(frames),
            model_frames=report["counts"].get("model_frames"),
            detection_observations=sum(len(r["perception"]["detections"]) for r in frames),
            track_observations=sum(len(r["perception"]["tracks"]) for r in frames),
            hazard_commands=report["counts"].get("native_acknowledged", 0),
            supervisor_ticks=report["supervisor_ticks"],
            physical_actuation_ms=None,
            stage_report=fault_export(output / "recorded/trace.jsonl")["latency"],
            origin="one TUM recording, pinned CPU model; no real hazard labels",
        )
        save(output / "recorded-summary.json", recorded)
    save(output / "faults.json", cases)
    result = dict(
        schema=1,
        source_sha256=metadata["source_sha256"],
        baseline_frames=original["frames"],
        native_acknowledged=original["counts"]["native_acknowledged"],
        abstract_replay=comparison,
        fault_cases=len(cases),
        faults_pass=True,
        recorded=recorded,
        source_queue_capacity="existing RGBStream latest queue",
        transport_queue=original["transport_queue"],
        pattern_delivery_latency=original["delivery_latency"],
        physical_trials=0,
        hardware_acceptance="NOT_TESTED",
        physical_guidance=False,
        artifact_scope="synthetic/native correctness; optional private recorded CPU diagnostics",
    )
    save(output / "summary.json", result)
    print(json.dumps(result, sort_keys=True))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument(
        "--recording",
        action="store_true",
        help="Use existing private pinned recording/model, never download",
    )
    a = p.parse_args()
    asyncio.run(verify(a.output, a.recording))


if __name__ == "__main__":
    main()
