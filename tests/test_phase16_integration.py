"""Existing coordinator integration; all physical acceptance remains unavailable."""

import asyncio
import json
import time
from dataclasses import replace

import numpy as np
import pytest

from echotouch.runtime.config import InputConfig, IntegrationConfig, RuntimeConfig, TransportConfig
from echotouch.runtime.contracts import Mode
from echotouch.runtime.coordinator import Coordinator
from echotouch.runtime.inputs import decode
from echotouch.runtime.ledger import latency_summary
from echotouch.runtime.safety import Health, State, Supervisor
from phase16.tools import compare, fault_export


def cfg(**changes):
    values = dict(schema=2, transport=TransportConfig(kind="native"), max_frames=40)
    values.update(changes)
    return RuntimeConfig(**values)


def execute(path, config=None, activate=True, **kwargs):
    return asyncio.run(Coordinator(config or cfg(), path, activate=activate, **kwargs).execute())


def rows(path):
    return [json.loads(line) for line in (path / "trace.jsonl").read_text().splitlines()]


def test_v4_chain_causal_ledger_and_frozen_replay(tmp_path):
    a, b = tmp_path / "first", tmp_path / "replay"
    report = execute(a)
    assert report["success"], report["errors"]
    assert report["controller"]["firmware"] == 1500 and report["counts"]["native_acknowledged"] == 3
    replay = cfg(
        mode=Mode.REPLAY, input=InputConfig(kind="evidence_replay", path=str(a / "inputs.jsonl"))
    )
    second = execute(b, replay)
    assert second["success"] and compare(a, b)["status"] == "PASS"
    changed = json.loads((b / "summary.json").read_text())
    changed["inputs_sha256"] = "different-inputs"
    (b / "summary.json").write_text(json.dumps(changed))
    assert compare(a, b)["status"] == "FAIL"
    records = rows(a)
    frames = [r for r in records if "causal" in r]
    deliveries = [
        r
        for r in records
        if r["schema"] == "echotouch.runtime.delivery.v2" and r["entry"]["intent_id"]
    ]
    ids = {r["causal"]["frame_correlation_id"] for r in frames}
    assert len(ids) == 40
    assert all(r["frame_correlation_id"] in ids for r in deliveries)
    assert all(r["entry"]["packet_hex"].startswith("453904") for r in deliveries)
    assert all(r["entry"]["timestamps_ns"]["T8"] is None for r in deliveries)
    assert all(r["causal"]["timestamps_ns"]["T0"] is None for r in frames)
    assert report["transport_queue"]["high_water"] <= 1
    assert report["camera_to_actuation_ms"] is None
    exported = fault_export(a / "trace.jsonl")
    assert exported["frames"] == 40 and exported["latency"]["physical_actuation"]["n"] == 0


@pytest.mark.parametrize(
    "mode",
    list(
        (
            Mode.SIMULATION,
            Mode.REPLAY,
            Mode.LIVE_RGB_DIAGNOSTIC,
            Mode.LIVE_RGBD_DIAGNOSTIC,
            Mode.HAPTIC_BENCH_TEST,
            Mode.INTEGRATED_BENCH_TEST,
            Mode.VALIDATED_GUIDANCE,
        )
    ),
)
def test_seven_modes_declared(mode):
    from echotouch.runtime.readiness import CONTRACTS

    assert Mode(mode.name) == mode and mode in CONTRACTS


@pytest.mark.parametrize(
    "changes",
    [
        {"schema": True},
        {"mode": Mode.VALIDATED_GUIDANCE},
        {"mode": Mode.LIVE_RGB_DIAGNOSTIC},
        {"integration": IntegrationConfig(transport_capacity=1), "schema": 1},
        {
            "mode": Mode.INTEGRATED_BENCH_TEST,
            "transport": TransportConfig(kind="serial", port="/not-opened"),
        },
    ],
)
def test_unsafe_configs_fail_before_resources(changes):
    data = dict(schema=2, transport=TransportConfig(kind="native"))
    data.update(changes)
    # Explicit schema1 default integration is harmless, so use a nondefault policy for that case.
    if changes.get("schema") == 1 and type(changes.get("schema")) is int:
        data["integration"] = IntegrationConfig(transport_capacity=2)
    with pytest.raises((ValueError, PermissionError, TypeError)):
        RuntimeConfig(**data)


