"""Compiled MCU logic and transport fault tests; never open physical hardware."""

import asyncio
import os
import pty
import shutil
import subprocess
from dataclasses import replace

import pytest

from echotouch.wearable.host import Host
from echotouch.wearable.native import NativeController
from echotouch.wearable.protocol import SIZE, BleFragments, Framer, Op, Packet, Result, fragments
from echotouch.wearable.transport import BleLink, Client, NativeLink, SerialLink


@pytest.fixture(scope="module")
def wearable_library(tmp_path_factory):
    compiler = shutil.which("c++")
    assert compiler, "C++ compiler required for firmware verification"
    output = tmp_path_factory.mktemp("wearable") / "core.so"
    subprocess.run(
        [
            compiler,
            "-std=c++17",
            "-shared",
            "-fPIC",
            "-O2",
            "-Wall",
            "-Wextra",
            "firmware/phase9/native.cpp",
            "-o",
            str(output),
        ],
        check=True,
    )
    return output


class Rig:
    def __init__(self, lib, **kwargs):
        self.core = NativeController(lib, **kwargs)
        self.host = Host()
        self.now = 1000
        self.host.receive(self.core.exchange(self.host.hello(self.now), self.now), self.now)

    def step(self, ms):
        for _ in range(ms):
            self.now += 1
            self.core.tick(self.now)

    def command(self, op, **kwargs):
        data = self.host.command(op, self.now, **kwargs)
        return self.host.receive(self.core.exchange(data, self.now), self.now)

    def enable(self):
        assert self.command(Op.ENABLE).value == Result.OK

    def start(self, **kwargs):
        return self.command(
            Op.START_PATTERN, source_ms=self.now, pattern=kwargs.pop("pattern", 1), **kwargs
        )


@pytest.fixture
def rig(wearable_library):
    r = Rig(wearable_library)
    yield r
    r.core.close()


def test_wire_crc_limits_and_native_agreement(rig):
    for op in Op:
        p = Packet(op, device=123, boot=0x123456789ABCDEF0, session=3, sequence=4, device_ms=1200)
        assert len(p.pack()) == SIZE and Packet.unpack(p.pack()) == p
    raw = bytearray(Packet(Op.HELLO).pack())
    for i in range(SIZE):
        damaged = raw.copy()
        damaged[i] ^= 1
        with pytest.raises(ValueError):
            Packet.unpack(damaged)
        assert Packet.unpack(rig.core.exchange(bytes(damaged), rig.now)).value == Result.INVALID
    for changes in ({"mask": 16}, {"priority": 3}, {"intensity": 103}, {"session": -1}):
        with pytest.raises(ValueError):
            Packet(Op.HELLO, **changes).pack()


@pytest.mark.parametrize("mask", [1, 2, 4, 8])
def test_independent_channels_duration_and_no_duplicate_replay(rig, mask):
    rig.enable()
    raw = rig.host.command(
        Op.START_PATTERN,
        rig.now,
        source_ms=rig.now,
        pattern=1,
        mask=mask,
        duration_ms=60,
        bench=True,
    )
    assert Packet.unpack(rig.core.exchange(raw, rig.now)).value == Result.OK
    assert rig.core.mask == mask
    rig.step(20)
    assert Packet.unpack(rig.core.exchange(raw, rig.now)).value == Result.DUPLICATE
    rig.step(40)
    assert rig.core.mask == 0
    assert Packet.unpack(rig.core.exchange(raw, rig.now)).value == Result.DUPLICATE
    assert rig.core.mask == 0


