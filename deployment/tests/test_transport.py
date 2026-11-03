"""Fault-injection contracts; these are not radio, firmware or motor measurements."""

from dataclasses import replace

import pytest

from deployment.mock import Host, ReconnectPolicy, Wrist
from deployment.protocol import ACK, COMMAND, Acknowledgment, Command, Op, Result, State


def packet(seq=0, now=0, op=Op.ALERT, session=7, **kwargs):
    fields = {"duration_ms": 150, "motor_mask": 1, "amplitude": 80} if op == Op.ALERT else {}
    fields.update(kwargs)
    return Command(op, session, seq, (now + 300) & 0xFFFFFFFF, **fields).pack()


def armed(now=0):
    wrist = Wrist()
    wrist.connect(7, now, authorized=True)
    assert wrist.receive(packet(op=Op.ARM, now=now), now).result == Result.ACCEPTED
    return wrist


def test_wire_roundtrip_and_default_att_payload():
    command = Command(Op.ALERT, 7, 2, 400, 150, 15, 80)
    assert COMMAND.size == ACK.size == 20
    assert Command.unpack(command.pack()) == command
    ack = armed().receive(command.pack(), 100)
    assert Acknowledgment.unpack(ack.pack()) == ack


@pytest.mark.parametrize(
    "change",
    [
        {"session": 0},
        {"sequence": -1},
        {"sequence": 65536},
        {"sequence": True},
        {"expires_ms": 1 << 32},
        {"duration_ms": 0},
        {"duration_ms": 301},
        {"motor_mask": 0},
        {"motor_mask": 16},
        {"amplitude": 0},
        {"amplitude": 128},
        {"op": 9},
        {"op": Op.ARM},
    ],
)
def test_wire_rejects_invalid_commands(change):
    with pytest.raises(ValueError):
        replace(Command(Op.ALERT, 7, 1, 300, 150, 1, 80), **change).pack()


@pytest.mark.parametrize("index,value", [(0, 2), (1, 99), (16, 1), (17, 1), (18, 1)])
def test_unsupported_wire_fields_do_not_actuate(index, value):
    wrist = armed()
    payload = bytearray(packet(seq=1))
    payload[index] = value
    assert wrist.receive(bytes(payload), 0).result == Result.INVALID
    assert wrist.bus.levels == [0] * 4


@pytest.mark.parametrize("length", [0, 1, 19, 21, 40])
def test_invalid_lengths(length):
    wrist = armed()
    assert wrist.receive(bytes(length), 0).result == Result.INVALID


def test_expiry_truncates_pulse_and_heartbeat_cannot_extend_it():
    wrist = armed()
    command = Command(Op.ALERT, 7, 1, 100, 300, 1, 80)
    assert wrist.receive(command.pack(), 0).result == Result.ACCEPTED
    assert wrist.receive(packet(seq=2, op=Op.HEARTBEAT, now=80), 80).result == Result.ACCEPTED
    wrist.tick(100)
    assert wrist.pulses[0].end == 100
    assert not wrist.bus.enabled


@pytest.mark.parametrize("expiry", [0, 501, 0xFFFFFFFF])
def test_stale_or_excessively_future(expiry):
    wrist = armed()
    command = Command(Op.ALERT, 7, 1, expiry, 150, 1, 80)
    assert wrist.receive(command.pack(), 0).result == Result.STALE
    assert wrist.active is None


def test_deadline_wrap_and_monotonic_clock():
    now = (1 << 32) - 50
    wrist = armed(now)
    assert wrist.receive(packet(seq=1, now=now), now).result == Result.ACCEPTED
    wrist.tick(now + 150)
    assert not wrist.bus.enabled
    with pytest.raises(ValueError):
        wrist.tick(now)


def test_duplicate_lost_ack_does_not_replay_or_extend_lease():
    wrist = armed()
    payload = packet(seq=1)
    wrist.receive(payload, 0)  # drop original ACK
    lease = wrist.lease_end
    assert wrist.receive(payload, 100).result == Result.DUPLICATE
    assert len(wrist.pulses) == 1
    assert wrist.lease_end == lease
    assert wrist.receive(packet(seq=1, amplitude=81), 110).result == Result.INVALID
    wrist.tick(500)
    assert not wrist.armed and not wrist.bus.enabled


def test_rejected_duplicate_remains_rejected():
    wrist = armed()
    payload = Command(Op.ALERT, 7, 1, 0, 150, 1, 80).pack()
    assert wrist.receive(payload, 0).result == Result.STALE
    assert wrist.receive(payload, 1).result == Result.STALE


