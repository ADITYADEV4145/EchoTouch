"""One-in-flight host state machine shared by USB, BLE and native simulation."""

import secrets
from collections import deque

from echotouch.edge.wire import future_ms
from echotouch.wearable.protocol import PATTERNS, Op, Packet, Result


class Host:
    packet_type = Packet
    patterns = PATTERNS
    firmware_id = 900
    status_state_limit = 0
    stop_ops = (Op.STOP_ALL,)

    def __init__(self, *, expected_device=None, physical_authorized=False):
        self.expected_device = expected_device
        self.physical_authorized = physical_authorized
        self.state = "disconnected"
        self.device = self.boot = self.session = self.sequence = 0
        self.lower = self.upper = 0
        self.pending = None
        self.events = deque(maxlen=128)
        self.seen_buttons = deque(maxlen=64)
        self.capabilities = None
        self.last_source = None
        self.last_now = None
        self.logs = deque(maxlen=512)
        self.reason = None

    def _time(self, now):
        if type(now) is not int or now < 0 or (self.last_now is not None and now < self.last_now):
            self.fail("host_time_disorder")
            raise ValueError("host monotonic milliseconds required")
        self.last_now = now

    def hello(self, now):
        self._time(now)
        if self.pending:
            raise RuntimeError("one outstanding command")
        self.state = "handshaking"
        self.last_source = None
        self.seen_buttons.clear()
        self.capabilities = None
        self.challenge = secrets.randbits(32)
        p = self.packet_type(Op.HELLO, sequence=1, value=self.challenge)
        self.pending = (p, now, now + 100)
        return p.pack()

    def command(
        self,
        op,
        now,
        *,
        source_ms=None,
        pattern=0,
        mask=None,
        intensity=51,
        duration_ms=None,
        priority=0,
        bench=False,
        value=0,
    ):
        self._time(now)
        if op in self.stop_ops:
            self.pending = None  # emergency stop bypasses one-in-flight wait
            self.state = "disarmed"
        elif self.pending or self.state not in ("disarmed", "enabled"):
            raise RuntimeError("not connected/command in flight")
        if self.sequence >= 65534:
            self.fail("sequence_exhausted")
            raise RuntimeError("new handshake required")
        if op == Op.ENABLE and (
            self.capabilities is None
            or not (self.capabilities.flags & 1 or self.physical_authorized)
        ):
            raise PermissionError("explicit physical bench authorization required")
        if op == Op.START_PATTERN:
            if self.state != "enabled":
                raise RuntimeError("explicit enable required")
            if source_ms is None or not 0 <= now - source_ms <= 200:
                self.fail("stale_source")
                raise ValueError("fresh source required")
            self.last_source = source_ms
        elif op == Op.HEARTBEAT:
            if source_ms is None or not 0 <= now - source_ms <= 200:
                self.fail("stale_source")
                raise ValueError("fresh source required")
            self.last_source = source_ms
        self.sequence += 1
        deadline = min(now + 250, (source_ms + 250) if source_ms is not None else now + 250)
        if op == Op.START_PATTERN:
            default_mask, maximum = self.patterns[pattern]
            p = self.packet_type(
                op,
                self.device,
                self.boot,
                self.session,
                self.sequence,
                (deadline + self.lower) & 0xFFFFFFFF,
                duration_ms if duration_ms is not None else maximum,
                pattern,
                mask if mask is not None else default_mask,
                intensity,
                priority,
                int(bench),
                value,
            )
        else:
            p = self.packet_type(
                op,
                self.device,
                self.boot,
                self.session,
                self.sequence,
                (deadline + self.lower) & 0xFFFFFFFF,
                value=value,
            )
        p.validate_command()
        self.pending = (p, now, now + 100)
        self.logs.append({"event": "send", "op": op.name, "sequence": p.sequence, "host_ms": now})
        return p.pack()

    def receive(self, data, now):
        self._time(now)
        try:
            p = self.packet_type.unpack(data)
        except ValueError:
            self.fail("invalid_response")
            raise
        if self.state == "handshaking":
            command, sent, deadline = self.pending
            if (
                p.op != Op.CAPABILITIES
                or p.value != self.challenge
                or p.sequence != command.sequence
                or not p.device
                or not p.boot
                or not p.session
                or p.duration_ms != self.firmware_id
                or now >= deadline
                or now - sent > 50
                or (self.expected_device is not None and p.device != self.expected_device)
            ):
                self.fail("handshake_mismatch_or_timeout")
                raise ValueError("handshake rejected")
            self.device, self.boot, self.session = p.device, p.boot, p.session
            self.lower, self.upper = p.device_ms - now, p.device_ms - sent
            self.sequence = 0
            self.pending = None
            self.capabilities = p
            self.state = "disarmed"
            return p
        if (p.device, p.boot, p.session) != (self.device, self.boot, self.session):
            self.fail("reset_or_identity_change")
            raise ConnectionError("device reset/session mismatch")
        if p.op == Op.FAULT:
            self.fail(f"device_fault_{p.value}")
            raise ConnectionError(f"controller fault {p.value}")
        if p.op == Op.BUTTON_EVENT:
            if p.value not in self.seen_buttons:
                self.seen_buttons.append(p.value)
                self.events.append(p)
            if p.pattern in (2, 3, 4, 5):
                self.state = "disarmed"
            return p
        if self.pending is None or p.sequence != self.pending[0].sequence:
            self.fail("unexpected_ack")
            raise ValueError("unmatched response")
        command, sent, deadline = self.pending
        if now >= deadline or (
            command.op != Op.STOP_ALL and future_ms(command.device_ms, now + self.upper) <= 0
        ):
            self.fail("late_ack")
            raise TimeoutError("ACK expired")
        self.pending = None
        expected = Op.DEVICE_STATUS if command.op == Op.DEVICE_STATUS else Op.COMMAND_ACK
        if (
            p.op not in (expected, Op.COMMAND_REJECT)
            or p.flags & ~63
            or (
                p.duration_ms
                and not (
                    command.op == Op.DEVICE_STATUS and 0 < p.duration_ms <= self.status_state_limit
                )
            )
            or p.pattern
            or p.intensity
            or (p.op == Op.COMMAND_ACK and p.value not in (Result.OK, Result.DUPLICATE))
            or (p.op == Op.COMMAND_REJECT and p.value not in range(2, 11))
        ):
            self.fail("invalid_response_type_or_fields")
            raise ValueError("response type/fields")
        if p.op == Op.COMMAND_REJECT:
            self.state = "enabled" if p.flags & 4 else "disarmed"
        elif command.op == Op.ENABLE:
            if not p.flags & 4:
                self.fail("enable_not_confirmed")
                raise ValueError("enable unconfirmed")
            self.state = "enabled"
        else:
            self.state = "enabled" if p.flags & 4 else "disarmed"
        self.logs.append(
            {
                "event": "response",
                "op": p.op.name,
                "result": p.value,
                "sequence": p.sequence,
                "rtt_ms": now - sent,
                "host_ms": now,
            }
        )
        return p

    def tick(self, now):
        self._time(now)
        if self.pending and now >= self.pending[2]:
            self.fail("ack_timeout")
        if (
            self.state == "enabled"
            and self.last_source is not None
            and now - self.last_source >= 250
        ):
            self.fail("source_watchdog")

    def fail(self, reason):
        self.reason = reason
        self.state = "disconnected"
        self.pending = None
        self.logs.append({"event": "failure", "reason": reason})

    def retry(self, now):
        self._time(now)
        if not self.pending:
            raise RuntimeError("nothing pending")
        command, sent, deadline = self.pending
        # No START/ENABLE replay. Only idempotent control/status can retry once,
        # with identical bytes and the original deadline; never renew freshness.
        if (
            command.op not in (Op.DEVICE_STATUS, Op.HEARTBEAT, Op.EVENT_ACK, Op.STOP_ALL)
            or now >= deadline
        ):
            self.fail("unsafe_or_expired_retry")
            raise RuntimeError("retry prohibited")
        if self.logs and self.logs[-1].get("event") == "retry":
            self.fail("retry_exhausted")
            raise RuntimeError("one retry only")
        self.logs.append({"event": "retry", "sequence": command.sequence})
        return command.pack()
