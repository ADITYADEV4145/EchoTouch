"""Compiled production decision logic with virtual pins only; no physical evidence."""

import asyncio
import subprocess
from dataclasses import replace

import pytest

from echotouch.wearable.transport import Client, NativeLink
from echotouch.wristband.host import Host
from echotouch.wristband.native import NativeController
from echotouch.wristband.protocol import BleFragments, Framer, Op, Packet, Result, fragments
from echotouch.wristband.transport import BleLink


@pytest.fixture(scope="session")
def library(tmp_path_factory):
    p = tmp_path_factory.mktemp("wristband") / "core.so"
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-O2",
            "-shared",
            "-fPIC",
            "firmware/phase15/native.cpp",
            "-o",
            str(p),
        ],
        check=True,
    )
    return p


@pytest.fixture
def bench(library):
    core = NativeController(library)
    host = Host()
    now = 1000
    host.receive(core.exchange(host.hello(now), now), now)

    def command(op, now=1000, **kw):
        core.tick(now)
        return host.receive(core.exchange(host.command(op, now, **kw), now), now)

    yield core, host, command
    core.close()


def advance(core, start, end):
    for t in range(start + 1, end + 1):
        core.tick(t)


def test_native_constructor_flags_and_boot_off(library):
    for kw, expected in [({}, 1), ({"persistence_valid": False}, 5), ({"latched": True}, 1)]:
        core = NativeController(library, **kw)
        assert core.mask == 0 and core.lib.wristband_state(core.ptr) == expected
        assert core.changes == [(0, 0, 0, 0)]
        core.close()


def test_four_independent_channels_and_amplitudes(bench):
    c, h, send = bench
    send(Op.ENABLE_BENCH_OUTPUT)
    for i, duration in enumerate((40, 60, 80, 100)):
        send(
            Op.PLAY_PATTERN,
            source_ms=1000,
            pattern=1,
            mask=1 << i,
            duration_ms=duration,
            intensity=20 + i,
        )
    assert c.mask == 15 and c.changes[-1] == (20, 21, 22, 23)
    for t, expected in [(1040, 14), (1060, 12), (1080, 8), (1100, 0)]:
        advance(c, 1000 if t == 1040 else t - 20, t)
        assert c.mask == expected
    assert h.state == "enabled"  # bench permission remains leased; navigation is never enabled


def test_different_patterns_run_concurrently_and_cancel_selectively(bench):
    c, h, send = bench
    send(Op.ENABLE)
    send(Op.PLAY_PATTERN, source_ms=1000, pattern=1, mask=1, duration_ms=150)
    send(Op.PLAY_PATTERN, source_ms=1000, pattern=5, mask=8, duration_ms=200)
    advance(c, 1000, 1040)
    assert c.mask == 1
    advance(c, 1040, 1080)
    assert c.mask == 9
    send(Op.CANCEL_PATTERN, now=1080, value=1)
    assert c.mask == 8
    send(Op.STOP_ALL, now=1080)
    assert c.mask == 0


@pytest.mark.parametrize("op", [Op.STOP_ALL, Op.DISABLE_OUTPUT])
def test_stop_disable_bypass_pending_and_authorization(bench, op):
    c, h, send = bench
    send(Op.ENABLE)
    send(Op.PLAY_PATTERN, source_ms=1000, pattern=1)
    h.command(Op.GET_STATUS, 1000)
    raw = h.command(op, 1000)
    response = Packet.unpack(c.exchange(raw, 1000, authorized=False))
    assert response.op == Op.ACK and c.mask == 0


@pytest.mark.parametrize(
    "change,reason",
    [
        ({"device": 444}, Result.SESSION),
        ({"boot": 2}, Result.SESSION),
        ({"session": 444}, Result.SESSION),
        ({"device_ms": 1000}, Result.STALE),
        ({"device_ms": 1251}, Result.STALE),
        ({"sequence": 0}, Result.SEQUENCE),
        ({"pattern": 8}, Result.INVALID),
        ({"duration_ms": 151}, Result.INVALID),
        ({"flags": 2}, Result.INVALID),
    ],
)
def test_raw_firmware_refusals(bench, change, reason):
    c, h, send = bench
    send(Op.ENABLE)
    p = Packet(
        Op.PLAY_PATTERN,
        device=h.device,
        boot=h.boot,
        session=h.session,
        sequence=2,
        device_ms=1250,
        duration_ms=150,
        pattern=1,
        mask=1,
        intensity=51,
    )
    r = Packet.unpack(c.exchange(replace(p, **change).pack(), 1000))
    assert r.op == Op.REJECT and r.value == reason and c.mask == 0