def test_out_of_order_wrap_and_cache_eviction():
    wrist = armed()
    for seq in range(1, 70):
        wrist.receive(packet(seq=seq, op=Op.HEARTBEAT), 0)
    assert len(wrist.seen) == 64
    assert wrist.receive(packet(seq=1), 0).result == Result.OUT_OF_ORDER
    wrist.receive(packet(seq=65535, op=Op.HEARTBEAT), 0)
    assert wrist.receive(packet(seq=0), 0).result == Result.OUT_OF_ORDER


def test_old_stop_always_disarms_and_does_not_restart():
    wrist = armed()
    wrist.receive(packet(seq=2), 0)
    stopped = Command(Op.STOP, 7, 0, 0).pack()
    assert wrist.receive(stopped, 30).result == Result.ACCEPTED
    assert wrist.receive(stopped, 40).result == Result.ACCEPTED
    assert not wrist.armed and not wrist.bus.enabled
    assert wrist.pulses[0].end == 30


def test_disconnect_reconnect_and_wrong_session():
    wrist = armed()
    old = packet(seq=1)
    wrist.receive(old, 0)
    wrist.disconnect(20)
    assert not wrist.bus.enabled
    with pytest.raises(ValueError):
        wrist.connect(7, 30, authorized=True)
    wrist.connect(8, 30, authorized=True)
    assert wrist.receive(old, 30).result == Result.WRONG_SESSION
    assert wrist.receive(packet(seq=0, now=30, session=8), 30).result == Result.NEEDS_ARM
    assert not wrist.bus.enabled


def test_unauthorized_connect_never_arms():
    wrist = Wrist()
    with pytest.raises(PermissionError):
        wrist.connect(7, 0, authorized=False)
    assert wrist.state == State.DISCONNECTED
    assert wrist.receive(packet(op=Op.ARM), 0).result == Result.WRONG_SESSION


def test_local_pause_cannot_be_overridden_remotely():
    wrist = armed()
    wrist.receive(packet(seq=1), 0)
    wrist.pause(True, 10)
    assert wrist.receive(packet(seq=2, op=Op.ARM, now=20), 20).result == Result.PAUSED
    assert not wrist.bus.enabled
    wrist.pause(False, 30)
    assert wrist.receive(packet(seq=3, now=30), 30).result == Result.NEEDS_ARM


def test_local_modes_disarm_and_reduce_amplitude():
    wrist = armed()
    wrist.set_mode(1, 0)
    wrist.receive(packet(seq=1, op=Op.ARM), 0)
    wrist.receive(packet(seq=2, amplitude=100), 0)
    assert wrist.bus.levels == [63, 0, 0, 0]
    wrist.set_mode(2, 1)
    assert wrist.state == State.PAUSED
    assert wrist.receive(packet(seq=3, op=Op.ARM, now=1), 1).result == Result.PAUSED


def test_low_battery_stops_and_requires_rearm_after_recovery():
    wrist = armed()
    wrist.receive(packet(seq=1), 0)
    wrist.battery(10, 3300, 10)
    assert not wrist.bus.enabled
    ack = wrist.receive(packet(seq=2, op=Op.ARM, now=20), 20)
    assert ack.result == Result.LOW_BATTERY
    assert ack.battery_percent == 10 and ack.battery_mv == 3300
    wrist.battery(30, 3700, 30)
    assert not wrist.armed


def test_driver_failure_disables_without_i2c_and_stays_latched():
    wrist = armed()
    wrist.bus.fail_channel = 2
    ack = wrist.receive(packet(seq=1, motor_mask=15), 0)
    assert ack.result == Result.DRIVER_FAULT
    assert wrist.state == State.FAULT and not wrist.bus.enabled
    assert wrist.bus.levels == [0] * 4
    wrist.connect(8, 10, authorized=True)
    assert wrist.receive(packet(op=Op.ARM, session=8, now=10), 10).result == Result.DRIVER_FAULT


def test_all_motor_writes_are_isolated():
    wrist = armed()
    wrist.receive(packet(seq=1, motor_mask=15), 0)
    selections = [e["select"] for e in wrist.bus.log if "select" in e]
    assert selections == [1, 0, 2, 0, 4, 0, 8, 0]
    assert {e["address"] for e in wrist.bus.log} == {0x70, 0x5A}


