"""Opt-in tests only. No hardware success follows from default CI skips."""

import os
import platform
import time

import pytest

from echotouch.sensors.stream import RGBStream
from echotouch.sensors.uvc import ASTRA_RGB, UVC, verify_identity

pytestmark = [
    pytest.mark.hardware,
    pytest.mark.skipif(
        os.environ.get("ECHOTOUCH_TEST_CAMERA") != "1" or platform.system() != "Linux",
        reason="requires explicit ECHOTOUCH_TEST_CAMERA=1 and exact Astra UVC on Linux",
    ),
]


def test_real_astra_identity_stream_and_release():
    identity = verify_identity(ASTRA_RGB)
    assert identity["usb_vid"] == "2bc5" and identity["usb_pid"] == "0501"
    source = UVC()
    try:
        source.start()
        frames = [source.read() for _ in range(10)]
        assert all(f.image.shape == (480, 640, 3) and f.units_m is None for f in frames)
        assert all(b.host_s > a.host_s for a, b in zip(frames, frames[1:], strict=False))
    finally:
        source.close()
    assert source.process is None


def test_real_latest_stream_rgb_only():
    stream = RGBStream(UVC, duration_s=5)
    stream.start()
    observed = 0
    end = time.monotonic() + 4
    try:
        while time.monotonic() < end and observed < 10:
            try:
                obs, _ = stream.read(0.1)
            except TimeoutError:
                continue
            assert obs.depth is None and obs.status == "rgb_only_depth_unavailable"
            observed += 1
        assert observed == 10
        assert stream.snapshot()["physical_output"] is False
    finally:
        stream.close()
