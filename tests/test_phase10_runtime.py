"""Unified diagnostic runtime: no physical wearable/camera required by these tests."""

import asyncio
import json
import signal
import subprocess
import sys
import time
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pytest

from echotouch.research.events import Snapshot
from echotouch.research.intelligence import EvidenceFrame
from echotouch.runtime.config import InputConfig, LogConfig, RuntimeConfig, TransportConfig
from echotouch.runtime.contracts import Mode
from echotouch.runtime.coordinator import Coordinator
from echotouch.runtime.safety import Health, State, Supervisor
from echotouch.runtime.telemetry import TraceLog
from echotouch.sensors.orbbec import Observation, Sample


def config(**kwargs):
    return RuntimeConfig(transport=TransportConfig(kind="native"), **kwargs)


def run(tmp_path, c=None, activate=True, **kwargs):
    return asyncio.run(
        Coordinator(c or config(), tmp_path / "run", activate=activate, **kwargs).execute()
    )


@pytest.mark.parametrize(
    "changes",
    [
        {"schema": True},
        {"max_age_s": 1},
        {"duration_s": float("nan")},
        {"dashboard": 1},
        {"max_frames": 0},
        {"mode": "physical_guidance"},
        {"transport": TransportConfig(kind="serial", port="/dev/not-opened")},
        {"logging": LogConfig(capacity=256, max_event_bytes=524288)},
        {"mode": Mode.LIVE},
        {"input": InputConfig(kind="live")},
        {"faults": ({"frame": 0, "kind": "unknown"},)},
    ],
)
def test_invalid_config_rejected_before_resources(changes):
    with pytest.raises((ValueError, TypeError, PermissionError)):
        config(**changes)


def test_unknown_nested_and_duplicate_config(tmp_path):
    p = tmp_path / "config.json"
    for value in [
        '{"schema":1,"unknown":true}',
        '{"schema":1,"schema":1}',
        '{"input":{"kind":"synthetic","allow_physical":true}}',
    ]:
        p.write_text(value)
        with pytest.raises((ValueError, TypeError)):
            RuntimeConfig.load(p)


def test_supervisor_physical_guidance_impossible_and_fault_latched():
    s = Supervisor(Mode.INTEGRATED)
    all_healthy = Health(**{k: True for k in asdict(Health())})
    assert s.update(all_healthy, 0) == State.READY_FOR_VALIDATION
    with pytest.raises(PermissionError):
        s.transition(State.GUIDANCE_ENABLED, 1)
    s.update(all_healthy, 1, critical=("ack_loss",))
    assert s.update(all_healthy, 2) == State.FAULT
    s.transition(State.SHUTDOWN, 3)
    assert s.update(all_healthy, 4) == State.SHUTDOWN
    with pytest.raises(ValueError):
        Health(depth=1)


def test_complete_simulated_chain_and_explicit_activation(tmp_path):
    report = run(tmp_path)
    assert report["success"], report["errors"]
    assert report["counts"]["native_acknowledged"] > 0
    assert report["physical_output"] is False and report["camera_to_actuation_ms"] is None
    rows = [json.loads(x) for x in (tmp_path / "run/trace.jsonl").read_text().splitlines()]
    ids = set()
    for row in rows:
        previous = None
        for m in row["messages"]:
            assert m["identity"] not in ids
            ids.add(m["identity"])
            assert m["parent"] == previous
            previous = m["identity"]
        assert row["physical_output"] is False
        for delivered in row["delivery"]:
            if delivered["state"] == "native_acknowledged":
                assert delivered["ack"]["op"] == 9 and delivered["packet_hex"]
                assert delivered["feedback"]["state"] == "acknowledged"
    other = tmp_path / "off"
    other.mkdir()
    disabled = run(other, activate=False)
    assert disabled["success"] and disabled["counts"].get("native_acknowledged", 0) == 0


def test_serialized_replay_same_bytes_and_logical_decisions(tmp_path):
    first = run(tmp_path)
    path = tmp_path / "run/inputs.jsonl"
    second = tmp_path / "replay"
    second.mkdir()
    c = config(mode=Mode.REPLAY, input=InputConfig(kind="evidence_replay", path=str(path)))
    replay = run(second, c)
    assert replay["success"], replay["errors"]
    assert first["inputs_sha256"] == replay["inputs_sha256"]
    assert path.read_bytes() == (second / "run/inputs.jsonl").read_bytes()
    assert first["logical_decision_sha256"] == replay["logical_decision_sha256"]