def test_crc_version_unknown_and_unauthorized_disable(bench):
    c, h, send = bench
    send(Op.ENABLE)
    p = Packet(
        Op.PLAY_PATTERN,
        device=h.device,
        boot=h.boot,
        session=h.session,
        sequence=2,
        device_ms=1250,
        duration_ms=150,
        pattern=1,
        mask=1,
        intensity=51,
    )
    raw = p.pack()
    for index in range(40):
        bad = bytearray(raw)
        bad[index] ^= 1
        assert Packet.unpack(c.exchange(bytes(bad), 1000)).op == Op.REJECT
        assert c.mask == 0
    assert Packet.unpack(c.exchange(raw, 1000, authorized=False)).value == Result.LOCKED


def test_duplicate_does_not_restart_pattern_and_changed_duplicate_stops(bench):
    c, h, send = bench
    send(Op.ENABLE)
    raw = h.command(Op.PLAY_PATTERN, 1000, source_ms=1000, pattern=1, duration_ms=100)
    h.receive(c.exchange(raw, 1000), 1000)
    advance(c, 1000, 1050)
    assert Packet.unpack(c.exchange(raw, 1050)).value == Result.DUPLICATE
    advance(c, 1050, 1100)
    assert c.mask == 0
    changed = replace(Packet.unpack(raw), duration_ms=99).pack()
    assert Packet.unpack(c.exchange(changed, 1100)).value == Result.SEQUENCE


def test_watchdog_gap_and_expiry_are_reported(bench):
    c, h, send = bench
    send(Op.ENABLE)
    send(Op.PLAY_PATTERN, source_ms=1000, pattern=4)
    c.tick(1021)
    assert c.mask == 0 and Packet.unpack(c.fault_event(1021)).op == Op.WATCHDOG_EXPIRED
    with pytest.raises(ConnectionError):
        h.receive(Packet(Op.WATCHDOG_EXPIRED).pack(), 1021)


def test_status_does_not_extend_source_permission(bench):
    c, h, send = bench
    send(Op.ENABLE)
    for t in (1100, 1200):
        advance(c, t - 100, t)
        send(Op.GET_STATUS, now=t)
    advance(c, 1200, 1250)
    assert c.lib.wristband_state(c.ptr) == 5 and c.mask == 0


def test_duty_cooldown_and_priority_are_mcu_owned(bench):
    c, h, send = bench
    send(Op.ENABLE)
    send(Op.PLAY_PATTERN, source_ms=1000, pattern=1, mask=1, priority=1)
    assert (
        send(Op.PLAY_PATTERN, source_ms=1000, pattern=1, mask=1, priority=1).value
        == Result.PRIORITY
    )
    advance(c, 1000, 1150)
    assert send(Op.PLAY_PATTERN, now=1150, source_ms=1150, pattern=1, mask=1).value == Result.BUSY
    advance(c, 1150, 1200)
    send(Op.HEARTBEAT, now=1200, source_ms=1200)
    send(Op.PLAY_PATTERN, now=1200, source_ms=1200, pattern=1, mask=1)
    advance(c, 1200, 1350)
    advance(c, 1350, 1400)
    send(Op.HEARTBEAT, now=1400, source_ms=1400)
    assert send(Op.PLAY_PATTERN, now=1400, source_ms=1400, pattern=1, mask=1).value == Result.DUTY
    assert c.mask == 0


def test_buttons_emergency_cannot_be_cleared_by_hello_or_reconnect(bench, library):
    c, h, send = bench
    send(Op.ENABLE)
    c.controls(True, True, 1000)
    c.controls(True, True, 1030)
    assert c.persisted and c.mask == 0
    event = Packet.unpack(c.button(1030))
    assert event.pattern == 2  # cancel press is reported before the both-button latch
    ack = Packet(
        Op.EVENT_ACK,
        device=h.device,
        boot=h.boot,
        session=h.session,
        sequence=h.sequence + 1,
        device_ms=1280,
        value=event.value,
    )
    c.exchange(ack.pack(), 1030)
    assert Packet.unpack(c.button(1030)).pattern == 4
    c.controls(False, False, 1031)
    c.controls(False, False, 1061)
    h.receive(c.exchange(h.hello(1061), 1061), 1061)
    assert send(Op.ENABLE, now=1061).value == Result.LOCKED
    c.disconnect()
    h.receive(c.exchange(h.hello(1062), 1062), 1062)
    assert send(Op.ENABLE, now=1062).value == Result.LOCKED
    reboot = NativeController(library, boot=2, latched=c.persisted)
    host = Host()
    host.receive(reboot.exchange(host.hello(1000), 1000), 1000)
    r = Packet.unpack(reboot.exchange(host.command(Op.ENABLE, 1000), 1000))
    assert r.value == Result.LOCKED and reboot.mask == 0
    reboot.close()


