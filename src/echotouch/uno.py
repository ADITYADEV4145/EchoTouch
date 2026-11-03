"""Explicit ADB host-to-UNO Q transport; never a serial or BLE substitute."""

import json
import os
import re
import select
import subprocess
import time
import uuid
from pathlib import Path

PROTOCOL = "echotouch.uno"


class AdbJSONTransport:
    def __init__(self, adb: Path, device: str, remote: str):
        if not device or any(
            c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._:-"
            for c in device
        ):
            raise ValueError("invalid ADB device selector")
        if not re.fullmatch(r"/tmp/echotouch-phase5-[a-f0-9]{32}/uno_service\.py", remote):
            raise ValueError("service must be in a task-owned temporary directory")
        self.process = subprocess.Popen(
            [str(adb), "-s", device, "shell", "-T", "python3", "-u", remote],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=0,
        )
        self.buffer = bytearray()
        try:
            ready = self.read_response(2)
            if ready.get("protocol") != PROTOCOL or ready.get("event") != "ready":
                raise ConnectionError("UNO service not ready")
        except Exception:
            self.close()
            raise

    def exchange(self, message, timeout_s=0.1):
        payload = json.dumps(message, allow_nan=False).encode() + b"\n"
        if len(payload) > 4096:
            raise ValueError("command too large")
        self.process.stdin.write(payload)
        return self.read_response(timeout_s)

    def read_response(self, timeout_s):
        deadline = time.monotonic() + timeout_s
        while b"\n" not in self.buffer:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([self.process.stdout], [], [], remaining)[0]:
                raise TimeoutError("UNO ACK timeout")
            data = os.read(self.process.stdout.fileno(), 4096)
            if not data:
                raise ConnectionError("UNO disconnected")
            self.buffer.extend(data)
            if len(self.buffer) > 8192:
                raise ValueError("UNO ACK overflow")
        line, _, rest = self.buffer.partition(b"\n")
        self.buffer = bytearray(rest)
        if len(line) > 4096:
            raise ValueError("UNO ACK too large")
        return json.loads(line, parse_constant=lambda v: (_ for _ in ()).throw(ValueError(v)))

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=2)
        self.process.stdin.close()
        self.process.stdout.close()


class UnoClient:
    def __init__(self, transport, clock_ms=None):
        self.transport = transport
        self.clock = clock_ms or (lambda: time.monotonic_ns() // 1000000)
        self.session = None
        self.sequence = 0
        self.lower = 0
        self.upper = 0
        self.connected = False
        self.last_source = None
        self.last_ack = None

    def connect(self):
        nonce = uuid.uuid4().hex
        start = self.clock()
        response = self.transport.exchange(
            {"protocol": PROTOCOL, "version": 1, "op": "hello", "nonce": nonce}, 1
        )
        end = self.clock()
        if (
            response.get("protocol") != PROTOCOL
            or response.get("version") != 1
            or response.get("nonce") != nonce
            or response.get("result") != "hello"
            or response.get("board") != "Arduino UnoQ"
            or response.get("physical_ready") is not False
            or not isinstance(response.get("session"), str)
            or len(response["session"]) != 32
            or type(response.get("device_ms")) is not int
            or not 0 <= end - start <= 100
        ):
            self.close()
            raise ConnectionError("UNO identity/version/session/clock negotiation failed")
        self.session = response["session"]
        self.sequence = 0
        self.lower = response["device_ms"] - end
        self.upper = response["device_ms"] - start
        self.connected = True
        self.last_source = None
        self.last_ack = None
        return response

    def command(self, op, source_ms, pattern=None):
        now = self.clock()
        if not self.connected:
            raise ConnectionError("UNO not connected")
        if (
            type(source_ms) is not int
            or not 0 <= now - source_ms < 250
            or self.sequence >= 2**31 - 2
        ):
            self.close()
            raise TimeoutError("stale source or session renewal required")
        self.sequence += 1
        message = {
            "protocol": PROTOCOL,
            "version": 1,
            "session": self.session,
            "seq": self.sequence,
            "op": op,
            "mode": "virtual",
            "expires_ms": min(now + 250, source_ms + 250) + self.lower,
        }
        if pattern is not None:
            message["pattern"] = pattern
        start = self.clock()
        try:
            response = self.transport.exchange(message, 0.1)
            end = self.clock()
            if (
                end - start >= 100
                or end - source_ms >= 250
                or end + self.upper >= message["expires_ms"]
                or response.get("session") != self.session
                or response.get("seq") != self.sequence
                or response.get("protocol") != PROTOCOL
                or response.get("version") != 1
                or response.get("physical_output") is not False
                or response.get("result") not in ("accepted", "duplicate", "priority_suppressed")
            ):
                raise ConnectionError("UNO ACK rejected, late or incompatible")
            self.last_source = source_ms
            self.last_ack = response
            return response
        except Exception:
            self.close()
            raise

    def tick(self):
        if (
            self.connected
            and self.last_source is not None
            and self.clock() - self.last_source >= 250
        ):
            self.close()
            raise TimeoutError("UNO source watchdog")

    def close(self):
        if self.connected:
            try:
                self.transport.exchange(
                    {
                        "protocol": PROTOCOL,
                        "version": 1,
                        "session": self.session,
                        "seq": self.sequence + 1,
                        "op": "stop",
                    },
                    0.05,
                )
            except Exception:
                pass
        self.connected = False
        self.session = None
        self.transport.close()
