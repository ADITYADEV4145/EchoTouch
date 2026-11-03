from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from echotouch.edge.camera import CameraAdapter, Packet, StreamRecorder, replay_stream
from echotouch.edge.drivers import DRV2605Array, MotorProfile
from echotouch.edge.runtime import EdgeRuntime, Envelope, LatestQueue
from echotouch.edge.transport import MockLink, PatternHost
from echotouch.edge.wire import NativeWrist, Op
from echotouch.input import Frame
from echotouch.vision.contracts import CameraModel, Detection


def packet():
    return Packet(
        np.zeros((48, 64, 3), np.uint8), np.full((48, 64), 1000, np.uint16), 1, 1, 10, 1, "approved"
    )


def camera():
    return CameraModel(64, 48, 50, 50, 32, 24, "test-output-calibration")


class Backend:
    calibration = {"kind": "injected test"}

    def connect(self, *args):
        self.closed = False

    def poll(self):
        return self.packet

    def close(self):
        self.closed = True


@pytest.mark.parametrize("defect", ["depth", "sync", "stale", "identity", "timeout", "disorder"])
def test_camera_validation_and_reconnect(defect):
    backend = Backend()
    adapter = CameraAdapter(backend, camera(), "approved", output_calibration_verified=True)
    adapter.connect()
    backend.packet = packet()
    assert adapter.read(10.01).depth_m.mean() == 1
    bad = {
        "depth": replace(packet(), rgb_s=2, sequence=2, depth_mm=np.zeros((48, 64), np.uint16)),
        "sync": replace(packet(), rgb_s=2, sequence=2),
        "stale": replace(packet(), rgb_s=2, depth_s=2, sequence=2, host_capture_s=1),
        "identity": replace(packet(), device_id="wrong"),
        "timeout": None,
        "disorder": packet(),
    }[defect]
    backend.packet = bad
    with pytest.raises((ValueError, TimeoutError)):
        adapter.read(10.01)
    assert not adapter.connected and backend.closed
    adapter.connect()
    backend.packet = packet()
    assert adapter.read(10.01)
    assert adapter.diagnostics["reconnects"] == 2


def test_calibration_gate_and_stream_recording(tmp_path):
    with pytest.raises(RuntimeError):
        CameraAdapter(Backend(), camera(), "approved").connect()
    frame = Frame(1, packet().rgb, np.ones((48, 64), np.float32), np.ones((48, 64)))
    root = tmp_path / "stream"
    recorder = StreamRecorder(root, camera(), {"kind": "injected"})
    recorder.append(frame)
    assert next(replay_stream(root)).timestamp_s == 1
    with (root / "00000000.npz").open("ab") as f:
        f.write(b"corrupt")
    with pytest.raises(ValueError, match="hash"):
        next(replay_stream(root))


def test_latest_queue():
    queue = LatestQueue(2)
    for i in range(100):
        queue.put(Envelope(None, i, i))
    assert queue.latest().sequence == 99
    assert queue.dropped == 99 and len(queue.items) == 0
    with pytest.raises(ValueError):
        queue.put(Envelope(None, 0, 0))


def test_drv_registers_and_fail_closed():
    class Bus:
        def __init__(self):
            self.log = []
            self.fail = False

        def write(self, a, b):
            if self.fail:
                raise OSError("stuck bus")
            self.log.append((a, b))

        def read_register(self, a, r):
            return 0xE0 if r == 0 else 0xFF

    bus = Bus()
    enabled = []
    profile = MotorProfile(
        "FAKE_TEST_ONLY", "unit test fixture, not real voltage values", 40, 50, True
    )
    driver = DRV2605Array(bus, enabled.append, [profile] * 4, electrical_approval=True)
    driver.initialize()
    assert (0x5A, bytes([0x1D, 0xF7])) in bus.log
    assert driver.apply(5, 76) == 1
    assert [payload for addr, payload in bus.log if addr == 0x70][-8:] == [
        b"\x01",
        b"\x00",
        b"\x02",
        b"\x00",
        b"\x04",
        b"\x00",
        b"\x08",
        b"\x00",
    ]
    bus.fail = True
    assert driver.apply(1, 76) == 0 and enabled[-1] is False
    with pytest.raises(ValueError):
        DRV2605Array(
            bus, enabled.append, [replace(profile, verified=False)] * 4, electrical_approval=True
        ).initialize()
    with pytest.raises(RuntimeError, match="EN transient"):
        DRV2605Array(bus, enabled.append, [profile] * 4).initialize()


def setup(native_library, detector=None):
    now = [0]
    core = NativeWrist(native_library, lambda m, a: 1)
    assert core.connect(1, authenticated=True)
    link = MockLink(core)
    host = PatternHost(link.send, link.disconnect, 1)
    detector = detector or SimpleNamespace(
        detect=lambda rgb: (Detection((20, 10, 45, 40), "person", 0.9),)
    )
    runtime = EdgeRuntime(camera(), detector, host, link, lambda: now[0])
    frame = Frame(0, packet().rgb, np.full((48, 64), 0.5, np.float32), np.ones((48, 64)))
    return runtime, core, host, link, now, frame