def test_off_time_and_sliding_duty_limit():
    wrist = armed()
    wrist.receive(packet(seq=1, duration_ms=300), 0)
    assert wrist.receive(packet(seq=2, now=100), 100).result == Result.RATE_LIMITED
    assert wrist.receive(packet(seq=3, now=320), 320).result == Result.RATE_LIMITED
    assert wrist.receive(packet(seq=4, now=350), 350).result == Result.RATE_LIMITED
    assert wrist.receive(packet(seq=5, now=350, duration_ms=100), 350).result == Result.ACCEPTED
    wrist.receive(packet(seq=6, op=Op.HEARTBEAT, now=600), 600)
    assert wrist.receive(packet(seq=7, now=650), 650).result == Result.RATE_LIMITED


def test_lease_timeout_requires_new_arm():
    wrist = armed()
    wrist.tick(500)
    assert wrist.receive(packet(seq=1, op=Op.HEARTBEAT, now=500), 500).result == Result.NEEDS_ARM


def host_and_wrist():
    host = Host(7)
    wrist = Wrist()
    wrist.connect(7, 0, authorized=True)
    host.observe(0)
    payload = host.prepare(Op.ARM, 0)
    assert host.acknowledge(wrist.receive(payload, 0).pack(), 0)
    return host, wrist


def test_host_ack_loss_retry_is_exact_then_timeout_stop():
    host, wrist = host_and_wrist()
    payload = host.prepare(Op.ALERT, 0, duration_ms=150, mask=1, amplitude=80)
    wrist.receive(payload, 0)
    assert host.tick(100) == payload
    assert wrist.receive(payload, 100).result == Result.DUPLICATE
    host.observe(200)
    stop = host.tick(200)
    assert Command.unpack(stop).op == Op.STOP
    wrist.receive(stop, 200)
    assert host.closed and not wrist.armed
    assert host.pending is None


def test_host_accepts_duplicate_ack_without_second_pulse():
    host, wrist = host_and_wrist()
    payload = host.prepare(Op.ALERT, 0, duration_ms=150, mask=1, amplitude=80)
    wrist.receive(payload, 0)
    retry = host.tick(100)
    assert host.acknowledge(wrist.receive(retry, 100).pack(), 100)
    assert len(wrist.pulses) == 1


def test_source_silence_stops_even_when_transport_is_working():
    host, wrist = host_and_wrist()
    host.observe(100)
    payload = host.prepare(Op.ALERT, 100, duration_ms=300, mask=1, amplitude=80)
    host.acknowledge(wrist.receive(payload, 100).pack(), 100)
    stop = host.tick(350)
    wrist.receive(stop, 350)
    assert wrist.pulses[0].end == 350
    assert not wrist.bus.enabled and host.closed


def test_wrong_and_late_ack_and_single_pending():
    host, wrist = host_and_wrist()
    payload = host.prepare(Op.HEARTBEAT, 0, ttl_ms=50)
    ack = wrist.receive(payload, 0)
    assert not host.acknowledge(replace(ack, session=8).pack(), 1)
    assert not host.acknowledge(replace(ack, sequence=300).pack(), 2)
    with pytest.raises(RuntimeError):
        host.prepare(Op.HEARTBEAT, 3)
    assert not host.acknowledge(ack.pack(), 50)
    assert host.closed and not host.armed
    stop = host.tick(50)
    assert Command.unpack(stop).op == Op.STOP


def test_host_reconnect_discards_pending_and_old_ack():
    old, wrist = host_and_wrist()
    pending = old.prepare(Op.HEARTBEAT, 0)
    ack = wrist.receive(pending, 0)
    old.shutdown(1)
    wrist.disconnect(1)
    wrist.connect(8, 2, authorized=True)
    new = Host(8)
    new.observe(2)
    new.prepare(Op.ARM, 2)
    assert not new.acknowledge(ack.pack(), 2)
    assert not new.armed


def test_host_requires_fresh_source_and_session_renewal():
    host = Host(7)
    with pytest.raises(RuntimeError):
        host.prepare(Op.ARM, 0)
    host.observe(0)
    host.sequence = 65536
    with pytest.raises(RuntimeError):
        host.prepare(Op.ARM, 0)


def test_reconnect_backoff_is_bounded_and_resettable():
    policy = ReconnectPolicy()
    assert policy.failed(0) == 250
    assert not policy.due(249)
    assert policy.due(250)
    assert policy.failed(250) == 750
    for _ in range(20):
        previous = policy.now
        next_time = policy.failed(previous)
        assert next_time - previous <= 8000
    policy.connected()
    assert not policy.due(policy.now)
    assert policy.failed(policy.now) - policy.now == 250
    with pytest.raises(ValueError):
        policy.failed(policy.now, jitter_ms=9999)