def test_physical_flags_and_fabricated_healthy_guidance_never_unlock():
    with pytest.raises(PermissionError):
        IntegrationConfig(physical_bench_output=True)
    supervisor = Supervisor(Mode.INTEGRATED_BENCH_TEST, integration=True)
    healthy = replace(
        Health(),
        camera=True,
        depth=True,
        calibration=True,
        controller=True,
        firmware_watchdog=True,
        operator=True,
        bench_capable=True,
        evidence=True,
    )
    supervisor.update(healthy, 0)
    assert supervisor.state != State.GUIDANCE_ENABLED
    with pytest.raises(PermissionError):
        supervisor.transition(State.GUIDANCE_ENABLED, 1)
    supervisor.update(replace(healthy, emergency=True), 2)
    assert supervisor.state == State.FAULT and not supervisor.virtual_allowed(healthy)
    assert supervisor.update(healthy, 3) == State.FAULT


def test_operator_and_bench_modes_are_separate(tmp_path):
    no = execute(tmp_path / "disabled", activate=False)
    assert no["counts"].get("native_acknowledged", 0) == 0
    bench = execute(tmp_path / "bench", cfg(mode=Mode.HAPTIC_BENCH_TEST, max_frames=1))
    assert bench["success"] and "bench_virtual_pulse_ack" in bench
    states = [r["to"] for r in bench["safety_history"]]
    assert State.READY_FOR_BENCH in states and State.BENCH_ACTIVE in states


FAULTS = [
    ("camera_loss", "DEGRADED"),
    ("depth_unavailable", "GUIDANCE_UNAVAILABLE"),
    ("calibration_invalid", "GUIDANCE_UNAVAILABLE"),
    ("corrupt_frame", "FAULT"),
    ("frozen", "DEGRADED"),
    ("slow_inference", "DEGRADED"),
    ("cpu_overload", "DEGRADED"),
    ("memory_pressure", "DEGRADED"),
    ("disconnect", "FAULT"),
    ("stale_packet", "FAULT"),
    ("duplicate_packet", "READY_FOR_VALIDATION"),
    ("lost_ack", "FAULT"),
    ("controller_reset", "FAULT"),
    ("scheduler_overload", "DEGRADED"),
    ("emergency_disable", "FAULT"),
    ("process_termination", "DEGRADED"),
]


@pytest.mark.parametrize("kind,state", FAULTS)
def test_faults_have_scoped_transition_and_no_physical_output(tmp_path, kind, state):
    path = tmp_path / kind
    report = execute(path, cfg(faults=({"frame": 16, "kind": kind},)))
    frame = next(r for r in rows(path) if r.get("injected_faults"))
    # Transport faults are detected by the asynchronous worker after the frame decision.
    states = [r["to"] for r in report["safety_history"]]
    assert state in states, (kind, states, report["errors"])
    assert frame["physical_output"] is False and report["final_state"] == State.SHUTDOWN
    assert report["transport_queue"]["pending"] == 0
    assert all(r.get("physical_output") is False for r in rows(path))
    if kind == "duplicate_packet":
        event = next(r for r in rows(path) if r.get("entry", {}).get("duplicate_result"))
        assert event["entry"]["duplicate_result"]["value"] == 1
    if kind in (
        "camera_loss",
        "depth_unavailable",
        "calibration_invalid",
        "slow_inference",
        "cpu_overload",
        "memory_pressure",
        "scheduler_overload",
        "emergency_disable",
    ):
        assert not any(r.get("entry", {}).get("state") == "native_acknowledged" for r in rows(path))


def test_rgbd_placeholder_stops_before_camera_init(tmp_path):
    class Camera:
        started = False

        def start(self):
            self.started = True

        def close(self):
            pass

        def snapshot(self):
            return {}

    camera = Camera()
    c = RuntimeConfig.load("configs/phase16/live_rgbd_blocked.json")
    report = execute(tmp_path / "blocked", c, activate=False, camera=camera)
    assert not camera.started and not report["success"]
    assert any("Live RGB-D blocked" in r for r in report["errors"])
    startup = json.loads((tmp_path / "blocked/startup.json").read_text())
    assert not startup["guidance_available"]


def test_latency_does_not_mix_recorded_clocks_or_sparse_tail_estimates():
    samples = [dict(T0=None, T1=10, T2=20, T3=30, T4=40, T5=None, T6=50, T7=60, T8=None)]
    result = latency_summary(samples)
    assert result["inference"]["p50_ms"] == 0.00001
    assert result["inference"]["p95_ms"] is None and result["ack"]["p99_ms"] is None
    assert result["host_receive_to_ack"]["n"] == 0 and result["physical_actuation"]["n"] == 0