def test_startup_physical_gate_unauthorized_and_reboot(wearable_library):
    core = NativeController(wearable_library, dry_run=False, ready=False)
    host = Host(physical_authorized=True)
    try:
        host.receive(core.exchange(host.hello(0), 0), 0)
        assert host.receive(core.exchange(host.command(Op.ENABLE, 0), 0), 0).value == Result.LOCKED
        assert (
            host.receive(core.exchange(host.command(Op.ENABLE, 1000), 1000), 1000).value
            == Result.LOCKED
        )
        assert core.mask == 0
        assert (
            Packet.unpack(core.exchange(Packet(Op.HELLO).pack(), 1001, authorized=False)).value
            == Result.LOCKED
        )
    finally:
        core.close()
    r = Rig(wearable_library)
    try:
        r.enable()
        r.start()
        old = r.host.command(Op.HEARTBEAT, r.now, source_ms=r.now)
        r.core.close()
        r.core = NativeController(wearable_library, boot=2)
        response = r.core.exchange(old, r.now)
        assert r.core.mask == 0
        with pytest.raises(ConnectionError):
            r.host.receive(response, r.now)
    finally:
        r.core.close()


def test_stop_bypasses_pending_and_source_expiry(rig):
    rig.enable()
    rig.start()
    pending = rig.host.command(Op.HEARTBEAT, rig.now, source_ms=rig.now)
    assert pending
    stop = rig.host.command(Op.STOP_ALL, rig.now)
    assert Packet.unpack(rig.core.exchange(stop, rig.now)).value == Result.OK
    assert rig.core.mask == 0
    # A delayed old heartbeat cannot re-enable a stopped controller.
    assert Packet.unpack(rig.core.exchange(pending, rig.now)).value == Result.LOCKED
    rig.host.pending = None
    rig.host.state = "disarmed"
    rig.enable()
    rig.start(priority=2)
    rig.step(251)
    assert rig.core.mask == 0
    assert (
        Packet.unpack(
            rig.core.exchange(
                Packet(
                    Op.DEVICE_STATUS,
                    device=123,
                    boot=1,
                    session=rig.host.session,
                    sequence=20,
                    device_ms=rig.now + 100,
                ).pack(),
                rig.now,
            )
        ).flags
        & 4
        == 0
    )


def test_preemption_cooldown_duty_and_gap(rig):
    rig.enable()
    rig.start(priority=0)
    assert rig.start(pattern=2, priority=0).value == Result.PRIORITY
    assert rig.start(pattern=2, priority=2).value == Result.OK
    assert rig.core.mask == 8
    rig.step(150)
    assert rig.start().value == Result.BUSY
    rig.step(50)
    rig.command(Op.HEARTBEAT, source_ms=rig.now)
    assert rig.start().value == Result.OK
    rig.step(150)
    rig.step(50)
    rig.command(Op.HEARTBEAT, source_ms=rig.now)
    assert rig.start().value == Result.DUTY
    rig.step(700)
    rig.command(Op.ENABLE)
    assert rig.start().value == Result.OK
    rig.now += 30
    rig.core.tick(rig.now)
    assert rig.core.mask == 0
    assert rig.command(Op.ENABLE).value == Result.LOCKED


@pytest.mark.parametrize(
    "change,expected",
    [
        ({"device_ms": 999}, Result.STALE),
        ({"session": 99}, Result.SESSION),
        ({"intensity": 0}, Result.INVALID),
        ({"duration_ms": 151}, Result.INVALID),
        ({"flags": 2}, Result.INVALID),
    ],
)
def test_invalid_or_stale_command_disables(rig, change, expected):
    rig.enable()
    rig.start()
    data = Packet(
        Op.START_PATTERN,
        device=123,
        boot=1,
        session=rig.host.session,
        sequence=10,
        device_ms=1200,
        duration_ms=100,
        pattern=1,
        mask=1,
        intensity=50,
    )
    response = Packet.unpack(rig.core.exchange(replace(data, **change).pack(), rig.now))
    assert response.value == expected and rig.core.mask == 0 and not response.flags & 4


def test_changed_duplicate_sequence_and_out_of_order(rig):
    rig.enable()
    p = rig.host.command(Op.START_PATTERN, rig.now, source_ms=rig.now, pattern=1)
    rig.core.exchange(p, rig.now)
    changed = replace(Packet.unpack(p), intensity=52).pack()
    assert Packet.unpack(rig.core.exchange(changed, rig.now)).value == Result.SEQUENCE
    assert rig.core.mask == 0
    old = replace(Packet.unpack(p), sequence=1).pack()
    assert Packet.unpack(rig.core.exchange(old, rig.now)).value == Result.SEQUENCE


