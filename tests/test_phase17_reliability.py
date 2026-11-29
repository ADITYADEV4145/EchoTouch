"""Reliability controls use explicit fixtures, never physical validation."""

import asyncio
from dataclasses import replace

import pytest

from echotouch.runtime.config import IntegrationConfig, RuntimeConfig, TransportConfig
from echotouch.runtime.contracts import Mode
from echotouch.runtime.coordinator import Coordinator
from echotouch.runtime.reliability import HealthProfile, LinuxHealth, apply_health, assess
from echotouch.runtime.safety import Health, State, Supervisor
from phase17.analysis import endurance, mechanical, power, wireless
from phase17.session import bench_config


def put(root, path, value):
    p = root / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value)


def test_unknown_sensors_are_not_zero_or_qualification(tmp_path):
    row = LinuxHealth(root=tmp_path).sample()
    assert row["memory_available_mb"] is None and row["thermal"] == {}
    assert row["power"] == {} and row["cpu_busy_percent"] is None
    a = assess(row, HealthProfile())
    assert a["status"] == "BLOCKED" and not a["critical"]
    assert not apply_health(Health(), a).calibration


def test_linux_units_labels_and_cpu_deltas(tmp_path):
    put(tmp_path, "proc/stat", "cpu 10 0 10 80 0 0 0 0 0 0\n")
    put(tmp_path, "proc/meminfo", "MemAvailable: 102400 kB\nMemTotal: 204800 kB\n")
    put(tmp_path, "proc/self/status", "VmRSS: 2048 kB\n")
    put(tmp_path, "sys/class/thermal/thermal_zone0/type", "soc\n")
    put(tmp_path, "sys/class/thermal/thermal_zone0/temp", "50000\n")
    put(tmp_path, "sys/class/hwmon/hwmon2/name", "ina232\n")
    put(tmp_path, "sys/class/hwmon/hwmon2/power1_input", "12000000\n")
    put(tmp_path, "sys/class/hwmon/hwmon2/in1_input", "12000\n")
    put(tmp_path, "sys/class/hwmon/hwmon2/curr1_input", "1000\n")
    reader = LinuxHealth(root=tmp_path)
    assert reader.sample()["cpu_busy_percent"] is None
    put(tmp_path, "proc/stat", "cpu 30 0 30 140 0 0 0 0 0 0\n")
    row = reader.sample()
    assert row["cpu_busy_percent"] == 40
    assert row["memory_available_mb"] == 100 and row["process_rss_mb"] == 2
    assert row["thermal"]["thermal_zone0:soc"] == 50
    assert row["power"]["hwmon2:ina232"]["watts"] == 12
    assert row["power"]["hwmon2:ina232"]["volts"] == 12
    assert row["power"]["hwmon2:ina232"]["amps"] == 1


def test_exact_sensor_threshold_and_sticky_supervisor():
    profile = HealthProfile(
        thermal_limits_c={"thermal_zone0:soc": 70},
        power_sensor="hwmon2:ina232",
        voltage_range_v=(11, 13),
        min_available_mb=100,
    )
    row = {
        "thermal": {"thermal_zone0:soc": 71},
        "power": {"hwmon2:ina232": {"volts": 10}},
        "memory_available_mb": 50,
    }
    a = assess(row, profile)
    assert a["status"] == "FAIL" and set(a["critical"]) == {"thermal_limit", "voltage_limit"}
    h = apply_health(Health(operator=True), a)
    s = Supervisor(Mode.SIMULATION, integration=True)
    assert s.update(h, 1) == State.FAULT
    assert s.update(Health(), 2) == State.FAULT
    assert not h.operator and not h.resources


def test_missing_required_sensor_revokes_resources():
    a = assess(
        {"thermal": {}, "power": {}, "memory_available_mb": None},
        HealthProfile(thermal_limits_c={"thermal_zone0:soc": 70}),
    )
    assert a["status"] == "BLOCKED" and a["missing"]
    assert not apply_health(Health(operator=True), a).operator
    assert not apply_health(Health(), a).resources


@pytest.mark.parametrize("value", [-1, float("nan"), True])
def test_bad_limits_refused(value):
    with pytest.raises(ValueError):
        HealthProfile(min_available_mb=value)