def test_supervision_runs_while_existing_inference_worker_is_busy(tmp_path):
    from echotouch.research.intelligence import EvidenceFrame
    from echotouch.sensors.orbbec import Observation, Sample

    class Pipeline:
        def process(self, observation):
            time.sleep(0.3)
            return {
                "perception": {
                    "status": "inference_unavailable",
                    "tracks": [],
                    "frame_timestamp_s": observation.rgb.host_s,
                    "frame_id": observation.rgb.sequence,
                    "input_source": "fixture",
                    "sensor_available": True,
                    "inference_available": False,
                },
                "hazard_intelligence": {
                    "status": "guidance_unavailable",
                    "hazards": [],
                    "intents": [],
                    "delivery": [],
                },
                "timing_ns": {},
            }

    async def check():
        c = RuntimeConfig.load("configs/phase16/live_rgb.json")
        # Use the existing coordinator/process, with an explicitly simulated test source.
        owner = Coordinator(c, tmp_path / "slow", activate=False, detector=object())
        from echotouch.runtime.telemetry import TraceLog

        owner.output.mkdir()
        owner.log = TraceLog(owner.output / "trace.jsonl", c.logging)
        owner.pipeline = Pipeline()
        owner.supervisor.transition(State.DIAGNOSTIC, 0)
        owner.supervisor_task = asyncio.create_task(owner.supervise_integration())
        now = time.monotonic()
        o = Observation(
            Sample(np.zeros((8, 8, 3), np.uint8), now, 1, None), None, 1, "fixture", "none", 0
        )
        try:
            await owner.process(
                EvidenceFrame(now, "1", 1, "RGB", "unavailable", None, (), True), observation=o
            )
            assert owner.supervisor_ticks >= 3 and not owner.latched_operator
            assert owner.counts["drop:stale_after_inference"] == 1
        finally:
            await owner.close()

    asyncio.run(check())


def test_actual_bounded_delivery_queue_saturates_without_backlog(tmp_path):
    async def check():
        owner = Coordinator(cfg(), tmp_path / "queue", activate=True)
        try:
            await owner.startup()
            with (owner.output / "inputs.jsonl").open() as stream:
                first, second = (decode(json.loads(next(stream))) for _ in range(2))
            await owner.process(first)
            # No await/drain: producer outruns the one-slot worker intentionally.
            await owner.process(second)
            assert owner.supervisor.state == State.FAULT
            assert owner.counts["fault:haptic_queue_full"] == 1
            assert owner.delivery_worker.queue.qsize() <= 1
        finally:
            await owner.close()

    asyncio.run(check())


def test_real_bench_cannot_use_activation_or_config_as_approval(tmp_path):
    # No port is opened by these constructor checks.
    c = cfg(
        mode=Mode.HAPTIC_BENCH_TEST,
        transport=TransportConfig(kind="serial", port="/not-opened", device=123),
    )
    with pytest.raises(PermissionError):
        Coordinator(c, tmp_path / "real", activate=True)
    with pytest.raises(PermissionError):
        Coordinator(cfg(), tmp_path / "wrong-mode", bench_pulse=0)
    with pytest.raises(ValueError):
        Coordinator(cfg(), tmp_path / "flag", electrical_reviewed=True)


def test_depth_diagnostic_does_not_promote_unqualified_depth():
    from echotouch.runtime.depth import DepthGate
    from echotouch.sensors.orbbec import Observation, Sample

    gate = DepthGate(IntegrationConfig())
    rgb = Sample(np.zeros((4, 4, 3), np.uint8), 1.0, 1, None)
    d = Sample(np.full((4, 4), 2000, np.uint16), 1.0, 1, None, 0.001)
    report = gate.inspect(Observation(rgb, d, 1, "declared", "unknown_clock", 0))
    assert report["valid_fraction"] == 1 and report["qualified_distance_m"] is None
    assert not report["physical_calibration"] and not report["sync_qualified"]
    assert "calibration_profile_missing" in report["reasons"]


def test_schema2_cli_bench_uses_existing_entrypoint(tmp_path):
    import subprocess
    import sys

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "echotouch.run",
            "--runtime-config",
            "configs/phase16/haptic_bench.json",
            "--bench-pulse",
            "3",
            "--output",
            str(tmp_path / "cli"),
        ],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads((tmp_path / "cli/summary.json").read_text())
    assert report["bench_pulse_ack"]["mask"] == 8 and report["physical_output"] is False