def test_end_to_end_native_and_silence(native_library):
    runtime, core, host, link, now, frame = setup(native_library)
    try:
        row = runtime.step(Envelope(frame, 0, 0))
        assert row["hardware"] == "simulated" and core.mask != 0
        assert row["guidance"]["state"] == "unavailable"
        assert any(m["accepted_for_send"] for m in row["wire"])
        now[0] = 251
        host.tick(now[0])
        core.tick(now[0])
        assert core.mask == 0 and host.state == "disconnected"
    finally:
        core.close()


@pytest.mark.parametrize(
    "failure", ["depth", "model", "timeout", "stale", "post_stale", "disorder", "ble", "ack"]
)
def test_failure_paths(native_library, failure):
    runtime, core, host, link, now, frame = setup(native_library)
    try:
        if failure == "depth":
            frame = replace(frame, depth_m=np.full((48, 64), np.nan))
        if failure == "model":

            def broken(rgb):
                raise RuntimeError("model failed")

            runtime.detector = SimpleNamespace(detect=broken)
        if failure in ("timeout", "post_stale"):

            def slow(rgb):
                now[0] = 101 if failure == "timeout" else 251
                return ()

            runtime.detector = SimpleNamespace(detect=slow)
            if failure == "post_stale":
                runtime.limit = 300
        if failure == "stale":
            now[0] = 251
        if failure == "disorder":
            runtime.last_frame_s = 1
        if failure == "ble":
            link.disconnect()
        if failure == "ack":
            link.drop_ack = True
        row = runtime.step(Envelope(frame, 0, 0))
        if failure == "ack":
            now[0] = 101
            host.tick(101)
        else:
            assert row["state"] not in ("initializing", "degraded_camera_body_alignment_unverified")
        assert core.mask == 0
        if failure != "ack":
            assert host.state == "disconnected"
    finally:
        core.close()


def test_delayed_ack_rejected(native_library):
    runtime, core, host, link, now, frame = setup(native_library)
    try:
        host.issue(Op.ARM, 0, 0)
        assert not link.deliver(host, 101)
        assert core.mask == 0 and host.reason == "late_ack_or_stale_source"
    finally:
        core.close()


def test_rate_limit_is_not_credited_as_delivered(native_library):
    _, core, host, link, _, _ = setup(native_library)
    try:
        assert host.issue(Op.ARM, 0, 0) and link.deliver(host, 0)
        for now in (0, 200, 400):
            assert host.issue(Op.ALERT, now, now, "left_obstacle")
            assert link.deliver(host, now)
        core.tick(600)
        assert host.issue(Op.ALERT, 600, 600, "left_obstacle")
        assert not link.deliver(host, 600)
        assert host.last_result == 9 and host.state == "armed" and core.mask == 0
        assert host.issue(Op.HEARTBEAT, 600, 600)
        assert link.deliver(host, 600)
    finally:
        core.close()


def test_gatt_boundary_security_and_characteristics():
    import asyncio

    from echotouch.edge.transport import BleakGatt

    class Client:
        def __init__(self):
            self.connected = False
            self.writes = []
            service = SimpleNamespace(get_characteristic=lambda u: object())
            self.services = SimpleNamespace(get_service=lambda u: service)

        async def connect(self):
            self.connected = True

        async def disconnect(self):
            self.connected = False

        async def start_notify(self, u, cb):
            self.callback = cb

        async def write_gatt_char(self, u, payload, response):
            self.writes.append(payload)

        async def read_gatt_char(self, u):
            return b"\x00" * 20

    async def run():
        client = Client()

        async def denied(c):
            return False

        bad = BleakGatt(client, denied)
        with pytest.raises(PermissionError):
            await bad.open(lambda *a: None)
        assert not client.connected

        async def verified(c):
            return True  # injected trust; no claim of real bonding

        good = BleakGatt(client, verified)
        await good.open(lambda *a: None)
        from echotouch.edge.wire import PatternCommand

        command = PatternCommand(Op.ARM, 1, 1, 250).pack()
        await good.write(command)
        assert client.writes == [command]
        assert await good.exchange_session(b"\x00" * 20) == b"\x00" * 20
        await good.close()
        assert not client.connected

    asyncio.run(run())


def test_output_intrinsics_mismatch_and_connect_cleanup():
    backend = Backend()
    adapter = CameraAdapter(backend, camera(), "approved", output_calibration_verified=True)
    adapter.connect()
    backend.packet = replace(packet(), intrinsic=np.eye(3))
    with pytest.raises(ValueError, match="intrinsics"):
        adapter.read(10)
    assert backend.closed

    def broken(*args):
        raise OSError("USB open failed")

    backend.connect = broken
    with pytest.raises(OSError):
        adapter.connect()
    assert backend.closed and not adapter.connected