def test_driver_fault_and_disconnect(rig, wearable_library):
    rig.enable()
    rig.start()
    rig.core.disconnect()
    assert rig.core.mask == 0
    broken = NativeController(wearable_library, lambda mask, amp: int(mask == 0))
    r = Rig(wearable_library)
    try:
        r.core.close()
        r.core = broken
        r.host = Host()
        r.host.receive(broken.exchange(r.host.hello(1000), 1000), 1000)
        r.enable()
        assert r.start().value == Result.DRIVER
        assert broken.mask == 0
    finally:
        r.core.close()


def controls(rig, a, b, ms):
    for _ in range(ms):
        rig.now += 1
        rig.core.controls(a, b, rig.now)


def test_buttons_bounce_short_cancel_long_simultaneous_stuck(rig):
    for _ in range(5):
        controls(rig, True, False, 5)
        controls(rig, False, False, 5)
    assert rig.core.button(rig.now) is None
    controls(rig, True, False, 100)
    controls(rig, False, False, 31)
    e = Packet.unpack(rig.core.button(rig.now))
    assert (e.op, e.pattern, e.mask) == (Op.BUTTON_EVENT, 1, 1)
    assert rig.command(Op.EVENT_ACK, value=e.value).value == Result.OK
    rig.enable()
    rig.start()
    controls(rig, False, True, 31)
    assert rig.core.mask == 0
    e = Packet.unpack(rig.core.button(rig.now))
    assert (e.pattern, e.mask) == (2, 2)
    rig.command(Op.EVENT_ACK, value=e.value)
    controls(rig, True, True, 32)
    assert rig.command(Op.ENABLE).value == Result.LOCKED
    controls(rig, True, True, 5100)
    assert rig.core.mask == 0
    controls(rig, False, False, 31)
    assert rig.command(Op.ENABLE).value == Result.LOCKED
    # Only a new hello after release may clear button lockout. It still does not enable.
    cap = Packet.unpack(rig.core.exchange(Packet(Op.HELLO, value=8).pack(), rig.now))
    assert cap.op == Op.CAPABILITIES and not cap.flags & 4


def test_button_ack_retries_fail_closed_and_queue_bound(rig):
    controls(rig, True, False, 50)
    controls(rig, False, False, 31)
    first = Packet.unpack(rig.core.button(rig.now))
    assert rig.core.button(rig.now) is None
    for _ in range(2):
        rig.step(100)
        assert Packet.unpack(rig.core.button(rig.now)).value == first.value
    rig.step(100)
    assert rig.core.button(rig.now) is None
    assert rig.command(Op.ENABLE).value == Result.LOCKED


def test_framing_capacity_and_partial_timeout():
    f = Framer()
    p = Packet(Op.HELLO).pack()
    assert f.feed(p[:10], 0) == []
    assert f.feed(p[10:] + p, 1) == [Packet(Op.HELLO)] * 2
    f.feed(p[:1], 2)
    with pytest.raises(TimeoutError):
        f.tick(52)
    with pytest.raises(ValueError):
        f.feed(b"x" * 81, 53)
    with pytest.raises(ValueError):
        f.feed(b"x" * 40, 54)
    assert not f.buffer


def test_host_deadlines_retries_identity_and_no_auto_enable(rig):
    assert rig.host.state == "disarmed"
    rig.enable()
    raw = rig.host.command(Op.START_PATTERN, rig.now, source_ms=rig.now, pattern=1)
    rig.core.exchange(raw, rig.now)  # lose ACK
    with pytest.raises(RuntimeError):
        rig.host.retry(rig.now + 1)
    assert rig.host.state == "disconnected"
    rig.host = Host()
    rig.host.receive(rig.core.exchange(rig.host.hello(rig.now), rig.now), rig.now)
    assert rig.core.mask == 0 and rig.host.state == "disarmed"
    rig.host.command(Op.DEVICE_STATUS, rig.now)
    rig.host.retry(rig.now + 1)
    with pytest.raises(RuntimeError):
        rig.host.retry(rig.now + 2)
    rig.host = Host(expected_device=999)
    with pytest.raises(ValueError):
        rig.host.receive(rig.core.exchange(rig.host.hello(rig.now), rig.now), rig.now)


