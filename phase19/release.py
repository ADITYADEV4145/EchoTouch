"""Release names delegate to the existing Coordinator; no new physical permission route."""

import argparse
import asyncio
import json
from enum import StrEnum
from pathlib import Path

from echotouch.runtime.config import RuntimeConfig
from echotouch.runtime.contracts import Mode
from echotouch.runtime.coordinator import Coordinator


class ReleaseMode(StrEnum):
    RESEARCH_SIMULATION = "RESEARCH_SIMULATION"
    LIVE_DIAGNOSTIC = "LIVE_DIAGNOSTIC"
    BENCH_HAPTIC = "BENCH_HAPTIC"
    INTEGRATED_BENCH = "INTEGRATED_BENCH"
    SUPERVISED_RESEARCH = "SUPERVISED_RESEARCH"


def check_launch(mode, config, *, operator_enable=False, pulse=None):
    mode = ReleaseMode(mode)
    if mode == ReleaseMode.SUPERVISED_RESEARCH:
        raise PermissionError(
            "Supervised research unavailable: physical/institutional gates open; no JSON override"
        )
    expected = {
        ReleaseMode.RESEARCH_SIMULATION: (Mode.SIMULATION, Mode.REPLAY),
        ReleaseMode.LIVE_DIAGNOSTIC: (Mode.LIVE_RGB_DIAGNOSTIC, Mode.LIVE_RGBD_DIAGNOSTIC),
        ReleaseMode.BENCH_HAPTIC: (Mode.HAPTIC_BENCH_TEST,),
        ReleaseMode.INTEGRATED_BENCH: (Mode.INTEGRATED_BENCH_TEST,),
    }
    if (
        config.schema != 2
        or config.mode not in expected[mode]
        or config.dashboard
        or config.faults
        or config.transport.kind not in ("none", "native")
    ):
        raise PermissionError(
            "Release mode/config mismatch or physical transport; no resources opened"
        )
    if type(operator_enable) is not bool:
        raise ValueError("explicit operator boolean")
    if operator_enable and (
        mode == ReleaseMode.LIVE_DIAGNOSTIC or config.transport.kind != "native"
    ):
        raise PermissionError(
            "Operator enable is native-software-only, never live diagnostic actuation"
        )
    if pulse is not None and (
        mode != ReleaseMode.BENCH_HAPTIC
        or type(pulse) is not int
        or pulse not in range(4)
        or not operator_enable
        or config.transport.kind != "native"
    ):
        raise PermissionError("Native bench pulse needs explicit operator enable and channel0..3")
    if mode == ReleaseMode.BENCH_HAPTIC and operator_enable and pulse is None:
        raise PermissionError("No implicit self-test; select an explicit native pulse")
    if mode == ReleaseMode.LIVE_DIAGNOSTIC and config.transport.kind != "none":
        raise PermissionError("Live diagnostic has no output transport")
    config.references()
    return {
        "schema": 1,
        "release_mode": mode,
        "runtime_mode": config.mode,
        "activate": operator_enable
        and mode in (ReleaseMode.RESEARCH_SIMULATION, ReleaseMode.INTEGRATED_BENCH),
        "bench_pulse": pulse,
        "physical_output": False,
        "participant_evaluation_authorized": False,
        "input_kind": config.input.kind,
        "default_start": "diagnostic, no automatic activation",
        "scope": "offline/native software or read-only camera diagnostics; not certified safety",
    }


async def execute_release(mode, config, output, *, operator_enable=False, pulse=None):
    request = check_launch(mode, config, operator_enable=operator_enable, pulse=pulse)
    result = await Coordinator(
        config, output, activate=request["activate"], bench_pulse=pulse
    ).execute()
    (Path(output) / "release.json").write_text(json.dumps(request, indent=2) + "\n")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("inspect", "launch"), nargs="?", default="inspect")
    p.add_argument(
        "--mode", choices=[m.value for m in ReleaseMode], default=ReleaseMode.RESEARCH_SIMULATION
    )
    p.add_argument("--config", type=Path, default=Path("configs/phase16/simulation.json"))
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--operator-enable", action="store_true")
    p.add_argument("--native-pulse", type=int, choices=range(4))
    a = p.parse_args()
    if a.output.exists():
        raise FileExistsError(a.output)
    try:
        c = RuntimeConfig.load(a.config)
        request = check_launch(a.mode, c, operator_enable=a.operator_enable, pulse=a.native_pulse)
        if a.command == "inspect":
            a.output.mkdir(parents=True, mode=0o700)
            (a.output / "release.json").write_text(json.dumps(request, indent=2) + "\n")
            result = {
                "status": "PASS",
                "scope": "config inspection only; no device/model/controller started",
                **request,
            }
        else:
            result = asyncio.run(
                execute_release(
                    a.mode, c, a.output, operator_enable=a.operator_enable, pulse=a.native_pulse
                )
            )
        print(
            json.dumps(
                {
                    "status": result.get("status", "PASS" if result.get("success") else "FAIL"),
                    "physical_output": False,
                    "output": str(a.output),
                }
            )
        )
        if result.get("success") is False:
            raise SystemExit(2)
    except (ValueError, TypeError, PermissionError, OSError) as exc:
        if not a.output.exists():
            a.output.mkdir(parents=True, mode=0o700)
        (a.output / "FAILED.json").write_text(
            json.dumps(
                {
                    "status": "BLOCKED",
                    "error": type(exc).__name__,
                    "reason": str(exc),
                    "physical_output": False,
                    "participant_evaluation_authorized": False,
                },
                indent=2,
            )
            + "\n"
        )
        print(json.dumps({"status": "BLOCKED", "reason": str(exc)}))
        raise SystemExit(2) from exc


if __name__ == "__main__":
    main()
