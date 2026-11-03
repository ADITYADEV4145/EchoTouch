"""Virtual-clock firmware/host model, not BLE, electrical or real-time validation."""

from collections import OrderedDict
from dataclasses import dataclass

from deployment.protocol import (
    MAX_TTL_MS,
    Acknowledgment,
    Command,
    Op,
    Result,
    State,
    future_ms,
    uint,
)


class MockBus:
    """One-hot I2C transaction log; driver-disable does not depend on the bus."""

    def __init__(self) -> None:
        self.levels = [0] * 4
        self.enabled = False
        self.fail_channel: int | None = None
        self.log: list[dict] = []

    def disable(self) -> None:
        self.enabled = False
        self.levels = [0] * 4

    def apply(self, mask: int, amplitude: int) -> None:
        self.disable()
        try:
            for channel in range(4):
                if mask & (1 << channel):
                    self.log.append({"address": 0x70, "select": 1 << channel})
                    if channel == self.fail_channel:
                        raise OSError("injected I2C failure")
                    self.log.append(
                        {"address": 0x5A, "channel": channel, "abstract_level": amplitude}
                    )
                    self.levels[channel] = amplitude
                    self.log.append({"address": 0x70, "select": 0})
            self.enabled = True
        except OSError:
            self.disable()
            raise


@dataclass
class Pulse:
    start: int
    end: int
    mask: int
    amplitude: int