@pytest.mark.parametrize(
    "kind",
    [
        "camera_loss",
        "missing_depth",
        "slow_inference",
        "frozen",
        "empty",
        "malformed",
        "disconnect",
        "lost_ack",
        "controller_reset",
        "resources",
        "excessive_alerts",
        "queue_full",
    ],
)
def test_faults_have_explicit_transitions_and_no_guidance(tmp_path, kind):
    # Delivery faults occur at the second baseline cue, after an acknowledged first cue.
    delivery_faults = ("disconnect", "lost_ack", "controller_reset", "queue_full")
    injected_frame = 22 if kind in delivery_faults else 4
    c = config(faults=({"frame": injected_frame, "kind": kind},))
    r = run(tmp_path, c)
    assert all(s["to"] != "GUIDANCE_ENABLED" for s in r["safety_history"])
    rows = [json.loads(x) for x in (tmp_path / "run/trace.jsonl").read_text().splitlines()]
    if kind in delivery_faults:
        assert r["counts"].get("delivery_failed", 0) == 1, r["counts"]
        assert any(s["to"] == "FAULT" for s in r["safety_history"])
    elif kind == "empty":
        assert len(rows[4]["hazard"]["hazards"]) == 0
    else:
        assert rows[4]["reasons"] or rows[4]["safety_state"] == "GUIDANCE_UNAVAILABLE"
        assert not rows[4]["delivery"]


def test_trace_backpressure_is_bounded_and_terminable(tmp_path):
    log = TraceLog(tmp_path / "trace", LogConfig(capacity=1, close_timeout_s=0.1), test_delay=2)
    try:
        accepted = [log.submit({"event": i}) for i in range(20)]
        assert not all(accepted)
        assert log.snapshot()["counts"]["queue_full"] > 0
    finally:
        start = time.monotonic()
        log.close()
    assert time.monotonic() - start < 2
    assert not log.process.is_alive() and not log.complete
    log.close()


def test_existing_output_never_overwritten(tmp_path):
    output = tmp_path / "run"
    output.mkdir()
    marker = output / "summary.json"
    marker.write_text("keep")
    r = run(tmp_path)
    assert not r["success"]
    assert marker.read_text() == "keep"


class Detector:
    provenance = {"kind": "injected test only"}

    def __init__(self):
        self.closed = 0

    def detect(self, image):
        return ()

    def close(self):
        self.closed += 1


def test_rgb_without_depth_no_commands_and_cleanup(tmp_path):
    async def check():
        d = Detector()
        c = config(
            mode=Mode.INTEGRATED,
            input=InputConfig(
                kind="rgb_recording",
                path="unused",
                model_config="configs/phase7/yolox_nano_threads2.json",
            ),
        )
        co = Coordinator(c, tmp_path / "runtime", activate=True, detector=d)
        await co.startup()
        for i in range(4):
            image = np.zeros((8, 8, 3), np.uint8)
            image[i, 0] = i
            o = Observation(Sample(image, float(i), i, None), None, 1, "test", "missing_depth", 0)
            f = EvidenceFrame(float(i), str(i), 1, "test", "unavailable", None, (), True)
            row = await co.process(f, observation=o)
            assert row["hazard"]["geometry"] == "unavailable" and not row["delivery"]
        await co.close()
        await co.close()
        assert d.closed == 1 and co.core.ptr is None

    asyncio.run(check())