def test_async_native_adapter_and_lost_ack(wearable_library):
    async def run():
        core = NativeController(wearable_library)
        client = Client(NativeLink(core))
        try:
            assert (await client.open()).op == Op.CAPABILITIES
            assert client.host.state == "disarmed"
            await client.command(Op.ENABLE)
            await client.command(Op.START_PATTERN, source_ms=client.clock(), pattern=1)
            assert core.mask == 1
            client.link.drop_ack = True
            with pytest.raises(TimeoutError):
                await client.command(Op.DEVICE_STATUS)
            assert core.mask == 0 and client.host.state == "disconnected"
        finally:
            await client.close()
            core.close()

    asyncio.run(run())


def test_real_serial_adapter_on_pty():
    async def run():
        master, slave = pty.openpty()
        link = SerialLink(os.ttyname(slave))
        try:
            await link.open()
            p = Packet(Op.HELLO).pack()
            await link.write(p)
            assert os.read(master, 40) == p
            os.write(master, p[:8])
            os.write(master, p[8:])
            assert await link.read() == p
            os.close(master)
            master = None
            with pytest.raises((ConnectionError, OSError)):
                await link.read()
        finally:
            await link.close()
            os.close(slave)
            if master is not None:
                os.close(master)

    asyncio.run(run())


def test_ble_requires_security_mtu_and_bounded_notifications():
    class Fake:
        is_connected = True
        mtu_size = 23
        disconnected = False

        def __init__(self, *a, **k):
            pass

        async def connect(self):
            pass

        async def disconnect(self):
            self.disconnected = True

    async def run():
        async def insecure(c):
            return False

        link = BleLink("test", security_check=insecure, client_factory=Fake)
        with pytest.raises(PermissionError):
            await link.open()
        for _ in range(5):
            for part in fragments(Packet(Op.HELLO).pack()):
                link.notification(None, part)
        assert link.fault == "QueueFull" and link.queue.qsize() == 4
        await link.close()

    asyncio.run(run())


def test_ble_fragments_crc_order_timeout():
    data = Packet(Op.HELLO).pack()
    parts = fragments(data)
    assert list(map(len, parts)) == [20, 20, 6]
    f = BleFragments()
    assert f.feed(parts[0], 0) is None
    assert f.feed(parts[1], 1) is None
    assert f.feed(parts[2], 2) == data
    with pytest.raises(ValueError):
        f.feed(parts[1], 3)
    f.feed(parts[0], 4)
    with pytest.raises(TimeoutError):
        f.feed(parts[1], 54)


def test_millis_wrap_and_clock_gap_retains_lockout(rig):
    # Initialize during startup, then jump while outputs have never activated.
    rig.now = 0xFFFFFFF0
    rig.core.tick(rig.now)
    # Supply device-domain commands directly across the 32-bit rollover.
    base = Packet(
        Op.ENABLE, device=123, boot=1, session=rig.host.session, sequence=1, device_ms=100
    )
    assert Packet.unpack(rig.core.exchange(base.pack(), rig.now)).value == Result.OK
    start = replace(
        base, op=Op.START_PATTERN, sequence=2, duration_ms=60, pattern=1, mask=1, intensity=30
    )
    assert Packet.unpack(rig.core.exchange(start.pack(), rig.now)).value == Result.OK
    for t in range(1, 61):
        rig.core.tick((rig.now + t) & 0xFFFFFFFF)
    assert rig.core.mask == 0
    # An unobserved interval cannot reset duty and immediately permit new output.
    now = (rig.now + 700) & 0xFFFFFFFF
    rig.core.tick(now)
    hello = Packet.unpack(rig.core.exchange(Packet(Op.HELLO, value=1).pack(), now))
    en = replace(base, session=hello.session, sequence=1, device_ms=now + 200)
    assert Packet.unpack(rig.core.exchange(en.pack(), now)).value == Result.LOCKED