class Wrist:
    lease_ms = 500
    duty_window_ms = 1000
    duty_limit_ms = 400
    off_ms = 50

    def __init__(self, bus: MockBus | None = None) -> None:
        self.bus = bus or MockBus()
        self.now = 0
        self.session = 0
        self.used_sessions: set[int] = set()
        self.connected = False
        self.armed = False
        self.paused = False
        self.mode = 0  # normal, reduced, muted; local-only control
        self.battery_percent = 100
        self.battery_mv = 4100  # injected mock value, not a measurement
        self.faults = 0
        self.lease_end = 0
        self.last_sequence = -1
        self.seen: OrderedDict[int, tuple[bytes, Result]] = OrderedDict()
        self.pulses: list[Pulse] = []
        self.last_off = [-self.off_ms] * 4
        self.active: Pulse | None = None

    @property
    def state(self) -> State:
        if not self.connected:
            return State.DISCONNECTED
        if self.faults & 16:
            return State.FAULT
        if self.paused or self.mode == 2:
            return State.PAUSED
        return State.ARMED if self.armed else State.DISARMED

    def _stop(self, at: int) -> None:
        if self.active is not None:
            self.active.end = min(self.active.end, at)
            for i in range(4):
                if self.active.mask & (1 << i):
                    self.last_off[i] = self.active.end
        self.active = None
        self.bus.disable()

    def tick(self, now: int) -> None:
        if type(now) is not int or now < self.now:
            raise ValueError("clock must increase monotonically in integer milliseconds")
        # Virtual event time: does NOT assert a physical callback deadline was met.
        if self.active is not None:
            stop_at = min(self.active.end, self.lease_end)
            if now >= stop_at:
                self._stop(stop_at)
        if self.armed and now >= self.lease_end:
            self.armed = False
            self.faults |= 1
        self.now = now

    def connect(self, session: int, now: int, *, authorized: bool) -> None:
        self.disconnect(now)
        uint(session, 32, "session")
        if not authorized:
            raise PermissionError("mock link is not authorized")
        if session == 0 or session in self.used_sessions:
            raise ValueError("fresh nonzero session required")
        self.used_sessions.add(session)
        self.session = session
        self.connected = True
        self.last_sequence = -1
        self.seen.clear()
        # Driver faults remain latched until explicit repair, not reconnect.
        self.faults &= 16

    def disconnect(self, now: int) -> None:
        self.tick(now)
        self._stop(now)
        self.connected = False
        self.armed = False
        self.seen.clear()

    def pause(self, paused: bool, now: int) -> None:
        self.tick(now)
        self.paused = paused
        self._stop(now)
        self.armed = False

    def set_mode(self, mode: int, now: int) -> None:
        if type(mode) is not int or mode not in (0, 1, 2):
            raise ValueError("unknown local mode")
        self.tick(now)
        self.mode = mode
        self._stop(now)
        self.armed = False

    def battery(self, percent: int, millivolts: int, now: int) -> None:
        uint(percent, 8, "percent")
        uint(millivolts, 16, "millivolts")
        if percent > 100:
            raise ValueError("percent above 100")
        self.tick(now)
        self.battery_percent, self.battery_mv = percent, millivolts
        if percent <= 10:
            self._stop(now)
            self.armed = False

    def _ack(self, result: Result, sequence: int = 0) -> Acknowledgment:
        return Acknowledgment(
            result,
            self.session,
            sequence,
            self.now & 0xFFFFFFFF,
            self.state,
            self.battery_percent,
            self.battery_mv,
            self.faults,
        )

    def _admit(self, command: Command) -> Result:
        if command.op == Op.STOP:
            self._stop(self.now)
            self.armed = False
            return Result.ACCEPTED
        remaining = future_ms(command.expires_ms, self.now)
        if not 0 < remaining <= MAX_TTL_MS:
            return Result.STALE
        if self.paused or self.mode == 2:
            return Result.PAUSED
        if self.battery_percent <= 10:
            return Result.LOW_BATTERY
        if self.faults & 16:
            return Result.DRIVER_FAULT
        if command.op == Op.ARM:
            self.armed = True
            self.faults = 0
            self.lease_end = self.now + self.lease_ms
            return Result.ACCEPTED
        if not self.armed:
            return Result.NEEDS_ARM
        if command.op == Op.HEARTBEAT:
            self.lease_end = self.now + self.lease_ms
            return Result.ACCEPTED
        end = self.now + min(command.duration_ms, remaining)
        selected = [i for i in range(4) if command.motor_mask & (1 << i)]
        if any(
            (self.active is not None and self.active.mask & (1 << i))
            or self.now - self.last_off[i] < self.off_ms
            for i in selected
        ):
            return Result.RATE_LIMITED
        recent = [p for p in self.pulses if p.end > self.now - self.duty_window_ms]
        if any(
            sum(p.end - p.start for p in recent if p.mask & (1 << i)) + end - self.now
            > self.duty_limit_ms
            for i in selected
        ):
            return Result.RATE_LIMITED
        self._stop(self.now)
        amplitude = min(command.amplitude, 63) if self.mode == 1 else command.amplitude
        try:
            self.bus.apply(command.motor_mask, amplitude)
        except OSError:
            self.armed = False
            self.faults |= 16
            return Result.DRIVER_FAULT
        self.active = Pulse(self.now, end, command.motor_mask, amplitude)
        self.pulses.append(self.active)
        self.lease_end = self.now + self.lease_ms
        return Result.ACCEPTED

    def receive(self, payload: bytes, now: int) -> Acknowledgment:
        self.tick(now)
        try:
            command = Command.unpack(payload)
        except (ValueError, TypeError):
            return self._ack(Result.INVALID)
        if not self.connected or command.session != self.session:
            return self._ack(Result.WRONG_SESSION, command.sequence)
        # STOP always closes output, even if repeated/older; it never starts output.
        if command.op != Op.STOP:
            if command.sequence in self.seen:
                previous, result = self.seen[command.sequence]
                if payload != previous:
                    return self._ack(Result.INVALID, command.sequence)
                return self._ack(
                    Result.DUPLICATE if result == Result.ACCEPTED else result,
                    command.sequence,
                )
            if command.sequence <= self.last_sequence:
                return self._ack(Result.OUT_OF_ORDER, command.sequence)
        result = self._admit(command)
        self.last_sequence = max(self.last_sequence, command.sequence)
        self.seen[command.sequence] = (payload, result)
        if len(self.seen) > 64:
            self.seen.popitem(last=False)
        return self._ack(result, command.sequence)

    def status(self) -> dict:
        return {
            "evidence": "software-only virtual state; no physical measurements",
            "session": self.session,
            "device_ms": self.now & 0xFFFFFFFF,
            "state": self.state.name,
            "mode": self.mode,
            "paused": self.paused,
            "levels": list(self.bus.levels),
            "driver_enable": self.bus.enabled,
            "battery_percent": self.battery_percent,
            "battery_mv": self.battery_mv,
            "last_sequence": self.last_sequence,
            "faults": self.faults,
        }


@dataclass
class Pending:
    command: Command
    payload: bytes
    sent_ms: int
    retries: int = 0


class ReconnectPolicy:
    """Virtual bounded backoff. Caller must rediscover/bond/handshake, never replay."""

    def __init__(self) -> None:
        self.attempt = 0
        self.next_ms: int | None = None
        self.now = 0

    def failed(self, now: int, jitter_ms: int = 0) -> int:
        if type(now) is not int or now < self.now:
            raise ValueError("nonmonotonic reconnect clock")
        delay = min(250 * (2 ** min(self.attempt, 5)), 8000)
        if type(jitter_ms) is not int or abs(jitter_ms) > delay // 5:
            raise ValueError("jitter outside +/-20 percent")
        self.now = now
        self.next_ms = now + delay + jitter_ms
        self.attempt = min(self.attempt + 1, 6)
        return self.next_ms

    def due(self, now: int) -> bool:
        if type(now) is not int or now < self.now:
            raise ValueError("nonmonotonic reconnect clock")
        self.now = now
        return self.next_ms is not None and now >= self.next_ms

    def connected(self) -> None:
        self.attempt = 0
        self.next_ms = None


