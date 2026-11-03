"""One-in-flight v2 transport. Security evidence comes from the platform, never is_connected."""

from dataclasses import dataclass

from echotouch.edge.wire import ACK, PATTERN_IDS, Op, PatternCommand, future_ms

BASE = "b594{}-8f28-4ca4-a87b-e1f465bc2d10"
SERVICE, COMMAND_UUID, ACK_UUID, STATUS_UUID, SESSION_UUID = [
    BASE.format(f"{i:04x}") for i in range(1, 6)
]


@dataclass(frozen=True)
class Ack:
    result: int
    session: int
    sequence: int
    device_ms: int
    state: int
    battery_percent: int = 100
    battery_mv: int = 4000
    faults: int = 0

    def pack(self):
        return ACK.pack(
            2,
            self.result,
            self.session,
            self.sequence,
            self.device_ms,
            self.state,
            self.battery_percent,
            self.battery_mv,
            self.faults,
            0,
        )

    @classmethod
    def unpack(cls, value):
        if len(value) != 20:
            raise ValueError("ACK length")
        version, result, session, seq, now, state, percent, mv, faults, reserved = ACK.unpack(value)
        if (
            version != 2
            or result not in range(11)
            or state not in range(5)
            or percent > 100
            or reserved
        ):
            raise ValueError("incompatible ACK")
        return cls(result, session, seq, now, state, percent, mv, faults)


class PatternHost:
    def __init__(self, send, disconnect, session, *, clock_lower_ms=0, clock_upper_ms=0):
        if not session or not 0 <= clock_upper_ms - clock_lower_ms <= 50:
            raise ValueError("invalid negotiated session/clock interval")
        self.send, self.disconnect = send, disconnect
        self.session, self.sequence = session, 0
        self.lower, self.upper = clock_lower_ms, clock_upper_ms
        self.pending = None
        self.state = "disarmed"
        self.source_ms = None
        self.reason = None
        self.last_result = None

    def issue(self, op, now, source_ms, pattern=None, amplitude=76):
        if self.state == "disconnected" or self.pending is not None:
            return False
        if not 0 <= now - source_ms <= 250 or self.sequence >= 65534:
            self.fail(now, "stale_source_or_session_exhausted")
            return False
        if op == Op.ALERT and self.state != "armed":
            return False
        self.sequence += 1
        # Deadline never exceeds source validity, even if host dispatch is delayed.
        expiry = (min(now + 250, source_ms + 250) + self.lower) & 0xFFFFFFFF
        command = PatternCommand(
            op,
            self.session,
            self.sequence,
            expiry,
            PATTERN_IDS[pattern] if pattern else 0,
            amplitude if pattern else 0,
        )
        payload = command.pack()
        self.source_ms = source_ms
        self.pending = (command, now + 100)
        try:
            self.send(payload, now)
        except Exception:
            self.fail(now, "transport_write_failure")
            return False
        return True

    def acknowledge(self, value, now):
        if self.pending is None or self.state == "disconnected":
            return False
        command, deadline = self.pending
        try:
            ack = Ack.unpack(value)
        except ValueError:
            self.fail(now, "invalid_ack")
            return False
        if ack.session != self.session or ack.sequence != command.sequence:
            return False  # stale/unrelated notification cannot refresh lease
        if (
            now >= deadline
            or now - self.source_ms >= 250
            or future_ms(command.expires_ms, now + self.upper) <= 0
        ):
            self.fail(now, "late_ack_or_stale_source")
            return False
        self.pending = None
        self.last_result = ack.result
        if ack.result == 9 and ack.state == 2 and not ack.faults:
            # Delivered command, explicitly refused actuation by the wrist's safety
            # limiter. Keep fresh-source heartbeats; never count this as an alert.
            self.state = "armed"
            return False
        if ack.result not in (0, 1) or ack.faults or ack.state != 2:
            self.fail(now, "wrist_rejected_or_fault")
            return False
        self.state = "armed"
        return True

    def tick(self, now):
        if self.state == "disconnected":
            return
        if self.pending is not None and now >= self.pending[1]:
            self.fail(now, "ack_timeout")
        elif self.source_ms is not None and now - self.source_ms >= 250:
            self.fail(now, "source_watchdog")

    def fail(self, now, reason):
        if self.state == "disconnected":
            return
        self.state, self.reason, self.pending = "disconnected", reason, None
        try:
            self.send(
                PatternCommand(
                    Op.STOP,
                    self.session,
                    min(self.sequence + 1, 65535),
                    (now + self.lower) & 0xFFFFFFFF,
                ).pack(),
                now,
            )
        except Exception:
            pass
        finally:
            self.disconnect()  # device lease independently required if STOP is lost


class MockLink:
    def __init__(self, wrist):
        self.wrist = wrist
        self.connected = True
        self.acks = []  # bounded to one pending ACK; error on overwrite
        self.drop_ack = False

    def send(self, payload, now):
        if not self.connected:
            raise ConnectionError("mock BLE disconnected")
        command = PatternCommand.unpack(payload)
        result = self.wrist.command(payload, now)
        if not self.drop_ack and command.op != Op.STOP:
            if self.acks:
                raise RuntimeError("ACK queue full")
            self.acks.append(
                Ack(result, command.session, command.sequence, now, self.wrist.state).pack()
            )

    def disconnect(self):
        self.connected = False
        self.acks.clear()
        self.wrist.disconnect()

    def deliver(self, host, now):
        if self.acks:
            return host.acknowledge(self.acks.pop(0), now)
        return False


class BleakGatt:
    """Async GATT I/O boundary; platform must verify encrypted bonding + device identity.

    Not a drop-in synchronous PatternHost callback: a dedicated async worker must await
    writes and route ACKs; this intentionally does not hide a queue of delayed commands.
    """

    def __init__(self, client, security_check):
        self.client, self.security_check = client, security_check
        self.ready = False

    async def open(self, ack_handler):
        await self.client.connect()
        try:
            if not await self.security_check(self.client):
                raise PermissionError("OS verified encrypted bonding/device identity required")
            service = self.client.services.get_service(SERVICE)
            if service is None or any(
                service.get_characteristic(u) is None
                for u in (COMMAND_UUID, ACK_UUID, STATUS_UUID, SESSION_UUID)
            ):
                raise ValueError("GATT service mismatch")
            await self.client.start_notify(ACK_UUID, ack_handler)
            self.ready = True
        except Exception:
            await self.client.disconnect()
            raise

    async def exchange_session(self, request):
        if not self.ready or len(request) != 20:
            raise RuntimeError("GATT not ready/invalid session request")
        await self.client.write_gatt_char(SESSION_UUID, request, response=True)
        return bytes(await self.client.read_gatt_char(SESSION_UUID))

    async def write(self, payload):
        if not self.ready:
            raise ConnectionError("GATT not ready")
        PatternCommand.unpack(payload)
        await self.client.write_gatt_char(COMMAND_UUID, payload, response=True)

    async def close(self):
        self.ready = False
        await self.client.disconnect()
