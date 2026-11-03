import pytest

from deployment.protocol import Command
from deployment.protocol import Op as V1Op
from echotouch.edge.wire import SESSION, NativeWrist, Op, PatternCommand, negotiate


@pytest.fixture
def wrist(native_library):
    changes = []
    core = NativeWrist(native_library, lambda m, a: changes.append((m, a)) or 1)
    assert core.connect(7, authenticated=True)
    assert core.command(PatternCommand(Op.ARM, 7, 1, 250).pack(), 0) == 0
    yield core, changes
    core.close()


@pytest.mark.parametrize("pattern,mask", [(1, 1), (2, 8), (3, 6), (4, 9), (5, 15)])
def test_five_native_patterns(wrist, pattern, mask):
    core, _ = wrist
    packet = PatternCommand(Op.ALERT, 7, 2, 250, pattern, 76).pack()
    assert PatternCommand.unpack(packet).pattern == pattern
    assert core.command(packet, 0) == 0
    assert core.mask == mask
    core.tick(80)
    assert core.mask == (mask if pattern < 4 else 0)
    core.tick(150)
    assert core.mask == 0
    core.tick(160)
    assert core.mask == (mask if pattern >= 4 else 0)
    core.tick(240)
    assert core.mask == 0


def test_watchdog_disconnect_controls_and_replay(wrist):
    core, _ = wrist
    packet = PatternCommand(Op.ALERT, 7, 2, 250, 1, 76).pack()
    assert core.command(packet, 0) == 0
    assert core.command(packet, 1) == 1
    assert core.command(PatternCommand(Op.ALERT, 7, 2, 250, 2, 76).pack(), 2) == 7
    core.controls(paused=True)
    assert core.mask == 0
    assert core.command(PatternCommand(Op.ARM, 7, 3, 200).pack(), 10) == 5
    core.controls(battery_ok=False)
    assert core.command(PatternCommand(Op.ARM, 7, 3, 200).pack(), 20) == 6
    core.disconnect()
    assert core.command(packet, 21) == 3
    assert not core.connect(7, 22, True)
    assert core.connect(8, 22, True)
    assert core.command(packet, 23) == 3


def test_expiry_protocol_and_driver_fault(wrist, native_library):
    core, _ = wrist
    assert core.command(Command(V1Op.ARM, 7, 2, 250).pack(), 0) == 2
    assert core.command(PatternCommand(Op.ALERT, 7, 2, 40, 4, 76).pack(), 0) == 0
    core.tick(40)
    assert core.mask == 0 and core.state == 1
    broken = NativeWrist(native_library, lambda m, a: int(m == 0))
    assert broken.connect(1, authenticated=True)
    broken.command(PatternCommand(Op.ARM, 1, 1, 250).pack(), 0)
    assert broken.command(PatternCommand(Op.ALERT, 1, 2, 250, 5, 76).pack(), 0) == 10
    assert broken.mask == 0 and broken.state == 4
    broken.close()


def test_negotiation_and_compatibility():
    response = SESSION.pack(2, 2, 3, 42, 9, 100)
    assert negotiate(response, 42, 90, 110, identity_verified=True, bonded=True) == (9, -10, 10)
    with pytest.raises(PermissionError):
        negotiate(response, 42, 90, 110, identity_verified=True, bonded=False)
    with pytest.raises(ValueError):
        negotiate(response, 41, 90, 110, identity_verified=True, bonded=True)


def test_priority_fault_latch_and_session_history(wrist, native_library):
    core, _ = wrist
    assert core.command(PatternCommand(Op.ALERT, 7, 2, 250, 1, 76).pack(), 0) == 0
    assert core.command(PatternCommand(Op.ALERT, 7, 3, 250, 2, 76).pack(), 1) == 9
    assert core.command(PatternCommand(Op.ALERT, 7, 4, 250, 5, 76).pack(), 2) == 0
    assert core.mask == 15
    core.disconnect()
    assert core.connect(8, 3, True)
    core.disconnect()
    assert not core.connect(7, 4, True)
    broken = NativeWrist(native_library, lambda m, a: int(m == 0))
    assert broken.connect(1, authenticated=True)
    broken.command(PatternCommand(Op.ARM, 1, 1, 250).pack(), 0)
    broken.command(PatternCommand(Op.ALERT, 1, 2, 250, 1, 76).pack(), 0)
    broken.disconnect()
    assert broken.state == 4 and not broken.connect(2, 10, True)
    broken.close()


def test_completed_short_pattern_accepts_equal_priority(wrist):
    core, _ = wrist
    assert core.command(PatternCommand(Op.ALERT, 7, 2, 250, 3, 76).pack(), 0) == 0
    core.tick(200)
    assert core.command(PatternCommand(Op.ALERT, 7, 3, 450, 3, 76).pack(), 200) == 0


def test_battery_status_validity_and_version():
    from dataclasses import replace

    from echotouch.edge.wire import DeviceStatus

    status = DeviceStatus(2, 7, 10, 3700, 50, 0, 3, 5, 20, 0)
    assert DeviceStatus.unpack(status.pack()) == status
    assert status.battery_valid
    assert not replace(status, battery_age_ms=1001).battery_valid
    assert not replace(status, flags=1).battery_valid
    with pytest.raises(ValueError):
        DeviceStatus.unpack(b"\x01" + status.pack()[1:])
    with pytest.raises(ValueError):
        replace(status, active_mask=16).pack()


def test_duty_cap_counts_complete_elapsed_intervals(wrist):
    core, _ = wrist
    sequence = 2
    elapsed_on = 0
    for now in range(1000):
        if now > 0:
            elapsed_on += bool(core.mask)
            core.tick(now)
        if now % 100 == 0:
            sequence += 1
            core.command(PatternCommand(Op.HEARTBEAT, 7, sequence, now + 250).pack(), now)
        if now % 200 == 0:
            sequence += 1
            core.command(PatternCommand(Op.ALERT, 7, sequence, now + 250, 1, 76).pack(), now)
    elapsed_on += bool(core.mask)
    core.tick(1000)
    assert elapsed_on <= 400
