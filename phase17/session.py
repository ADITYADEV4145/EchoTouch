"""Progressive diagnostic sessions through the existing Coordinator; no actuation."""

import argparse
import asyncio
import json
from dataclasses import replace
from pathlib import Path

from echotouch.runtime.config import RuntimeConfig
from echotouch.runtime.contracts import Mode
from echotouch.runtime.coordinator import Coordinator
from phase17.analysis import endurance

STAGES = (60, 180, 300)


def bench_config(config, duration_s):
    if duration_s not in STAGES:
        raise ValueError("select one reviewed proposal stage:60,180,300s; no automatic escalation")
    if (
        config.schema != 2
        or config.transport.kind != "none"
        or config.faults
        or config.dashboard
        or config.mode not in (Mode.SIMULATION, Mode.REPLAY, Mode.LIVE_RGB_DIAGNOSTIC)
    ):
        raise PermissionError("diagnostic-only schema2 config, no transport/faults/dashboard")
    return replace(config, duration_s=duration_s, max_frames=12000)


async def session(config, duration_s, output):
    config = bench_config(config, duration_s)
    if not config.integration.health_profile:
        raise ValueError("explicit observational/reviewed health profile required")
    from echotouch.runtime.reliability import HealthProfile

    period = HealthProfile.load(config.integration.health_profile).interval_s
    report = await Coordinator(config, output).execute()
    rows = []
    # Same bounded log as runtime; maximum268MiB and bounded lines already enforced there.
    trace = output / "trace.jsonl"
    if trace.exists():
        stream = trace.open()
    else:
        from io import StringIO

        stream = StringIO("")
    with stream:
        while line := stream.readline(524289):
            if len(line) > 524288:
                raise ValueError("trace line bound")
            row = json.loads(line)
            if row.get("schema") == "echotouch.system_health.v1":
                rows.append(row)
                if len(rows) > 2400:
                    raise ValueError("health sample bound")
    # Exclude one sample interval of endpoint uncertainty; report exact observed span.
    result = endurance(rows, max(0.01, duration_s - period * 1.5), max_gap_s=period * 3)
    result["scheduled_duration_s"] = duration_s
    result["endpoint_tolerance_s"] = period * 1.5
    result["runtime_success"] = report["success"]
    result["runtime_frames"] = report.get("counts", {}).get("frames", 0)
    if not report["success"]:
        result["status"] = "FAIL"
        result["failures"].append("runtime_failed")
    (output / "endurance.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--stage-seconds", type=int, choices=STAGES, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    result = asyncio.run(session(RuntimeConfig.load(a.config), a.stage_seconds, a.output))
    print(json.dumps(result, sort_keys=True))
    if result["status"] == "FAIL":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
