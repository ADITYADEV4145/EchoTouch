"""Explicit opt-in real RGB smoke only, no wearable GPIO/flash/actuation."""

import asyncio
import os
import platform
from pathlib import Path

import pytest

from echotouch.runtime.config import RuntimeConfig
from echotouch.runtime.coordinator import Coordinator


@pytest.mark.hardware
def test_real_coordinated_astra_rgb(tmp_path):
    if (
        os.getenv("ECHOTOUCH_TEST_RUNTIME") != "1"
        or os.getenv("ECHOTOUCH_TEST_CAMERA") != "1"
        or platform.system() != "Linux"
    ):
        pytest.skip("requires explicit runtime/camera opt-in and exact Astra on Linux")
    assert Path("/dev/v4l/by-id/usb-Astra_Pro_HD_Camera_Astra_Pro_HD_Camera-video-index0").exists()
    c = RuntimeConfig.load(Path("configs/phase10/live_rgb.json"))
    report = asyncio.run(Coordinator(c, tmp_path / "actual_rgb", activate=False).execute())
    assert report["success"] and report["frames"] > 0
    assert not report["counts"].get("native_acknowledged", 0)
    assert report["physical_output"] is False
    assert report["camera"]["depth_available"] is False
