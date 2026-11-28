import json
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from echotouch.live import DetectorDeadline, LatestObservations, LivePipeline
from echotouch.sensors.orbbec import AstraPro, Observation, Registration, Sample
from echotouch.sensors.recording import ObservationRecorder, replay
from echotouch.vision.contracts import CameraModel, Detection


def samples(now=10, sequence=0):
    rgb = Sample(np.zeros((48, 64, 3), np.uint8), now, sequence, now - 9)
    depth = Sample(np.full((48, 64), 1000, np.uint16), now + 0.001, sequence, now - 9, 0.001)
    return rgb, depth


class Backend:
    def __init__(self, sample):
        self.sample = sample
        self.closed = False

    def start(self):
        self.closed = False

    def read(self):
        return self.sample

    def close(self):
        self.closed = True


def calibration(**changes):
    camera = CameraModel(64, 48, 50, 50, 32, 24, "synthetic-unit-test-exact")
    values = dict(
        depth_camera=camera,
        rgb_camera=camera,
        rotation=np.eye(3),
        translation_m=np.zeros(3),
        evidence="synthetic fixture only; no hardware claim",
        device_binding="2bc5:0403+2bc5:0501",
        verified=True,
        timing_verified=True,
    )
    values.update(changes)
    return Registration(**values)


def test_units_invalid_masks_and_missing_streams():
    rgb, depth = samples()
    raw = depth.image.copy()
    raw[0, :3] = [0, 65535, 10000]
    mm = replace(depth, image=raw).depth_m()
    assert np.isnan(mm[0, 0]) and np.isnan(mm[0, 1]) and mm[0, 2] == 10
    assert replace(depth, units_m=0.0001).depth_m()[1, 1] == pytest.approx(0.1)
    camera = AstraPro(Backend(rgb), clock=lambda: 10.01)
    camera.start()
    obs = camera.read()
    assert obs.depth is None and obs.status == "rgb_only_depth_unavailable"
    camera.close()


@pytest.mark.parametrize("defect", ["stale", "sequence", "device_time", "host_time", "read_error"])
def test_disorder_disconnect_reconnect_epoch(defect):
    rgb, _ = samples()
    backend = Backend(rgb)
    camera = AstraPro(backend, clock=lambda: 10.01)
    camera.start()
    first = camera.read()
    if defect == "stale":
        backend.sample = replace(rgb, host_s=9, sequence=1)
    if defect == "sequence":
        backend.sample = replace(rgb, host_s=10.002, device_s=1.1)
    if defect == "device_time":
        backend.sample = replace(rgb, host_s=10.002, sequence=1)
    if defect == "host_time":
        backend.sample = replace(rgb, device_s=1.1, sequence=1)
    if defect == "read_error":

        def failed():
            raise ConnectionError("unplugged")

        backend.read = failed
    with pytest.raises((ValueError, ConnectionError)):
        camera.read()
    assert not camera.connected and backend.closed
    backend.read = lambda: rgb
    camera.start()
    assert camera.read().epoch > first.epoch
    camera.close()


def test_drops_host_pairing_never_proves_alignment():
    rgb, depth = samples()
    r, d = Backend(rgb), Backend(depth)
    camera = AstraPro(r, d, clock=lambda: 10.02)
    camera.start()
    obs = camera.read()
    assert obs.pairing == "host_arrival_close_exposure_unverified"
    with pytest.raises(ValueError, match="blocked"):
        calibration(verified=False).frame(obs)
    r.sample = replace(rgb, host_s=10.003, device_s=1.003, sequence=3)
    d.sample = replace(depth, host_s=10.004, device_s=1.004, sequence=3)
    assert camera.read().dropped == 4
    camera.close()