def test_reader_bounds_malformed_and_permissions(tmp_path):
    put(tmp_path, "proc/meminfo", "x" * 20000)
    put(tmp_path, "sys/class/thermal/thermal_zone0/type", "bad\n")
    put(tmp_path, "sys/class/thermal/thermal_zone0/temp", "nan\n")
    row = LinuxHealth(root=tmp_path).sample()
    assert row["memory_available_mb"] is None and row["thermal"] == {}
    assert row["read_errors"]


def test_mechanical_measurements_and_missing():
    assert mechanical({"components": []})["status"] == "BLOCKED"
    components = [
        dict(id="cane", mass_kg=1, x_m=0, evidence="scale1", baseline=True),
        dict(id="camera_mount_cable", mass_kg=0.2, x_m=0.5, evidence="scale2", baseline=False),
    ]
    r = mechanical({"components": components})
    assert r["added_mass_kg"] == 0.2 and r["center_of_mass_x_m"] == pytest.approx(1 / 12)
    assert r["status"] == "PASS" and r["mechanical_safety_validated"] is False
    components[1]["mass_kg"] = None
    assert mechanical({"components": components})["status"] == "BLOCKED"


def test_power_energy_scope_and_gaps():
    rows = [dict(t_s=i, watts=12, domain="compute_input", evidence="meter1") for i in range(3)]
    r = power(rows, max_gap_s=1.5)
    assert r["energy_wh"] == pytest.approx(24 / 3600) and r["runtime_hours"] is None
    assert power([rows[0], {**rows[1], "domain": "motor_rail"}])["status"] == "FAIL"
    assert power([rows[0], {**rows[1], "t_s": 5}])["status"] == "BLOCKED"


def test_wireless_duplicates_loss_and_latency():
    rows = [
        dict(kind="send", session="a", sequence=1, t_s=1, expiry_s=2),
        dict(kind="ack", session="a", sequence=1, t_s=1.1),
        dict(kind="ack", session="a", sequence=1, t_s=1.2),
        dict(kind="send", session="a", sequence=2, t_s=2, expiry_s=3),
    ]
    r = wireless(rows)
    assert r["acknowledged"] == 1 and r["sent"] == 2 and r["duplicate_acks"] == 1
    assert r["ack_fraction"] == 0.5 and r["p95_ack_ms"] is None
    assert r["physical_delivery_verified"] is False


def test_wireless_late_and_clock_disorder():
    rows = [
        dict(kind="send", session="a", sequence=1, t_s=1, expiry_s=1.2),
        dict(kind="ack", session="a", sequence=1, t_s=1.3),
    ]
    assert wireless(rows)["expired_acks"] == 1
    rows[1]["t_s"] = 0.5
    assert wireless(rows)["status"] == "FAIL"


def test_endurance_truncation_no_independent_frame_claim():
    r = endurance(
        [
            {"monotonic_s": 0, "assessment": {"status": "PASS"}},
            {"monotonic_s": 2, "assessment": {"status": "PASS"}},
        ],
        duration_s=10,
    )
    assert r["status"] == "FAIL" and "duration_incomplete" in r["failures"]
    assert r["independent_sessions"] == 1 and not r["physical_validation"]


def test_bench_config_no_actuation_or_escalation():
    c = RuntimeConfig(schema=2)
    result = bench_config(c, 60)
    assert result.duration_s == 60 and result.transport.kind == "none"
    with pytest.raises(PermissionError):
        bench_config(replace(c, transport=TransportConfig(kind="native")), 60)
    with pytest.raises(ValueError):
        bench_config(c, 301)


def test_optional_profile_runtime_logs_and_stops(tmp_path):
    import json

    p = tmp_path / "profile.json"
    p.write_text(json.dumps({"schema": 1, "min_available_mb": 10**12}))
    c = RuntimeConfig(schema=2, integration=IntegrationConfig(health_profile=str(p)), max_frames=40)
    result = asyncio.run(Coordinator(c, tmp_path / "run").execute())
    assert result["system_health"]["samples"] >= 1
    assert result["system_health"]["latest"]["assessment"]["status"] in ("FAIL", "BLOCKED")
    assert result["physical_output"] is False
    assert any(x["to"] in ("DEGRADED", "FAULT") for x in result["safety_history"])


def test_monitor_failure_latches_and_log_full_stops(tmp_path):
    import json
    from types import SimpleNamespace

    from echotouch.runtime.health_monitor import HealthMonitor

    p = tmp_path / "profile.json"
    p.write_text(json.dumps({"schema": 1}))

    class Owner:
        health = Health()
        latched_operator = True
        supervisor = Supervisor(Mode.SIMULATION, integration=True)
        log = SimpleNamespace(submit=lambda row: False)
        stopped = False
        counts = {}
        client = None

        def fault(self, reason, now, critical=False):
            self.supervisor.update(self.health, now, critical=(reason,) if critical else ())

        async def _stop_output(self):
            self.stopped = True

    owner = Owner()
    monitor = HealthMonitor(owner, p)
    asyncio.run(monitor.sample())
    assert owner.stopped and owner.supervisor.state == State.FAULT