def test_invalid_runtime_config_has_failure_receipt(tmp_path):
    import subprocess
    import sys

    path = tmp_path / "unsafe.json"
    path.write_text('{"schema":2,"mode":"VALIDATED_GUIDANCE"}')
    output = tmp_path / "failed"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "echotouch.run",
            "--runtime-config",
            str(path),
            "--output",
            str(output),
        ],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode != 0
    receipt = json.loads((output / "FAILED.json").read_text())
    assert receipt["physical_output"] is False and receipt["error"] == "PermissionError"


def test_critical_fault_state_requires_new_session():
    supervisor = Supervisor(Mode.HAPTIC_BENCH_TEST, integration=True)
    supervisor.transition(State.DIAGNOSTIC, 0)
    with pytest.raises(PermissionError):
        supervisor.transition(State.BENCH_ACTIVE, 0)
    supervisor.update(Health(), 0, critical=("bad_crc",))
    with pytest.raises(PermissionError):
        supervisor.transition(State.DIAGNOSTIC, 1)
    supervisor.transition(State.SHUTDOWN, 2)
    assert supervisor.state == State.SHUTDOWN


def test_operator_confirmed_physical_command_route_with_nonphysical_native_fixture(tmp_path):
    # Physical-ready capability is injected into compiled core with virtual callbacks.
    # This tests host policy; it is NOT a physical MCU/electrical acceptance trial.
    from echotouch.wearable.transport import Client, NativeLink
    from echotouch.wristband.cli import build_native
    from echotouch.wristband.host import Host
    from echotouch.wristband.native import NativeController
    from echotouch.wristband.protocol import Op

    class MemoryLog:
        complete = True

        def submit(self, row):
            return True

        def close(self):
            return True

    async def check():
        c = cfg(
            mode=Mode.HAPTIC_BENCH_TEST,
            transport=TransportConfig(kind="serial", port="/fixture-not-opened", device=123),
        )
        owner = Coordinator(c, tmp_path / "fake-physical", bench_pulse=2, electrical_reviewed=True)
        owner.output.mkdir()
        owner.log = MemoryLog()
        owner.summary = {"startup_report": {}}
        core = NativeController(build_native(tmp_path / "core.so"), dry_run=False, ready=True)
        owner.core = core
        owner.client = Client(
            NativeLink(core, clock=owner.now_ms), Host(expected_device=123), clock=owner.now_ms
        )
        owner.controller_caps = await owner.client.open()
        owner.controller_status = await owner.client.command(Op.GET_STATUS)
        owner.health = replace(owner.health, controller=True, ack=True)
        owner.supervisor.transition(State.DIAGNOSTIC, 0)
        confirmed = []

        async def confirm(token):
            confirmed.append(token)  # explicit test-only operator fixture

        owner.confirm_bench = confirm
        try:
            await owner.bench_integration()
            assert confirmed == ["BENCH MOTOR 2 DEVICE 123"]
            assert owner.summary["bench_pulse_ack"]["mask"] == 4
            assert (
                owner.summary["physical_output_possible"]
                and not owner.summary["physical_output_measured"]
            )
            assert core.mask == 0
        finally:
            await owner.close()

    asyncio.run(check())


def test_schema2_sigterm_cleans_up_owned_runtime(tmp_path):
    import signal
    import subprocess
    import sys

    output = tmp_path / "signal"
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "echotouch.run",
            "--runtime-config",
            "configs/phase16/simulation.json",
            "--output",
            str(output),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        deadline = time.monotonic() + 10
        while (
            not (output / "trace.jsonl").exists()
            and process.poll() is None
            and time.monotonic() < deadline
        ):
            time.sleep(0.005)
        assert (output / "trace.jsonl").exists()
        process.send_signal(signal.SIGTERM)
        _, stderr = process.communicate(timeout=10)
        assert process.returncode in (0, 2), stderr
        summary = json.loads((output / "summary.json").read_text())
        assert summary["final_state"] == State.SHUTDOWN
        assert summary["safety_history"][-1]["reasons"] == ["SIGTERM"]
        assert not summary["physical_output"] and summary["log"]["complete"]
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()


def test_service_never_accepts_bench_or_activation_config(tmp_path):
    from phase16.service import service_config

    assert service_config("configs/phase16/live_rgb.json").mode == Mode.LIVE_RGB_DIAGNOSTIC
    with pytest.raises(PermissionError):
        service_config("configs/phase16/haptic_bench.json")


def test_large_reference_refused_before_unbounded_read(tmp_path):
    from echotouch.runtime.config import reference_sha

    path = tmp_path / "oversized.jsonl"
    with path.open("wb") as f:
        f.truncate(67108865)  # sparse file, not a64MB memory allocation
    with pytest.raises(ValueError, match="reference byte limit"):
        reference_sha(path, 67108864)