def test_bounded_button_queue_and_firmware_permanent_fault(rig):
    for _ in range(9):
        controls(rig, True, False, 31)
        controls(rig, False, False, 31)
    assert rig.command(Op.ENABLE).value == Result.LOCKED
    rig.core.fault()
    cap = Packet.unpack(rig.core.exchange(Packet(Op.HELLO).pack(), rig.now))
    assert cap.op == Op.COMMAND_REJECT and rig.core.mask == 0


def test_ble_secure_link_writes_fragments_and_delivers_response():
    class Characteristic:
        uuid = "status"

    class Fake:
        is_connected = True
        writes = []
        disconnected = False

        class Services:
            def get_service(self, u):
                return self

            def get_characteristic(self, u):
                return self

        services = Services()

        def __init__(self, *a, **k):
            self.writes = []

        async def connect(self):
            pass

        async def disconnect(self):
            self.disconnected = True

        async def start_notify(self, u, cb):
            pass

        async def write_gatt_char(self, u, d, response):
            self.writes.append(d)

    async def run():
        async def secure(c):
            return True

        link = BleLink("provisioned", security_check=secure, client_factory=Fake)
        await link.open()
        data = Packet(Op.HELLO).pack()
        await link.write(data)
        assert link.client.writes == fragments(data)
        for part in fragments(data):
            link.notification(Characteristic(), part)
        assert await link.read() == data
        await link.close()

    asyncio.run(run())


@pytest.mark.parametrize(
    "field,value", [("op", Op.DEVICE_STATUS), ("flags", 0x8000), ("value", 999)]
)
def test_host_rejects_semantically_invalid_ack(rig, field, value):
    data = rig.host.command(Op.ENABLE, rig.now)
    response = Packet.unpack(rig.core.exchange(data, rig.now))
    with pytest.raises(ValueError):
        rig.host.receive(replace(response, **{field: value}).pack(), rig.now)
    assert rig.host.state == "disconnected"


def test_virtual_cli_status_watch_never_enables(tmp_path):
    import json
    import sys

    output = tmp_path / "diagnostic.json"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "echotouch.wearable.cli",
            "--mode",
            "virtual",
            "--watch",
            "0.06",
            "--output",
            str(output),
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    report = json.loads(output.read_text())
    assert report["dry_run"] is True and report["status_samples"]
    assert all(s["mask"] == 0 and not s["flags"] & 4 for s in report["status_samples"])
    assert not any(e.get("op") == "ENABLE" for e in report["events"])


def test_fault_event_once_and_host_closes(rig):
    rig.enable()
    rig.start()
    rig.core.fault()
    event = rig.core.fault_event(rig.now)
    assert Packet.unpack(event).op == Op.FAULT
    assert rig.core.fault_event(rig.now) is None
    with pytest.raises(ConnectionError):
        rig.host.receive(event, rig.now)
    assert rig.host.state == "disconnected" and rig.core.mask == 0


def test_read_only_status_cannot_extend_active_source_deadline(rig):
    rig.enable()
    # Observation is150ms old: original source deadline is now+100ms,
    # earlier than the150ms pattern duration.
    assert rig.command(Op.START_PATTERN, source_ms=rig.now - 150, pattern=1).value == Result.OK
    rig.step(50)
    assert rig.command(Op.DEVICE_STATUS).flags & 4
    assert rig.core.mask == 1
    rig.step(50)
    assert rig.core.mask == 0
    # Polling must not keep ENABLE alive either.
    assert not rig.command(Op.DEVICE_STATUS).flags & 4


def test_explicit_enable_never_retains_an_old_pattern(rig):
    rig.enable()
    rig.start()
    rig.step(20)
    assert rig.core.mask == 1
    assert rig.command(Op.ENABLE).value == Result.OK
    assert rig.core.mask == 0