def test_health_merge_cannot_clear_existing_camera_or_mount_failure():
    a = assess(
        {"thermal": {}, "power": {}, "memory_available_mb": 200},
        HealthProfile(min_available_mb=100),
    )
    h = apply_health(Health(camera=False, calibration=False, resources=False), a)
    assert not h.camera and not h.calibration and not h.resources


def test_invalid_mechanical_and_power_numbers():
    assert (
        mechanical(
            {"components": [dict(id="a", baseline=True, mass_kg=True, x_m=0, evidence="x")]}
        )["status"]
        == "BLOCKED"
    )
    assert (
        power([dict(t_s=1, watts=float("nan"), domain="a", evidence="x")] * 2)["status"] == "FAIL"
    )


def test_wireless_sequence_reuse_and_unknown_ack():
    rows = [
        dict(kind="ack", session="a", sequence=1, t_s=0),
        dict(kind="send", session="a", sequence=1, t_s=1, expiry_s=2),
        dict(kind="send", session="a", sequence=1, t_s=1.1, expiry_s=2),
    ]
    r = wireless(rows)
    assert r["status"] == "FAIL" and r["unknown_acks"] == 1


def test_stale_sampler_reaches_existing_supervisor(tmp_path):
    import time
    from types import SimpleNamespace

    async def run():
        c = Coordinator(RuntimeConfig(schema=2), tmp_path / "not-started")

        async def idle():
            await asyncio.Event().wait()

        task = asyncio.create_task(idle())
        c.health_monitor = SimpleNamespace(
            task=task,
            latest={"monotonic_s": time.monotonic() - 10},
            profile=HealthProfile(interval_s=0.5),
        )

        async def stop_output():
            pass

        c._stop_output = stop_output
        supervision = asyncio.create_task(c.supervise_integration())
        await asyncio.sleep(0.06)
        c.stop.set()
        await supervision
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        assert c.supervisor.state == State.FAULT and "health_monitor_stale" in c.errors

    asyncio.run(run())


def test_bad_profile_rejected_during_config_validation(tmp_path):
    import json

    p = tmp_path / "bad-profile.json"
    p.write_text(json.dumps({"schema": 1, "thermal_limits_c": {"x": True}}))
    with pytest.raises(ValueError):
        RuntimeConfig(schema=2, integration=IntegrationConfig(health_profile=str(p))).references()


def test_endurance_rejects_silent_sample_gap():
    rows = [{"monotonic_s": t, "assessment": {"status": "PASS"}} for t in (0, 30, 60)]
    r = endurance(rows, 60)
    assert r["status"] == "FAIL" and "telemetry_gap" in r["failures"]


def test_endurance_startup_failure_still_writes_report(tmp_path, monkeypatch):
    import json

    import phase17.session as module

    p = tmp_path / "profile.json"
    p.write_text(json.dumps({"schema": 1}))
    c = RuntimeConfig(schema=2, integration=IntegrationConfig(health_profile=str(p)))

    class FailedCoordinator:
        def __init__(self, config, output):
            self.output = output

        async def execute(self):
            self.output.mkdir()
            return {"success": False, "counts": {}}

    monkeypatch.setattr(module, "Coordinator", FailedCoordinator)
    result = asyncio.run(module.session(c, 60, tmp_path / "run"))
    assert result["status"] == "FAIL" and "runtime_failed" in result["failures"]
    assert (tmp_path / "run/endurance.json").exists()


def test_shutdown_does_not_misreport_cancelled_sampler(tmp_path):
    from types import SimpleNamespace

    async def run():
        c = Coordinator(RuntimeConfig(schema=2), tmp_path / "not-started")
        task = asyncio.create_task(asyncio.sleep(0))
        await task
        c.health_monitor = SimpleNamespace(task=task, latest=None, profile=HealthProfile())
        supervise = asyncio.create_task(c.supervise_integration())
        await asyncio.sleep(0.005)
        c.stop.set()
        await supervise
        assert c.supervisor.state == State.STARTING and not c.errors

    asyncio.run(run())
