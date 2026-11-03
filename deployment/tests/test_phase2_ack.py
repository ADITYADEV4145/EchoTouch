"""No timer callback is assumed to run before an incoming ACK."""

import pytest

from deployment.mock import Host, Wrist
from deployment.protocol import Command, Op


def pair():
    host, wrist = Host(7), Wrist()
    wrist.connect(7, 0, authorized=True)
    host.observe(0)
    arm = host.prepare(Op.ARM, 0)
    assert host.acknowledge(wrist.receive(arm, 0).pack(), 0)
    return host, wrist


@pytest.mark.parametrize("delay", [100, 101, 250, 260])
def test_delayed_ack_closes_without_timer_and_stop_is_deliverable(delay):
    host, wrist = pair()
    payload = host.prepare(Op.ALERT, 0, duration_ms=300, mask=1, amplitude=80)
    ack = wrist.receive(payload, 0).pack()
    assert not host.acknowledge(ack, delay)
    assert not host.armed and host.closed and host.pending is None
    stop = host.tick(delay)
    assert Command.unpack(stop).op == Op.STOP
    wrist.receive(stop, delay)
    assert not wrist.bus.enabled
    assert host.tick(delay) is None
    assert not host.acknowledge(ack, delay)


def test_source_expiry_rejects_ack_even_with_recent_pending_command():
    host, wrist = pair()
    payload = host.prepare(Op.HEARTBEAT, 200)
    ack = wrist.receive(payload, 200).pack()
    assert not host.acknowledge(ack, 250)
    assert host.closed and not host.armed


def test_source_refresh_after_deadline_cannot_hide_missing_watchdog():
    host, wrist = pair()
    payload = host.prepare(Op.HEARTBEAT, 200)
    ack = wrist.receive(payload, 200).pack()
    host.observe(250)
    assert not host.acknowledge(ack, 250)
    assert host.closed


def test_ack_before_deadline_is_accepted():
    host, wrist = pair()
    payload = host.prepare(Op.HEARTBEAT, 0)
    assert host.acknowledge(wrist.receive(payload, 0).pack(), 99)
    assert host.armed and not host.closed
