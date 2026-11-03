"""UNO Q Linux diagnostic/virtual-haptics service. NEVER imports GPIO/I2C drivers.

JSONL protocol v1 is separate from wrist BLE v2. Run via documented ADB shell -T.
No command or flag can enable physical output in this service.
"""

import json
import os
import secrets
import select
import sys
import time
from pathlib import Path

PROTOCOL = "echotouch.uno"
PATTERNS = {
    "left_obstacle": (1, ((0, 150, 1),)),
    "right_obstacle": (1, ((0, 150, 8),)),
    "ahead_obstruction": (2, ((0, 150, 6),)),
    "approaching_event": (3, ((0, 80, 9), (160, 80, 9))),
    "perception_unavailable": (4, ((0, 80, 15), (160, 80, 15))),
}


class Node:
    def __init__(self, clock=None, board_identity=None):
        self.clock = clock or (lambda: time.monotonic_ns() // 1000000)
        self.board_identity = board_identity
        self.session = None
        self.last_seq = 0
        self.previous = None
        self.previous_ack = None
        self.armed = False
        self.lease = 0
        self.pattern = None
        self.start = 0
        self.expiry = 0

    def stop(self):
        self.armed = False
        self.pattern = None

    def state(self):
        now = self.clock()
        if now >= self.lease or now >= self.expiry:
            self.stop()
        mask = 0
        if self.armed and self.pattern:
            for offset, duration, motors in PATTERNS[self.pattern][1]:
                if offset <= now - self.start < offset + duration:
                    mask = motors
            if now - self.start >= max(o + d for o, d, m in PATTERNS[self.pattern][1]):
                self.pattern = None
        return {
            "armed": self.armed,
            "virtual_motor_mask": mask,
            "physical_output": False,
            "pattern": self.pattern,
            "mode": "virtual_only",
        }

    def handle(self, request):
        now = self.clock()
        base = {"protocol": PROTOCOL, "version": 1, "device_ms": now, "physical_ready": False}

        def ack(result):
            return {
                **base,
                "session": self.session,
                "seq": request.get("seq"),
                "result": result,
                **self.state(),
            }

        if (
            not isinstance(request, dict)
            or request.get("protocol") != PROTOCOL
            or request.get("version") != 1
        ):
            self.stop()
            return {**base, "result": "incompatible"}
        op = request.get("op")
        if op == "hello":
            nonce = request.get("nonce")
            if not isinstance(nonce, str) or not 16 <= len(nonce) <= 64:
                self.stop()
                return ack("invalid_nonce")
            self.stop()
            self.session = secrets.token_hex(16)
            self.last_seq = 0
            self.previous = None
            self.previous_ack = None
            return {
                **base,
                "session": self.session,
                "nonce": nonce,
                "result": "hello",
                "board": self.board_identity
                or (
                    Path("/proc/device-tree/model").read_text().strip("\0\n")
                    if Path("/proc/device-tree/model").exists()
                    else "unverified_host"
                ),
                **self.state(),
            }
        if not self.session or request.get("session") != self.session:
            return ack("wrong_session")
        seq = request.get("seq")
        if type(seq) is not int or not 1 <= seq < 2**31:
            return ack("invalid_sequence")
        if op == "stop":
            self.stop()
            return ack("stopped")
        self.state()  # enforce lease even if a callback arrives before the polling timer
        if seq == self.last_seq:
            if request == self.previous:
                return {
                    **self.previous_ack,
                    "result": "duplicate",
                    **self.state(),
                    "device_ms": now,
                }
            return ack("sequence_conflict")
        if seq < self.last_seq:
            return ack("out_of_order")
        expiry = request.get("expires_ms")
        if type(expiry) is not int or not 0 < expiry - now <= 250:
            return ack("stale")
        if request.get("mode") != "virtual":
            self.stop()
            return ack("physical_disabled")
        if op not in ("arm", "pattern", "heartbeat", "status"):
            return ack("invalid_op")
        if op != "arm" and not self.armed:
            return ack("needs_arm")
        if op == "pattern":
            pattern = request.get("pattern")
            if pattern not in PATTERNS:
                return ack("invalid_pattern")
            if self.pattern and PATTERNS[pattern][0] <= PATTERNS[self.pattern][0]:
                return ack("priority_suppressed")
            self.pattern = pattern
            self.start = now
        if op == "arm":
            self.armed = True
            self.pattern = None
        self.lease = now + 500
        self.expiry = expiry
        self.last_seq = seq
        self.previous = dict(request)
        self.previous_ack = ack("accepted")
        return self.previous_ack


def serve():
    node = Node()
    print(json.dumps({"protocol": PROTOCOL, "version": 1, "event": "ready"}), flush=True)
    buffer = bytearray()
    try:
        while True:
            node.state()
            if b"\n" not in buffer:
                if not select.select([sys.stdin.buffer], [], [], 0.01)[0]:
                    continue
                chunk = os.read(sys.stdin.fileno(), 4096)
                if not chunk:
                    break
                buffer.extend(chunk)
                if len(buffer) > 4096:
                    node.stop()
                    break
                if b"\n" not in buffer:
                    continue
            line, _, rest = buffer.partition(b"\n")
            buffer = bytearray(rest)
            try:
                request = json.loads(
                    line, parse_constant=lambda v: (_ for _ in ()).throw(ValueError(v))
                )
                if not isinstance(request, dict):
                    raise ValueError("object required")
                start = time.perf_counter_ns()
                result = node.handle(request)
                result["processing_ns"] = time.perf_counter_ns() - start
            except (ValueError, TypeError, KeyError):
                node.stop()
                result = {
                    "protocol": PROTOCOL,
                    "version": 1,
                    "result": "invalid_json",
                    "physical_ready": False,
                }
            print(json.dumps(result, allow_nan=False), flush=True)
    finally:
        node.stop()


if __name__ == "__main__":
    serve()