@pytest.mark.parametrize("button,kind", [(0, 1), (1, 2), (0, 3), (1, 5)])
def test_button_short_long_stuck_events(bench, button, kind):
    c, h, send = bench
    values = [False, False]
    values[button] = True
    c.controls(*values, 1000)
    c.controls(*values, 1030)
    if kind == 1:
        c.controls(False, False, 1100)
        c.controls(False, False, 1130)
    elif kind == 3:
        c.controls(*values, 1830)
    elif kind == 5:
        c.controls(*values, 6030)
    packets = []
    for _ in range(4):
        raw = c.button(6100)
        if raw:
            p = Packet.unpack(raw)
            packets.append(p)
            seq = h.sequence + 1
            c.exchange(
                Packet(
                    Op.EVENT_ACK,
                    device=h.device,
                    boot=h.boot,
                    session=h.session,
                    sequence=seq,
                    device_ms=6350,
                    value=p.value,
                ).pack(),
                6100,
            )
            h.sequence = seq
    assert any(p.pattern == kind for p in packets)
    assert c.mask == 0


def test_persistence_failure_and_shutdown(library):
    c = NativeController(library, persist=lambda: 0)
    h = Host()
    h.receive(c.exchange(h.hello(1000), 1000), 1000)
    c.controls(True, True, 1000)
    c.controls(True, True, 1030)
    assert c.lib.wristband_state(c.ptr) == 5
    c.close()
    c = NativeController(library)
    h = Host()
    h.receive(c.exchange(h.hello(1000), 1000), 1000)
    h.receive(c.exchange(h.command(Op.SHUTDOWN, 1000), 1000), 1000)
    assert c.lib.wristband_state(c.ptr) == 6 and c.mask == 0
    c.exchange(b"bad", 1000)  # protocol error must not unlock a shutdown

    assert Packet.unpack(c.exchange(h.hello(1000), 1000)).op == Op.REJECT
    c.close()


def test_shared_client_lost_ack_and_explicit_reconnect(library):
    async def scenario():
        c = NativeController(library)
        link = NativeLink(c)
        client = Client(link, Host())
        await client.open()
        await client.command(Op.GET_STATUS)
        link.drop_ack = True
        with pytest.raises(TimeoutError):
            await client.command(Op.GET_STATUS)
        assert not link.connected and c.mask == 0
        c.close()

    asyncio.run(scenario())


def test_v4_fragments_never_accept_v3_and_reordering():
    from echotouch.wearable.protocol import Op as OldOp
    from echotouch.wearable.protocol import Packet as OldPacket

    p = Packet(Op.GET_STATUS).pack()
    assembler = BleFragments()
    assert [assembler.feed(x, 0) for x in fragments(p)][-1] == p
    with pytest.raises(ValueError):
        Framer().feed(OldPacket(OldOp.DEVICE_STATUS).pack(), 0)
    with pytest.raises(ValueError):
        BleFragments().feed(fragments(p)[1], 0)
    a = BleFragments()
    a.feed(fragments(p)[0], 0)
    with pytest.raises(TimeoutError):
        a.feed(fragments(p)[1], 50)


def test_ble_requires_security_before_notifications():
    class Fake:
        is_connected = True

        def __init__(self, *a, **kw):
            self.notified = False

        async def connect(self):
            pass

        async def disconnect(self):
            self.is_connected = False

        async def start_notify(self, *a):
            self.notified = True

    async def no_security(client):
        return False

    async def scenario():
        link = BleLink("fixture", client_factory=Fake, security_check=no_security)
        with pytest.raises(PermissionError):
            await link.open()
        assert link.client is None

    asyncio.run(scenario())


