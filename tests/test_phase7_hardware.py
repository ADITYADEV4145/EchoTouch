"""Actual camera/model fault containment; requires explicit hardware opt-in."""

import os
import platform
import time
from pathlib import Path

import pytest

from echotouch.live import LivePipeline
from echotouch.sensors.stream import RGBStream
from echotouch.sensors.uvc import UVC
from echotouch.vision.backend import IsolatedDetector, ModelConfig

pytestmark = [
    pytest.mark.hardware,
    pytest.mark.skipif(
        os.environ.get("ECHOTOUCH_TEST_CAMERA") != "1"
        or platform.system() != "Linux"
        or not Path("data/phase3/yolox_nano.onnx").exists(),
        reason="requires explicit camera/model hardware opt-in on Linux",
    ),
]


def test_real_inference_worker_loss_preserves_camera_and_abstains():
    detector = IsolatedDetector(ModelConfig(inference_timeout_s=0.5))
    camera = RGBStream(UVC, duration_s=10)
    camera.start()
    pipe = LivePipeline(detector)
    try:
        end = time.monotonic() + 5
        while True:
            try:
                obs, _ = camera.read(0.2)
                break
            except TimeoutError:
                assert time.monotonic() < end
        row = pipe.process(obs)
        assert row["perception"]["status"] == "ok"
        before = camera.counters["valid_frames"]
        detector.process.kill()
        detector.process.join(1)
        time.sleep(0.1)
        obs, _ = camera.read(0.2)
        row = pipe.process(obs)
        assert row["perception"]["status"].startswith("inference_unavailable")
        assert camera.available() and camera.counters["valid_frames"] > before
        assert not row["perception"]["inference_available"]
        assert row["perception"]["sensor_available"]
        assert row["distance_decisions"] == "abstained" and not row["physical_output"]
    finally:
        detector.close()
        camera.close()
