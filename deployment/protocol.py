"""Proposed v1 wire records. No radio or actuator access."""

import struct
from dataclasses import dataclass
from enum import IntEnum

COMMAND = struct.Struct("<BBIHIHBBBBH")
ACK = struct.Struct("<BBIHIBBHHH")
VERSION = 1
MAX_TTL_MS = 500
MAX_PULSE_MS = 300


class Op(IntEnum):
    ARM = 1
    ALERT = 2
    STOP = 3
    HEARTBEAT = 4


class State(IntEnum):
    DISCONNECTED = 0
    DISARMED = 1
    ARMED = 2
    PAUSED = 3
    FAULT = 4


class Result(IntEnum):
    ACCEPTED = 0
    DUPLICATE = 1
    INVALID = 2
    WRONG_SESSION = 3
    STALE = 4
    PAUSED = 5
    LOW_BATTERY = 6
    OUT_OF_ORDER = 7
    NEEDS_ARM = 8
    RATE_LIMITED = 9
    DRIVER_FAULT = 10


def uint(value: int, bits: int, name: str) -> None:
    if type(value) is not int or not 0 <= value < 1 << bits:
        raise ValueError(f"invalid {name}")


def future_ms(deadline: int, now: int) -> int:
    """Signed modular difference, valid only for intervals shorter than 2**31 ms."""
    return ((deadline - (now & 0xFFFFFFFF) + (1 << 31)) % (1 << 32)) - (1 << 31)


@dataclass(frozen=True)
class Command:
    op: Op
    session: int
    sequence: int
    expires_ms: int
    duration_ms: int = 0
    motor_mask: int = 0
    amplitude: int = 0

    def pack(self) -> bytes:
        if not isinstance(self.op, Op):
            raise ValueError("invalid opcode")
        for name, bits in (
            ("session", 32),
            ("sequence", 16),
            ("expires_ms", 32),
            ("duration_ms", 16),
            ("motor_mask", 8),
            ("amplitude", 8),
        ):
            uint(getattr(self, name), bits, name)
        if self.session == 0:
            raise ValueError("zero session")
        if self.op == Op.ALERT:
            if not (
                1 <= self.duration_ms <= MAX_PULSE_MS
                and 1 <= self.motor_mask <= 15
                and 1 <= self.amplitude <= 127
            ):
                raise ValueError("invalid alert limits")
        elif self.duration_ms or self.motor_mask or self.amplitude:
            raise ValueError("non-alert payload")
        return COMMAND.pack(
            VERSION,
            self.op,
            self.session,
            self.sequence,
            self.expires_ms,
            self.duration_ms,
            self.motor_mask,
            self.amplitude,
            0,
            0,
            0,
        )

    @classmethod
    def unpack(cls, payload: bytes) -> "Command":
        if len(payload) != COMMAND.size:
            raise ValueError("command must be 20 bytes")
        version, op, session, seq, expiry, duration, mask, amp, profile, flags, reserved = (
            COMMAND.unpack(payload)
        )
        if version != VERSION or profile or flags or reserved:
            raise ValueError("unsupported command fields")
        command = cls(Op(op), session, seq, expiry, duration, mask, amp)
        command.pack()
        return command


@dataclass(frozen=True)
class Acknowledgment:
    result: Result
    session: int
    sequence: int
    device_ms: int
    state: State
    battery_percent: int
    battery_mv: int
    faults: int

    def pack(self) -> bytes:
        return ACK.pack(
            VERSION,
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
    def unpack(cls, payload: bytes) -> "Acknowledgment":
        if len(payload) != ACK.size:
            raise ValueError("ACK must be 20 bytes")
        version, result, session, seq, now, state, percent, mv, faults, reserved = ACK.unpack(
            payload
        )
        if version != VERSION or reserved or percent > 100:
            raise ValueError("invalid ACK")
        return cls(Result(result), session, seq, now, State(state), percent, mv, faults)