def test_registration_z_buffer_identity_and_extrinsics():
    rgb, depth = samples()
    obs = Observation(
        rgb, depth, 1, "rgb_depth_unregistered", "host_arrival_close_exposure_unverified", 0
    )
    assert np.allclose(calibration().frame(obs).depth_m, 1)
    moved = calibration(translation_m=np.array([0.02, 0, 0])).frame(obs).depth_m
    assert np.isnan(moved[:, 0]).all() and np.allclose(moved[:, 1:], 1)
    with pytest.raises(ValueError):
        calibration(rotation=np.ones((3, 3)))
    with pytest.raises(ValueError):
        calibration().frame(replace(obs, pairing="unavailable"))
    bad = replace(rgb, image=np.zeros((24, 32, 3), np.uint8))
    with pytest.raises(ValueError):
        calibration().frame(replace(obs, rgb=bad))


def test_recording_preserves_absence_and_hashes(tmp_path):
    rgb, _ = samples()
    obs = Observation(rgb, None, 1, "rgb_only_depth_unavailable", "unavailable", 0)
    recorder = ObservationRecorder(tmp_path / "recording", {"kind": "synthetic unit fixture"})
    recorder.append(obs)
    result = next(replay(recorder.root))
    assert result.depth is None and np.array_equal(result.rgb.image, rgb.image)
    with (recorder.root / "00000000.npz").open("ab") as stream:
        stream.write(b"corrupt")
    with pytest.raises(ValueError, match="hash"):
        next(replay(recorder.root))


def test_live_spatial_path_and_uncalibrated_path():
    rgb, depth = samples()
    obs = Observation(
        rgb, depth, 1, "rgb_depth_unregistered", "host_arrival_close_exposure_unverified", 0
    )
    detector = SimpleNamespace(detect=lambda image: (Detection((24, 16, 40, 32), "person", 0.9),))
    unregistered = LivePipeline(detector).process(obs)
    assert unregistered["detections"] and not unregistered["box_depth"]
    assert not unregistered["scene"]["objects"]
    registered = LivePipeline(detector, calibration()).process(obs)
    assert registered["scene"]["objects"]
    assert registered["guidance"]["state"] == "unavailable"
    assert all(registered["systems"][k]["transport"] for k in "ABC")
    json.dumps(registered, default=lambda v: v.value, allow_nan=False)


def test_depth_loss_clears_scene_history():
    rgb, depth = samples()
    obs = Observation(
        rgb, depth, 1, "rgb_depth_unregistered", "host_arrival_close_exposure_unverified", 0
    )
    detector = SimpleNamespace(detect=lambda image: (Detection((24, 16, 40, 32), "person", 0.9),))
    pipeline = LivePipeline(detector, calibration())
    pipeline.process(obs)
    lost = replace(obs, rgb=replace(rgb, host_s=10.1, sequence=1), depth=None)
    row = pipeline.process(lost)
    assert row["scene"]["sensor_ok"] is False
    assert not pipeline.runtime.perception.tracker.states


def test_registered_preview_without_detector_retains_depth_processing():
    rgb, depth = samples()
    obs = Observation(
        rgb, depth, 1, "rgb_depth_unregistered", "host_arrival_close_exposure_unverified", 0
    )
    row = LivePipeline(registration=calibration()).process(obs)
    assert row["distance_decisions"] == "available_camera_relative"
    assert row["scene"]["regions"] and not row["scene"]["objects"]
    assert row["depth_available"] and not row["physical_output"]


def test_bounded_latest_and_late_inference_discard():
    import time

    queue = LatestObservations()
    for i in range(100):
        queue.put(i)
    assert queue.latest() == 99 and queue.dropped == 99 and queue.seen == 100
    calls = []

    def slow(rgb):
        calls.append(1)
        time.sleep(0.05)
        return ()

    detector = DetectorDeadline(SimpleNamespace(detect=slow), timeout_s=0.005)
    with pytest.raises(TimeoutError):
        detector.detect(None)
    with pytest.raises(RuntimeError):
        detector.detect(None)
    assert len(calls) == 1