@pytest.mark.parametrize("offset,value", [(3, 99), (29, 16), (30, 103), (30, 0), (31, 3), (34, 1)])
def test_malformed_crc_valid_packets_cannot_bypass_bounds(bench, offset, value):
    import binascii

    c, h, send = bench
    send(Op.ENABLE)
    p = Packet(
        Op.PLAY_PATTERN,
        device=h.device,
        boot=h.boot,
        session=h.session,
        sequence=2,
        device_ms=1250,
        duration_ms=100,
        pattern=1,
        mask=1,
        intensity=51,
    )
    raw = bytearray(p.pack())
    raw[offset] = value
    raw[-2:] = binascii.crc_hqx(raw[:-2], 0xFFFF).to_bytes(2, "little")
    assert Packet.unpack(c.exchange(bytes(raw), 1000)).op == Op.REJECT and c.mask == 0


def test_ble_queue_is_bounded_and_v4_uuids_are_separate():
    link = BleLink("fixture")
    from echotouch.wearable.protocol import SERVICE as old_service

    assert link.service_uuid != old_service
    for _ in range(5):
        for part in fragments(Packet(Op.GET_STATUS).pack()):
            link.notification(None, part)
    assert link.queue.qsize() == 4 and link.fault == "QueueFull"


def test_driver_fault_and_button_bounce_are_fail_safe(bench):
    c, h, send = bench
    send(Op.ENABLE)
    send(Op.PLAY_PATTERN, source_ms=1000, pattern=1)
    c.controls(True, False, 1001)
    c.controls(False, False, 1005)
    assert c.button(1005) is None
    c.fault()
    assert c.mask == 0
    assert Packet.unpack(c.exchange(h.hello(1005), 1005)).op == Op.REJECT


def test_millis_wrap_does_not_erase_duty(library):
    c = NativeController(library)
    now = 0xFFFFFFFF - 75
    c.tick(now)  # initial counter placement is disarmed; new handshake reviews soft clock fault
    caps = Packet.unpack(c.exchange(Packet(Op.HELLO, value=7).pack(), now))

    def cmd(op, seq, at, **kwargs):
        p = Packet(
            op,
            device=123,
            boot=1,
            session=caps.session,
            sequence=seq,
            device_ms=(at + 250) & 0xFFFFFFFF,
            **kwargs,
        )
        return Packet.unpack(c.exchange(p.pack(), at & 0xFFFFFFFF))

    assert cmd(Op.ENABLE, 1, now).value == Result.OK
    assert (
        cmd(Op.PLAY_PATTERN, 2, now, pattern=1, mask=1, intensity=30, duration_ms=150).value
        == Result.OK
    )
    for n in range(1, 151):
        c.tick((now + n) & 0xFFFFFFFF)
    assert c.mask == 0
    assert (
        cmd(Op.PLAY_PATTERN, 3, now + 150, pattern=1, mask=2, intensity=30, duration_ms=150).value
        == Result.OK
    )
    for n in range(151, 301):
        c.tick((now + n) & 0xFFFFFFFF)
    assert (
        cmd(Op.PLAY_PATTERN, 4, now + 300, pattern=1, mask=4, intensity=30, duration_ms=150).value
        == Result.DUTY
    )
    c.close()


def test_hal_failure_rejects_play_and_keeps_status_available(library):
    c = NativeController(library, drive=lambda amps: int(not any(amps[i] for i in range(4))))
    h = Host()
    h.receive(c.exchange(h.hello(1000), 1000), 1000)
    h.receive(c.exchange(h.command(Op.ENABLE, 1000), 1000), 1000)
    result = h.receive(
        c.exchange(h.command(Op.PLAY_PATTERN, 1000, source_ms=1000, pattern=1), 1000), 1000
    )
    assert result.op == Op.REJECT and result.value == Result.DRIVER and c.mask == 0
    status = h.receive(c.exchange(h.command(Op.GET_STATUS, 1000), 1000), 1000)
    assert status.duration_ms == 5 and status.flags & 8 and status.value != 0
    c.close()


def test_fresh_channel_cannot_renew_another_channels_expired_source(bench):
    c, h, send = bench
    send(Op.ENABLE)
    send(Op.PLAY_PATTERN, source_ms=800, pattern=1, mask=1, duration_ms=150)
    advance(c, 1000, 1020)
    send(Op.PLAY_PATTERN, now=1020, source_ms=1020, pattern=1, mask=2, duration_ms=150)
    assert c.mask == 3
    advance(c, 1020, 1050)
    assert c.mask == 2  # channel0's own source deadline was1050, despite fresh channel1
    advance(c, 1050, 1170)
    assert c.mask == 0
