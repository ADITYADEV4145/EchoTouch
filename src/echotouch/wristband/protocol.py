"""Version4 independent-channel bench protocol, deliberately distinct from v3."""

import binascii
import struct
from dataclasses import dataclass
from enum import IntEnum

from echotouch.edge.wire import uint
from echotouch.wearable.protocol import BleFragments as BaseBleFragments
from echotouch.wearable.protocol import Framer as BaseFramer
from echotouch.wearable.protocol import Op as BaseOp
from echotouch.wearable.protocol import fragments as fragments

BODY = struct.Struct("<2sBBIQIHIHBBBBHI")
SIZE = 40
VERSION = 4
PATTERNS = {
    1: (1, 150),
    2: (8, 150),
    3: (6, 150),
    4: (15, 240),
    5: (15, 200),
    6: (6, 120),
    7: (15, 40),
}
SERVICE = "b5940015-8f28-4ca4-a87b-e1f465bc2d10"
COMMAND_UUID, STATUS_UUID, BUTTON_UUID = [
    f"b59400{i:02x}-8f28-4ca4-a87b-e1f465bc2d10" for i in (22, 23, 24)
]


class Op(IntEnum):
    HELLO = 1
    CAPABILITIES = 2
    START_PATTERN = 3
    CANCEL_PATTERN = 4
    STOP_ALL = 5
    HEARTBEAT = 6
    DEVICE_STATUS = 7
    BUTTON_EVENT = 8
    COMMAND_ACK = 9
    COMMAND_REJECT = 10
    FAULT = 11
    ENABLE = 12
    EVENT_ACK = 13
    DISABLE_OUTPUT = 14
    SHUTDOWN = 15
    WATCHDOG_EXPIRED = 16
    PLAY_PATTERN = 3
    GET_STATUS = 7
    ENABLE_BENCH_OUTPUT = 12
    ACK = 9
    REJECT = 10


class Result(IntEnum):
    OK = 0
    DUPLICATE = 1
    INVALID = 2
    SESSION = 3
    STALE = 4
    LOCKED = 5
    PRIORITY = 6
    DUTY = 7
    DRIVER = 8
    SEQUENCE = 9
    BUSY = 10


@dataclass(frozen=True)
class Packet:
    op: Op
    device: int = 0
    boot: int = 0
    session: int = 0
    sequence: int = 0
    device_ms: int = 0
    duration_ms: int = 0
    pattern: int = 0
    mask: int = 0
    intensity: int = 0
    priority: int = 0
    flags: int = 0
    value: int = 0

    def __post_init__(self):
        if isinstance(self.op, BaseOp):
            object.__setattr__(self, "op", Op(int(self.op)))

    def pack(self):
        if not isinstance(self.op, Op):
            raise ValueError("opcode")
        for name, bits in (
            ("device", 32),
            ("boot", 64),
            ("session", 32),
            ("sequence", 16),
            ("device_ms", 32),
            ("duration_ms", 16),
            ("pattern", 8),
            ("mask", 8),
            ("intensity", 8),
            ("priority", 8),
            ("flags", 16),
            ("value", 32),
        ):
            uint(getattr(self, name), bits, name)
        if self.mask > 15 or self.intensity > 102 or self.priority > 2:
            raise ValueError("field bounds")
        data = BODY.pack(
            b"E9",
            VERSION,
            self.op,
            self.device,
            self.boot,
            self.session,
            self.sequence,
            self.device_ms,
            self.duration_ms,
            self.pattern,
            self.mask,
            self.intensity,
            self.priority,
            self.flags,
            self.value,
        )
        return data + struct.pack("<H", binascii.crc_hqx(data, 0xFFFF))

    @classmethod
    def unpack(cls, data):
        if len(data) != SIZE or binascii.crc_hqx(data[:-2], 0xFFFF) != int.from_bytes(
            data[-2:], "little"
        ):
            raise ValueError("length/CRC")
        magic, version, op, *fields = BODY.unpack(data[:-2])
        if magic != b"E9" or version != VERSION:
            raise ValueError("protocol mismatch")
        p = cls(Op(op), *fields)
        p.pack()
        return p

    def validate_command(self):
        if self.op == Op.START_PATTERN:
            if self.pattern not in PATTERNS or not 1 <= self.intensity <= 102:
                raise ValueError("pattern/intensity")
            mask, duration = PATTERNS[self.pattern]
            if not 1 <= self.duration_ms <= duration or self.flags & ~1 or self.value:
                raise ValueError("duration/flags")
            if self.flags & 1:
                if self.pattern != 1 or self.mask not in (1, 2, 4, 8) or self.duration_ms > 100:
                    raise ValueError("bench pulse")
            elif not 1 <= self.mask <= 15:
                raise ValueError("pattern mask")
        elif self.op in (
            Op.HELLO,
            Op.CANCEL_PATTERN,
            Op.STOP_ALL,
            Op.HEARTBEAT,
            Op.DEVICE_STATUS,
            Op.ENABLE,
            Op.EVENT_ACK,
            Op.DISABLE_OUTPUT,
            Op.SHUTDOWN,
        ):
            if (
                self.duration_ms
                or self.pattern
                or self.mask
                or self.intensity
                or self.priority
                or self.flags
            ):
                raise ValueError("non-pattern payload")
            if self.op == Op.CANCEL_PATTERN and not 0 <= self.value <= 7:
                raise ValueError("cancel pattern ID")
            if self.op not in (Op.HELLO, Op.EVENT_ACK, Op.CANCEL_PATTERN) and self.value:
                raise ValueError("reserved value")
        else:
            raise ValueError("not a host command")
        return self


class Framer(BaseFramer):
    def __init__(self):
        super().__init__(Packet)


class BleFragments(BaseBleFragments):
    def __init__(self):
        super().__init__(Packet)