def test_signal_shutdown_subprocess(tmp_path):
    # Bounded live-status bench waits are separately exercised; simulation often ends
    # before a signal arrives, so wait for trace startup then signal while a slow test source runs.
    script = tmp_path / "signal_runtime.py"
    script.write_text(
        "\n".join(
            [
                "import asyncio,sys",
                "from pathlib import Path",
                "from echotouch.runtime.coordinator import Coordinator",
                "from echotouch.runtime.config import RuntimeConfig,TransportConfig",
                "async def go():",
                " cfg=RuntimeConfig(transport=TransportConfig(kind='native'))",
                " c=Coordinator(cfg,Path(sys.argv[1]))",
                " await c.startup()",
                " while not c.stop.is_set():await asyncio.sleep(.01)",
                " await c.close()",
                " print(c.supervisor.state,flush=True)",
                "if __name__=='__main__':asyncio.run(go())",
                "",
            ]
        )
    )
    output = tmp_path / "signal"
    proc = subprocess.Popen(
        [sys.executable, str(script), str(output)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        end = time.monotonic() + 10
        while (
            not (output / "trace.jsonl").exists() and proc.poll() is None and time.monotonic() < end
        ):
            time.sleep(0.02)
        time.sleep(0.1)
        proc.send_signal(signal.SIGTERM)
        stdout, stderr = proc.communicate(timeout=5)
        assert proc.returncode == 0 and "SHUTDOWN" in stdout, (stdout, stderr)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def test_repeated_capture_and_temporal_disorder_inhibit(tmp_path):
    async def check():
        co = Coordinator(config(), tmp_path / "identity", activate=True)
        await co.startup()
        f = EvidenceFrame.synthetic(Snapshot(0, (), sensor_ok=True), "one")
        await co.process(f)
        row = await co.process(replace(f, timestamp_s=0.2))
        assert "repeated_frame_identity" in row["reasons"] and not row["delivery"]
        row = await co.process(replace(f, frame_id="older"))
        assert "time_disorder" in row["reasons"] and row["safety_state"] == "FAULT"
        await co.close()

    asyncio.run(check())


def test_runtime_dashboard_is_readonly_loopback(tmp_path):
    async def check():
        import urllib.error
        import urllib.request

        co = Coordinator(config(dashboard=True, dashboard_port=0), tmp_path / "dashboard")
        try:
            try:
                await co.startup()
            except PermissionError as exc:
                if exc.errno == 1:
                    pytest.skip("loopback bind denied by sandbox; run explicit local-network check")
                raise
            f = EvidenceFrame.synthetic(Snapshot(0, (), sensor_ok=True), "one")
            await co.process(f)
            server = co.dashboard.server
            assert server.server_address[0] == "127.0.0.1"
            url = f"http://127.0.0.1:{server.server_port}"
            data = json.load(urllib.request.urlopen(url + "/api/state", timeout=2))
            assert data["row"]["runtime"]["safety_state"] != "GUIDANCE_ENABLED"
            request = urllib.request.Request(
                url + "/api/record", data=b'{"enabled":true}', method="POST"
            )
            with pytest.raises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(request, timeout=2)
            assert error.value.code == 403
        finally:
            await co.close()

    asyncio.run(check())


def test_configuration_mutation_before_startup_rejected(tmp_path):
    p = tmp_path / "policy.json"
    p.write_bytes(Path("configs/phase8/policy.json").read_bytes())
    co = Coordinator(config(policy=str(p)), tmp_path / "changed")
    value = json.loads(p.read_text())
    value["revision"] = "changed-after-load"
    p.write_text(json.dumps(value))
    report = asyncio.run(co.execute())
    assert not report["success"] and not (tmp_path / "changed").exists()


def test_clean_restart_after_fault_requires_new_coordinator(tmp_path):
    failed = run(tmp_path, config(faults=({"frame": 22, "kind": "lost_ack"},)))
    assert not failed["success"]
    other = tmp_path / "restart"
    other.mkdir()
    restarted = run(other)
    assert restarted["success"] and restarted["counts"]["native_acknowledged"] > 0


def test_cleanup_continues_after_controller_close_error(tmp_path):
    async def check():
        co = Coordinator(config(), tmp_path / "cleanup")
        await co.startup()
        real = co.client

        class Broken:
            async def close(self):
                raise OSError("injected close")

        co.client = Broken()
        await co.close()
        assert co.core.ptr is None and not co.log.process.is_alive()
        assert "cleanup_controller:OSError" in co.errors
        await real.close()

    asyncio.run(check())


def test_cli_rejects_mixed_modes_without_output(tmp_path):
    output = tmp_path / "mixed"
    r = subprocess.run(
        [
            sys.executable,
            "-m",
            "echotouch.run",
            "--runtime-config",
            "configs/phase10/simulation.json",
            "--mode",
            "live-physical",
            "--output",
            str(output),
        ],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 2 and not output.exists()


def test_capture_queue_reports_every_discarded_identity():
    from echotouch.sensors.transport import LatestObservations

    q = LatestObservations(2)
    events = []
    q.on_drop = events.append
    for i in range(3):
        o = Observation(
            Sample(np.zeros((2, 2, 3), np.uint8), float(i), i, None), None, 1, "test", "none", 0
        )
        q.put((o, 0))
    assert q.latest()[0].rgb.sequence == 2
    q.put((o, 0))
    q.discard()
    assert [(e.sequence, e.reason) for e in events] == [
        (0, "capacity_overwrite"),
        (1, "latest_frame_coalescing"),
        (2, "source_invalidation"),
    ]


def test_real_wall_slow_perception_is_rejected_after_inference(tmp_path):
    async def check():
        from echotouch.sensors.transport import LatestObservations

        class Slow(Detector):
            def detect(self, image):
                time.sleep(0.27)
                return ()

        class Camera:
            queue = LatestObservations(2)

            def start(self):
                pass

            def close(self):
                pass

            def snapshot(self):
                return {"capture_fps": None}

        c = RuntimeConfig.load(Path("configs/phase10/live_rgb.json"))
        co = Coordinator(c, tmp_path / "slow", camera=Camera(), detector=Slow())
        await co.startup()
        try:
            now = time.monotonic()
            o = Observation(
                Sample(np.zeros((8, 8, 3), np.uint8), now, 1, None), None, 1, "test", "none", 0
            )
            f = EvidenceFrame(now, "1", 1, "test", "unavailable", None, (), True)
            row = await co.process(f, observation=o)
            assert "stale_after_inference" in row["reasons"]
            assert row["safety_state"] == "DEGRADED" and not row["delivery"]
        finally:
            await co.close()

    asyncio.run(check())
