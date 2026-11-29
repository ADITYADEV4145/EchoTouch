"""Bounded USB CDC and optional BlueZ/Bleak transports; no automatic actuation."""

import asyncio
import json
import os
import select
import termios
import time
from collections import deque

from echotouch.wearable.host import Host
from echotouch.wearable.protocol import (
    BUTTON_UUID,
    COMMAND_UUID,
    SERVICE,
    STATUS_UUID,
    BleFragments,
    Framer,
    Op,
    fragments,
)


class SerialLink:
    """POSIX CDC port,115200 8N1. Never selects a port or uploads a sketch."""

    def __init__(self, port, *, framer=None):
        self.port = port
        self.fd = None
        self.framer = framer if framer is not None else Framer()
        self.queue = deque(maxlen=4)

    async def open(self):
        self.fd = os.open(self.port, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        try:
            attrs = termios.tcgetattr(self.fd)
            attrs[0] = attrs[1] = attrs[3] = 0
            attrs[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
            attrs[4] = attrs[5] = termios.B115200
            attrs[6][termios.VMIN] = attrs[6][termios.VTIME] = 0
            termios.tcsetattr(self.fd, termios.TCSANOW, attrs)
            termios.tcflush(self.fd, termios.TCIOFLUSH)
        except Exception:
            os.close(self.fd)
            self.fd = None
            raise

    async def write(self, data):
        if self.fd is None:
            raise ConnectionError("serial closed")
        deadline = time.monotonic() + 0.05
        while data:
            try:
                n = os.write(self.fd, data)
                if not n:
                    raise ConnectionError("serial EOF")
                data = data[n:]
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise TimeoutError("serial write") from None
                await asyncio.sleep(0.001)

    async def read(self, timeout=0.1):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if self.queue:
                return self.queue.popleft()
            if self.fd is None:
                raise ConnectionError("serial closed")
            now = int(time.monotonic() * 1000)
            self.framer.tick(now)
            if select.select([self.fd], [], [], 0)[0]:
                data = os.read(self.fd, 80)
                if not data:
                    raise ConnectionError("serial EOF")
                packets = self.framer.feed(data, now)
                if len(self.queue) + len(packets) > 4:
                    raise OverflowError("serial response queue")
                self.queue.extend(p.pack() for p in packets)
            await asyncio.sleep(0.001)
        raise TimeoutError("serial response")

    async def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
        self.queue.clear()
        self.framer.reset()


class NativeLink:
    """Same transport interface, executing the compiled firmware with virtual pins."""

    def __init__(self, core, clock=None):
        self.core = core
        self.clock = clock or (lambda: int(time.monotonic() * 1000))
        self.queue = deque(maxlen=4)
        self.origin = self.clock()
        self.device_now = 1000
        self.connected = False
        self.drop_ack = False

    def advance(self):
        target = 1000 + self.clock() - self.origin
        if target - self.device_now > 1000:
            self.core.tick(target)  # bounded fail-closed simulator gap, not a real timer
        else:
            for t in range(self.device_now + 1, target + 1):
                self.core.tick(t)
        self.device_now = target

    async def open(self):
        self.connected = True

    async def write(self, data):
        if not self.connected:
            raise ConnectionError("native disconnected")
        self.advance()
        response = self.core.exchange(data, self.device_now)
        if not self.drop_ack:
            if len(self.queue) == self.queue.maxlen:
                raise OverflowError("native response queue")
            self.queue.append(response)

    async def read(self, timeout=0.1):
        if self.queue:
            return self.queue.popleft()
        await asyncio.sleep(timeout)
        self.advance()
        raise TimeoutError("simulated lost ACK")

    async def close(self):
        self.connected = False
        self.queue.clear()
        self.core.disconnect()


async def bluez_security(client):
    """Fail closed outside Linux BlueZ. Pairing alone is insufficient evidence.

    Firmware additionally requires encrypted MITM-protected attribute access.
    This is not remote attestation; qualify the exact OS/stack before hardware use.
    """
    backend = getattr(client, "_backend", None)
    path = getattr(backend, "_device_path", None)
    if not path or not path.startswith("/org/bluez/"):
        return False
    for prop in ("Paired", "Trusted", "Connected"):
        proc = await asyncio.create_subprocess_exec(
            "busctl",
            "--system",
            "--json=short",
            "get-property",
            "org.bluez",
            path,
            "org.bluez.Device1",
            prop,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, _ = await asyncio.wait_for(proc.communicate(), 2)
        except TimeoutError:
            proc.kill()
            await proc.wait()
            return False
        if proc.returncode or json.loads(stdout).get("data") != [True]:
            return False
    return True


class BleLink:
    """Exact bonded peer, encrypted GATT. BLE control stays off in default firmware."""

    service_uuid = SERVICE
    command_uuid = COMMAND_UUID
    status_uuid = STATUS_UUID
    button_uuid = BUTTON_UUID
    fragment_type = BleFragments

    def __init__(self, address, *, security_check=bluez_security, client_factory=None):
        self.address = address
        self.security_check = security_check
        self.client_factory = client_factory
        self.client = None
        self.queue = asyncio.Queue(maxsize=4)
        self.fault = None
        self.assemblers = {}

    def notification(self, sender, data):
        key = getattr(sender, "uuid", str(sender))
        if key not in self.assemblers and len(self.assemblers) >= 2:
            self.fault = "unknown characteristic"
            return
        assembler = self.assemblers.setdefault(key, self.fragment_type())
        try:
            packet = assembler.feed(data, int(time.monotonic() * 1000))
            if packet is not None:
                self.queue.put_nowait(packet)
        except (ValueError, TimeoutError, asyncio.QueueFull) as error:
            self.fault = type(error).__name__

    async def open(self):
        if self.client_factory is None:
            from bleak import BleakClient

            self.client_factory = BleakClient
        self.client = self.client_factory(self.address, pair=True, timeout=10)
        try:
            await self.client.connect()
            if not await self.security_check(self.client):
                raise PermissionError("existing OS-verified bonded/trusted peer required")
            service = self.client.services.get_service(self.service_uuid)
            if service is None or any(
                service.get_characteristic(u) is None
                for u in (self.command_uuid, self.status_uuid, self.button_uuid)
            ):
                raise ValueError("configured GATT mismatch")
            await self.client.start_notify(self.status_uuid, self.notification)
            await self.client.start_notify(self.button_uuid, self.notification)
        except Exception:
            await self.close()
            raise

    async def write(self, data):
        if self.fault or not self.client or not self.client.is_connected:
            raise ConnectionError(self.fault or "BLE disconnected")
        for part in fragments(data):
            await self.client.write_gatt_char(self.command_uuid, part, response=True)

    async def read(self, timeout=0.1):
        if self.fault:
            raise ConnectionError(self.fault)
        return await asyncio.wait_for(self.queue.get(), timeout)

    async def close(self):
        if self.client:
            await self.client.disconnect()
            self.client = None
        while not self.queue.empty():
            self.queue.get_nowait()


class Client:
    def __init__(self, link, host=None, clock=None):
        self.link = link
        self.host = host or Host()
        self.clock = clock or (lambda: int(time.monotonic() * 1000))

    async def exchange(self, data):
        try:
            await asyncio.wait_for(self.link.write(data), 0.05)
            deadline = time.monotonic() + 0.1
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("ACK wait")
                p = self.host.receive(await self.link.read(remaining), self.clock())
                if p.op != Op.BUTTON_EVENT:
                    return p
                # Event handling is bounded; ACK queued after current response.
        except Exception:
            await self.close()
            raise

    async def open(self):
        try:
            await self.link.open()
            return await self.exchange(self.host.hello(self.clock()))
        except Exception:
            await self.link.close()
            raise

    async def command(self, op, **kwargs):
        try:
            return await self.exchange(self.host.command(op, self.clock(), **kwargs))
        except Exception:
            await self.close()
            raise

    async def acknowledge_buttons(self):
        for event in list(self.host.events):
            await self.command(Op.EVENT_ACK, value=event.value)
            self.host.events.popleft()

    async def close(self):
        # Best effort STOP then disconnect; independent MCU expiry remains required.
        try:
            if self.host.session:
                data = self.host.command(Op.STOP_ALL, self.clock())
                await asyncio.wait_for(self.link.write(data), 0.05)
        except Exception:
            pass
        finally:
            self.host.fail("closed")
            await self.link.close()
