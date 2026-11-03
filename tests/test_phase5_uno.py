import copy

import pytest

from deployment.phase5.uno_service import PATTERNS, PROTOCOL, Node
from echotouch.tactile import PATTERNS as ORIGINAL_PATTERNS
from echotouch.uno import UnoClient


def fixture():
    clock = [0]
    node = Node(lambda: clock[0], board_identity="Arduino UnoQ")

    class Link:
        closed = False
        delay = 0

        def exchange(self, message, timeout_s=0.1):
            response = node.handle(copy.deepcopy(message))
            clock[0] += self.delay
            return response

        def close(self):
            self.closed = True
            node.stop()

    link = Link()
    client = UnoClient(link, clock_ms=lambda: clock[0])
    client.connect()
    return client, node, link, clock


@pytest.mark.parametrize("name", list(PATTERNS))
def test_exact_pattern_vocabulary_and_virtual_command(name):
    client, node, link, clock = fixture()
    assert PATTERNS[name][0] == ORIGINAL_PATTERNS[name][0]
    assert PATTERNS[name][1] == tuple(
        (int(o * 1000), int(d * 1000), sum(1 << m for m in motors))
        for o, d, motors in ORIGINAL_PATTERNS[name][1]
    )
    client.command("arm", 0)
    ack = client.command("pattern", 0, name)
    assert ack["physical_output"] is False and ack["virtual_motor_mask"] != 0
    clock[0] = 250
    assert node.state()["virtual_motor_mask"] == 0
    with pytest.raises(TimeoutError):
        client.tick()
    assert link.closed


def test_late_ack_and_stale_source_disconnect():
    client, node, link, clock = fixture()
    link.delay = 101
    with pytest.raises(ConnectionError):
        client.command("arm", 0)
    assert link.closed and not node.state()["armed"]
    client, node, link, clock = fixture()
    clock[0] = 251
    with pytest.raises(TimeoutError):
        client.command("arm", 0)
    assert link.closed


def test_session_duplicate_reordering_and_physical_rejection():
    _, node, _, clock = fixture()
    session = node.session
    arm = {
        "protocol": PROTOCOL,
        "version": 1,
        "session": session,
        "seq": 1,
        "op": "arm",
        "mode": "virtual",
        "expires_ms": 200,
    }
    assert node.handle(arm)["result"] == "accepted"
    clock[0] = 10
    assert node.handle(arm)["result"] == "duplicate"
    assert node.handle({**arm, "expires_ms": 210})["result"] == "sequence_conflict"
    assert node.handle({**arm, "seq": 2, "mode": "physical"})["result"] == "physical_disabled"
    assert node.state()["virtual_motor_mask"] == 0
    node.handle({"protocol": PROTOCOL, "version": 1, "op": "hello", "nonce": "a" * 32})
    assert node.session != session and node.handle(arm)["result"] == "wrong_session"


def test_invalid_messages_and_no_GPIO_capability():
    _, node, _, _ = fixture()
    assert node.handle({"protocol": "wrong"})["result"] == "incompatible"
    assert (
        node.handle({"protocol": PROTOCOL, "version": 1, "op": "hello", "nonce": "short"})["result"]
        == "invalid_nonce"
    )
