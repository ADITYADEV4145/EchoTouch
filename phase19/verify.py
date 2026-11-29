"""Executable software safety evidence; no camera, radio, motor or participant actions."""

import argparse
import asyncio
import json
from dataclasses import replace
from pathlib import Path

from echotouch.runtime.config import RuntimeConfig
from echotouch.runtime.contracts import Mode
from echotouch.runtime.safety import Health, State, Supervisor
from echotouch.wristband.cli import build_native
from echotouch.wristband.host import Host
from echotouch.wristband.native import NativeController
from echotouch.wristband.protocol import Op, Packet, Result
from phase12.common import environment, save
from phase19.release import ReleaseMode, execute_release


def supervisor_matrix():
    result = []
    for mode in (
        Mode.SIMULATION,
        Mode.REPLAY,
        Mode.INTEGRATED_BENCH_TEST,
        Mode.LIVE_RGB_DIAGNOSTIC,
        Mode.LIVE_RGBD_DIAGNOSTIC,
        Mode.HAPTIC_BENCH_TEST,
    ):
        states = (State.STARTING, State.DIAGNOSTIC, State.FAULT, State.SHUTDOWN)
        states += (
            (State.READY_FOR_BENCH, State.BENCH_ACTIVE)
            if mode.bench
            else (State.READY_FOR_VALIDATION, State.GUIDANCE_UNAVAILABLE, State.DEGRADED)
        )
        losses = (
            ("controller", "ack", "firmware_watchdog", "resources", "bench_capable")
            if mode.bench
            else (
                "camera",
                "depth",
                "calibration",
                "inference",
                "tracks",
                "fresh",
                "controller",
                "ack",
                "firmware_watchdog",
                "resources",
            )
        )
        for state in states:
            for field in (*losses, "emergency", "thermal_warning", "power_warning"):
                s = Supervisor(mode, integration=True)
                if state == State.BENCH_ACTIVE:
                    s.transition(State.READY_FOR_BENCH, 0)
                s.transition(state, 0)
                if state == State.FAULT:
                    s.latched = True
                base = Health(
                    depth=True,
                    calibration=True,
                    controller=True,
                    firmware_watchdog=True,
                    bench_capable=True,
                    operator=state == State.BENCH_ACTIVE if mode.bench else True,
                )
                critical = field in ("emergency", "thermal_warning", "power_warning")
                changed = replace(base, **{field: critical})
                # Coordinator also revokes the operator; this matrix does not fake that proof.
                changed = replace(changed, operator=False)
                observed = s.update(changed, 1)
                assert not s.virtual_allowed(changed) and not s.bench_allowed(changed)
                if critical and state != State.SHUTDOWN:
                    assert observed == State.FAULT
                if state == State.SHUTDOWN:
                    assert observed == State.SHUTDOWN
                restored = replace(base, operator=False)
                s.update(restored, 2)
                assert not s.virtual_allowed(restored) and not s.bench_allowed(restored)
                result.append(
                    {
                        "mode": mode,
                        "origin": state,
                        "fault": field,
                        "state": observed,
                        "restored_state": s.state,
                        "output_permission": False,
                        "status": "PASS",
                        "scope": "supervisor only; revoked operator assumption, no physical HAL",
                    }
                )
    return result


def native_checks(library):
    rows = []
    for name in (
        "boot_off",
        "command_expiry_and_lease",
        "priority_stop",
        "loop_watchdog",
        "disconnect",
        "emergency_reboot",
    ):
        core = NativeController(library)
        host = Host()
        host.receive(core.exchange(host.hello(1000), 1000), 1000)

        def command(op, now=1000, _core=core, _host=host, **kw):
            _core.tick(now)
            return _host.receive(_core.exchange(_host.command(op, now, **kw), now), now)

        try:
            assert core.mask == 0
            if name != "boot_off":
                command(Op.ENABLE)
                command(Op.PLAY_PATTERN, source_ms=1000, pattern=1)
                assert core.mask != 0
            if name == "command_expiry_and_lease":
                for t in range(1001, 1251):
                    core.tick(t)
                assert core.mask == 0 and core.lib.wristband_state(core.ptr) == 5
            elif name == "priority_stop":
                host.command(Op.GET_STATUS, 1000)
                raw = host.command(Op.STOP_ALL, 1000)
                assert Packet.unpack(core.exchange(raw, 1000, authorized=False)).op == Op.ACK
                assert core.mask == 0
            elif name == "loop_watchdog":
                core.tick(1021)
                assert (
                    core.mask == 0
                    and Packet.unpack(core.fault_event(1021)).op == Op.WATCHDOG_EXPIRED
                )
            elif name == "disconnect":
                core.disconnect()
                assert core.mask == 0
            elif name == "emergency_reboot":
                core.controls(True, True, 1000)
                core.controls(True, True, 1030)
                assert core.persisted and core.mask == 0
                reboot = NativeController(library, boot=2, latched=core.persisted)
                try:
                    other = Host()
                    other.receive(reboot.exchange(other.hello(1000), 1000), 1000)
                    answer = Packet.unpack(reboot.exchange(other.command(Op.ENABLE, 1000), 1000))
                    assert answer.value == Result.LOCKED and reboot.mask == 0
                finally:
                    reboot.close()
            rows.append(
                {
                    "test": name,
                    "status": "PASS",
                    "physical_output_measured": False,
                    "scope": "compiled production decision core, nonphysical callbacks only",
                }
            )
        finally:
            core.close()
    return rows


async def verify(output):
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    env = environment(
        output / "source",
        {"phase": 19},
        dataset="synthetic/native safety controls only",
        seed=10100,
        firmware="v4 native, virtual callback",
    )
    states = supervisor_matrix()
    save(output / "supervisor.json", states)
    library = build_native(output / "local-native/core.so")
    native = native_checks(library)
    save(output / "native.json", native)
    cases = [
        (
            "default",
            ReleaseMode.RESEARCH_SIMULATION,
            "configs/phase16/simulation.json",
            False,
            None,
        ),
        ("enabled", ReleaseMode.RESEARCH_SIMULATION, "configs/phase16/simulation.json", True, None),
        ("haptic", ReleaseMode.BENCH_HAPTIC, "configs/phase16/haptic_bench.json", True, 0),
        (
            "integrated",
            ReleaseMode.INTEGRATED_BENCH,
            "configs/phase16/integrated_bench.json",
            True,
            None,
        ),
    ]
    runs = []
    for name, mode, path, enabled, pulse in cases:
        result = await execute_release(
            mode, RuntimeConfig.load(path), output / name, operator_enable=enabled, pulse=pulse
        )
        assert result["success"] and not result["physical_output"]
        if name == "default":
            assert result["counts"].get("native_acknowledged", 0) == 0
        runs.append(
            {"name": name, "status": "PASS", "counts": result["counts"], "physical_output": False}
        )
    save(output / "release-runs.json", runs)
    summary = {
        "schema": 1,
        "status": "PASS",
        "supervisor_cases": len(states),
        "native_cases": len(native),
        "release_runs": len(runs),
        "source_sha256": env["source_sha256"],
        "physical_trials": 0,
        "participant_trials": 0,
        "formal_certification": False,
        "scope": "software safety behavior, not hardware acceptance",
    }
    save(output / "summary.json", summary)
    print(json.dumps(summary, sort_keys=True))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    asyncio.run(verify(p.parse_args().output))


if __name__ == "__main__":
    main()
