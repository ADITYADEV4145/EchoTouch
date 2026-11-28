"""Deterministic UVC contracts; no real camera is opened by default."""

from dataclasses import replace

import cv2
import numpy as np
import pytest

from echotouch.sensors.uvc import (
    ASTRA_RGB,
    CVSession,
    DeviceIdentityError,
    UVCConfig,
    verify_identity,
)


class Capture:
    def __init__(self, frame=None, opened=True):
        self.frame = np.full((4, 6, 3), (10, 20, 30), np.uint8) if frame is None else frame
        self.opened, self.closed, self.ok = opened, False, True
        self.props = {
            cv2.CAP_PROP_FRAME_WIDTH: 6,
            cv2.CAP_PROP_FRAME_HEIGHT: 4,
            cv2.CAP_PROP_FPS: 30.0,
            cv2.CAP_PROP_FOURCC: 42,
        }

    def isOpened(self):
        return self.opened

    def set(self, prop, value):
        self.props[prop] = value
        return True

    def get(self, prop):
        return self.props.get(prop, 0)

    def getBackendName(self):
        return "FAKE_V4L2"

    def read(self):
        return self.ok, self.frame

    def release(self):
        self.closed = True


def session(capture, **options):
    return CVSession(
        UVCConfig(width=6, height=4),
        lambda path, backend: capture,
        identity=lambda p: {"device": p, "usb_vid": "2bc5", "usb_pid": "0501"},
        **options,
    )


@pytest.mark.parametrize(
    "device",
    [
        "/dev/video0",
        ASTRA_RGB.replace("index0", "index1"),
        ASTRA_RGB.replace("Astra", "Other"),
        "/dev/v4l/by-id/astra",
    ],
)
def test_wrong_camera_never_falls_back(device):
    with pytest.raises(DeviceIdentityError):
        UVCConfig(device=device)


def test_absent_identity_and_open_failure(monkeypatch):
    monkeypatch.setattr("echotouch.sensors.uvc.platform.system", lambda: "Linux")
    monkeypatch.setattr("echotouch.sensors.uvc.Path.is_symlink", lambda p: False)
    with pytest.raises(FileNotFoundError):
        verify_identity(ASTRA_RGB)
    capture = Capture(opened=False)
    with pytest.raises(ConnectionError):
        session(capture).start()
    assert capture.closed


def test_negotiation_channels_and_monotonic_ids():
    capture = Capture()
    tick = iter([10.0, 10.01, 10.02, 10.03])
    source = session(capture, clock=lambda: next(tick))
    source.start()
    a, b = source.read(), source.read()
    assert a.image[0, 0].tolist() == [30, 20, 10]
    assert not a.image.flags.writeable
    assert b.sequence == a.sequence + 1 and b.host_s > a.host_s
    assert a.device_s is None and a.clock_domain == "host_receive_monotonic"
    assert source.metadata["depth_available"] is False
    assert source.metadata["backend"] == "FAKE_V4L2"
    source.close()
    assert capture.closed


@pytest.mark.parametrize(
    "frame",
    [
        np.zeros((0, 6, 3), np.uint8),
        np.zeros((4, 6, 4), np.uint8),
        np.zeros((4, 6, 3), np.float32),
        np.zeros((5, 6, 3), np.uint8),
    ],
)
def test_invalid_payload_and_mode_drift(frame):
    capture = Capture(frame)
    source = session(capture)
    source.start()
    with pytest.raises(ValueError):
        source.read()
    source.close()
    assert capture.closed


def test_pixel_format_drift_and_failed_read():
    capture = Capture()
    source = session(capture)
    source.start()
    capture.props[cv2.CAP_PROP_FOURCC] = 99
    with pytest.raises(ValueError, match="pixel format"):
        source.read()
    capture.ok = False
    with pytest.raises(ConnectionError):
        source.read()
    source.close()


def test_resolution_negotiation_failure_releases():
    capture = Capture()
    capture.set = lambda prop, value: False
    capture.props[cv2.CAP_PROP_FRAME_WIDTH] = 123
    with pytest.raises(ValueError, match="negotiated"):
        session(capture).start()
    assert capture.closed
    with pytest.raises(ValueError):
        replace(UVCConfig(), fps=float("nan"))


def test_isolated_worker_read_timeout_and_process_cleanup(tmp_path, monkeypatch):
    import json
    import struct
    import subprocess
    import sys

    from echotouch.sensors.uvc import UVC

    helper = tmp_path / "worker.py"
    header = json.dumps({"event": "ready", "metadata": {"usb_pid": "0501"}}).encode()
    payload = struct.pack(">I", len(header)) + header
    helper.write_text(f"import os,time\nos.write(1,{payload!r})\ntime.sleep(30)\n")
    popen = subprocess.Popen
    monkeypatch.setattr("echotouch.sensors.uvc.verify_identity", lambda _: {})
    monkeypatch.setattr(
        "echotouch.sensors.uvc.subprocess.Popen",
        lambda *a, **k: popen([sys.executable, str(helper)], **k),
    )
    source = UVC(config=UVCConfig(read_timeout_s=0.05))
    try:
        source.start()
        proc = source.process
        with pytest.raises(TimeoutError):
            source.read()
    finally:
        source.close()
    assert source.process is None and proc.poll() is not None


def test_shared_frame_ack_keeps_owned_frames_stable(tmp_path, monkeypatch):
    import subprocess
    import sys

    from echotouch.sensors.uvc import UVC

    helper = tmp_path / "shared_worker.py"
    helper.write_text("""import sys,os,mmap,json,struct,time
m=mmap.mmap(int(sys.argv[1]),72)
def send(h):
 b=json.dumps(h).encode();sys.stdout.buffer.write(struct.pack('>I',len(b))+b);sys.stdout.buffer.flush()
send({'event':'ready','metadata':{'usb_pid':'0501'}})
for seq in range(2):
 m[:]=bytes([seq])*72
 send({'event':'frame','transport':'shared_mmap_rgb8','bytes':72,'shape':[4,6,3],
       'channel_order':'RGB8','host_s':time.monotonic(),'sequence':seq,'read_call_s':.001})
 if sys.stdin.buffer.read(1)!=b'\\x01':break
time.sleep(30)
""")
    popen = subprocess.Popen
    monkeypatch.setattr("echotouch.sensors.uvc.verify_identity", lambda _: {})
    monkeypatch.setattr(
        "echotouch.sensors.uvc.subprocess.Popen",
        lambda *a, **k: popen([sys.executable, str(helper), str(k["pass_fds"][0])], **k),
    )
    source = UVC(config=UVCConfig(width=6, height=4))
    try:
        source.start()
        first, second = source.read(), source.read()
        assert np.all(first.image == 0) and np.all(second.image == 1)
        assert first.sequence == 0 and second.sequence == 1
        assert not np.shares_memory(first.image, second.image)
    finally:
        source.close()
    assert source.shared is None and source.shared_file is None