class Host:
    """One pending command, exact retries, explicit fresh-source gate, no BLE IO."""

    ack_timeout_ms = 100
    source_ttl_ms = 250

    def __init__(self, session: int, wrist_offset_ms: int = 0) -> None:
        uint(session, 32, "session")
        if not session or type(wrist_offset_ms) is not int:
            raise ValueError("invalid handshake")
        self.session = session
        self.offset = wrist_offset_ms  # injected perfect mapping; real sync is unimplemented
        self.sequence = 0
        self.now = 0
        self.last_source_ms: int | None = None
        self.pending: Pending | None = None
        self.armed = False
        self.closed = False
        self.stop_pending: bytes | None = None

    def _time(self, now: int) -> None:
        if type(now) is not int or now < self.now:
            raise ValueError("nonmonotonic host clock")
        self.now = now

    def observe(self, now: int) -> None:
        self._time(now)
        if self.last_source_ms is not None and not self._fresh(now) and not self.closed:
            self.stop_pending = self.shutdown(now)
        self.last_source_ms = now

    def _fresh(self, now: int) -> bool:
        return self.last_source_ms is not None and now - self.last_source_ms < self.source_ttl_ms

    def prepare(
        self,
        op: Op,
        now: int,
        *,
        duration_ms: int = 0,
        mask: int = 0,
        amplitude: int = 0,
        ttl_ms: int = 300,
    ) -> bytes:
        self._time(now)
        if self.closed or self.pending is not None or self.sequence > 65535:
            raise RuntimeError("new session or completion of pending operation required")
        if type(ttl_ms) is not int or not 0 < ttl_ms <= MAX_TTL_MS:
            raise ValueError("invalid TTL")
        if op != Op.STOP and not self._fresh(now):
            raise RuntimeError("source is not fresh")
        if op in (Op.ALERT, Op.HEARTBEAT) and not self.armed:
            raise RuntimeError("host is not armed")
        command = Command(
            op,
            self.session,
            self.sequence,
            (now + self.offset + ttl_ms) & 0xFFFFFFFF,
            duration_ms,
            mask,
            amplitude,
        )
        payload = command.pack()
        self.sequence += 1
        self.pending = Pending(command, payload, now)
        return payload

    def acknowledge(self, payload: bytes, now: int) -> bool:
        self._time(now)
        if self.closed:
            return False
        pending = self.pending
        if not self._fresh(now) or (
            pending is not None
            and (
                future_ms(pending.command.expires_ms, now + self.offset) <= 0
                or now - pending.sent_ms >= self.ack_timeout_ms
            )
        ):
            # An incoming callback must not depend on tick having run on time.
            # Queue one STOP for the transport loop; rejection alone cannot stop
            # an already-actuating remote wrist.
            self.stop_pending = self.shutdown(now)
            return False
        ack = Acknowledgment.unpack(payload)
        if (
            pending is None
            or ack.session != self.session
            or ack.sequence != pending.command.sequence
            or future_ms(pending.command.expires_ms, now + self.offset) <= 0
        ):
            return False
        accepted = ack.result in (Result.ACCEPTED, Result.DUPLICATE)
        self.armed = accepted and ack.state == State.ARMED
        self.pending = None
        return accepted

    def tick(self, now: int) -> bytes | None:
        self._time(now)
        if self.stop_pending is not None:
            payload, self.stop_pending = self.stop_pending, None
            return payload
        if self.closed:
            return None
        pending = self.pending
        if not self._fresh(now):
            return self.shutdown(now)
        if pending is None:
            return None
        if future_ms(pending.command.expires_ms, now + self.offset) <= 0:
            return self.shutdown(now)
        if now - pending.sent_ms >= self.ack_timeout_ms:
            if pending.retries == 0:
                pending.retries += 1
                pending.sent_ms = now
                return pending.payload
            return self.shutdown(now)
        return None

    def shutdown(self, now: int) -> bytes | None:
        self._time(now)
        self.pending = None
        self.armed = False
        if self.closed:
            return None
        self.closed = True
        # STOP may reuse the highest sequence; firmware permits current-session STOP.
        return Command(
            Op.STOP,
            self.session,
            min(self.sequence, 65535),
            (now + self.offset) & 0xFFFFFFFF,
        ).pack()
