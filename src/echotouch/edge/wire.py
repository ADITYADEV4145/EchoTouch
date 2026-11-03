"""Negotiated protocol v2; v1 unchanged. Board/security integrations remain gated."""

import ctypes
import struct
from dataclasses import dataclass
from enum import IntEnum

from echotouch.tactile import PATTERNS

COMMAND = struct.Struct("<BBIHIHBBBBH")
ACK = struct.Struct("<BBIHIBBHHH")


class Op(IntEnum):
    ARM = 1
    ALERT = 2
    STOP = 3
    HEARTBEAT = 4


def uint(value, bits, name):
    if type(value) is not int or not 0 <= value < 1 << bits:
        raise ValueError(f"invalid {name}")


def future_ms(deadline, now):
    return ((deadline - (now & 0xFFFFFFFF) + (1 << 31)) % (1 << 32)) - (1 << 31)


PATTERN_IDS = {name: index + 1 for index, name in enumerate(PATTERNS)}
SESSION = struct.Struct("<BBHQII")
STATUS = struct.Struct("<BBIHHBBBBHHH")


@dataclass(frozen=True)
class DeviceStatus:
    state: int
    session: int
    last_sequence: int
    battery_mv: int
    battery_percent: int
    mode: int
    active_mask: int
    flags: int
    battery_age_ms: int
    faults: int

    def pack(self):
        for field, bits in [
            ("state", 8),
            ("session", 32),
            ("last_sequence", 16),
            ("battery_mv", 16),
            ("battery_percent", 8),
            ("mode", 8),
            ("active_mask", 8),
            ("flags", 8),
            ("battery_age_ms", 16),
            ("faults", 16),
        ]:
            uint(getattr(self, field), bits, field)
        if (
            self.state > 4
            or self.battery_percent > 100
            or self.active_mask > 15
            or self.flags & ~7
            or self.mode > 1
        ):
            raise ValueError("invalid device status")
        return STATUS.pack(
            2,
            self.state,
            self.session,
            self.last_sequence,
            self.battery_mv,
            self.battery_percent,
            self.mode,
            self.active_mask,
            self.flags,
            self.battery_age_ms,
            self.faults,
            0,
        )

    @classmethod
    def unpack(cls, payload):
        if len(payload) != 20:
            raise ValueError("status length")
        version, *fields, reserved = STATUS.unpack(payload)
        if version != 2 or reserved:
            raise ValueError("status compatibility")
        result = cls(*fields)
        result.pack()
        return result

    @property
    def battery_valid(self):
        return bool(self.flags & 4) and self.battery_age_ms <= 1000


@dataclass(frozen=True)
class PatternCommand:
    op: Op
    session: int
    sequence: int
    expires_ms: int
    pattern: int = 0
    amplitude: int = 0

    def pack(self):
        for name, bits in [
            ("session", 32),
            ("sequence", 16),
            ("expires_ms", 32),
            ("pattern", 8),
            ("amplitude", 8),
        ]:
            uint(getattr(self, name), bits, name)
        if not isinstance(self.op, Op) or not self.session:
            raise ValueError("opcode/session")
        if self.op == Op.ALERT:
            if not 1 <= self.pattern <= 5 or not 1 <= self.amplitude <= 102:
                raise ValueError("pattern/amplitude")
        elif self.pattern or self.amplitude:
            raise ValueError("non-alert payload")
        return COMMAND.pack(
            2,
            self.op,
            self.session,
            self.sequence,
            self.expires_ms,
            0,
            0,
            self.amplitude,
            self.pattern,
            0,
            0,
        )

    @classmethod
    def unpack(cls, payload):
        if len(payload) != 20:
            raise ValueError("length")
        version, op, session, seq, expiry, dur, mask, amp, pattern, flags, reserved = (
            COMMAND.unpack(payload)
        )
        if version != 2 or dur or mask or flags or reserved:
            raise ValueError("version/reserved")
        result = cls(Op(op), session, seq, expiry, pattern, amp)
        result.pack()
        return result


def negotiate(response, nonce, send_ms, receive_ms, *, identity_verified, bonded):
    """Conservative device clock offset interval; no assumed perfect clock sync."""
    if not (identity_verified is True and bonded is True):
        raise PermissionError("identity and encrypted bonded connection required")
    if len(response) != 20 or not 0 <= receive_ms - send_ms <= 50:
        raise ValueError("handshake length/RTT")
    version, kind, caps, echoed, session, device_ms = SESSION.unpack(response)
    if version != 2 or kind != 2 or caps & 3 != 3 or nonce != echoed or not session:
        raise ValueError("incompatible handshake")
    # Expiry uses lower offset bound, so an ambiguous clock expires early.
    return session, device_ms - receive_ms, device_ms - send_ms


class NativeWrist:
    """Native compiled firmware core + injected motor HAL; not a hardware emulator."""

    CALLBACK = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_uint8, ctypes.c_uint8)

    def __init__(self, library, drive):
        self.lib = ctypes.CDLL(str(library))
        self.callback = self.CALLBACK(drive)
        self.lib.wrist_new.argtypes = [self.CALLBACK]
        self.lib.wrist_new.restype = ctypes.c_void_p
        self.ptr = self.lib.wrist_new(self.callback)
        for name in ("wrist_delete", "wrist_disconnect", "wrist_mask", "wrist_state"):
            getattr(self.lib, name).argtypes = [ctypes.c_void_p]
        self.lib.wrist_connect.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint32,
            ctypes.c_uint32,
            ctypes.c_int,
        ]
        self.lib.wrist_tick.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        self.lib.wrist_controls.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        self.lib.wrist_command.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_uint32,
        ]

    def connect(self, session, now=0, authenticated=False):
        return bool(self.lib.wrist_connect(self.ptr, session, now, authenticated))

    def command(self, payload, now):
        return self.lib.wrist_command(self.ptr, payload, len(payload), now)

    def tick(self, now):
        self.lib.wrist_tick(self.ptr, now)

    def controls(self, paused=False, battery_ok=True):
        self.lib.wrist_controls(self.ptr, paused, battery_ok)

    def disconnect(self):
        self.lib.wrist_disconnect(self.ptr)

    @property
    def mask(self):
        return self.lib.wrist_mask(self.ptr)

    @property
    def state(self):
        return self.lib.wrist_state(self.ptr)

    def close(self):
        if self.ptr:
            self.lib.wrist_delete(self.ptr)
            self.ptr = None
