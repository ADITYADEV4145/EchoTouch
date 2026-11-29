"""Fixed40-byte protocol v3, distinct from preserved legacy v1/v2 interfaces."""

import binascii
import struct
from dataclasses import dataclass
from enum import IntEnum

from echotouch.edge.wire import uint

BODY = struct.Struct("<2sBBIQIHIHBBBBHI")
SIZE = 40
VERSION = 3
PATTERNS = {1: (1, 150), 2: (8, 150), 3: (6, 150), 4: (9, 240), 5: (15, 240)}
SERVICE = "b5940009-8f28-4ca4-a87b-e1f465bc2d10"
COMMAND_UUID, STATUS_UUID, BUTTON_UUID = [
    f"b59400{i:02x}-8f28-4ca4-a87b-e1f465bc2d10" for i in (10, 11, 12)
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
            elif self.mask != mask:
                raise ValueError("pattern mask")
        elif self.op in (
            Op.HELLO,
            Op.CANCEL_PATTERN,
            Op.STOP_ALL,
            Op.HEARTBEAT,
            Op.DEVICE_STATUS,
            Op.ENABLE,
            Op.EVENT_ACK,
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
            if self.op not in (Op.HELLO, Op.EVENT_ACK) and self.value:
                raise ValueError("reserved value")
        else:
            raise ValueError("not a host command")
        return self


class Framer:
    """Bounded stream decoder. Call tick during silence; every error must lock output."""

    def __init__(self, packet_type=Packet):
        self.packet_type = packet_type
        self.buffer = bytearray()
        self.started_ms = None

    def feed(self, data, now):
        if len(data) > SIZE * 2 or len(self.buffer) + len(data) > SIZE * 2:
            self.reset()
            raise ValueError("receive capacity")
        if data and not self.buffer:
            self.started_ms = now
        self.buffer.extend(data)
        packets = []
        while len(self.buffer) >= SIZE:
            raw = bytes(self.buffer[:SIZE])
            del self.buffer[:SIZE]
            try:
                packets.append(self.packet_type.unpack(raw))
            except ValueError:
                self.reset()
                raise
            self.started_ms = now if self.buffer else None
        return packets

    def tick(self, now):
        if self.started_ms is not None and now - self.started_ms >= 50:
            self.reset()
            raise TimeoutError("partial packet")

    def reset(self):
        self.buffer.clear()
        self.started_ms = None


def fragments(data):
    """Three ordered ATT payloads fit the default23-byte MTU (20-byte value)."""
    if len(data) != SIZE:
        raise ValueError("fragment packet size")
    return [bytes((0xA9, i)) + data[i * 18 : (i + 1) * 18] for i in range(3)]


class BleFragments:
    def __init__(self, packet_type=Packet):
        self.packet_type = packet_type
        self.data = bytearray()
        self.next_index = 0
        self.started = None

    def feed(self, data, now):
        if (
            len(data) < 2
            or data[0] != 0xA9
            or data[1] != self.next_index
            or len(data) != (6 if self.next_index == 2 else 20)
        ):
            self.reset()
            raise ValueError("BLE fragment order/length")
        if self.started is None:
            self.started = now
        if now - self.started >= 50:
            self.reset()
            raise TimeoutError("BLE fragment timeout")
        self.data.extend(data[2:])
        self.next_index += 1
        if self.next_index == 3:
            result = bytes(self.data)
            self.reset()
            self.packet_type.unpack(result)
            return result
        return None

    def reset(self):
        self.data.clear()
        self.next_index = 0
        self.started = None
