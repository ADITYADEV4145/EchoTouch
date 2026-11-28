"""Diagnostic-only perception contracts; image fixtures are not user/hazard evidence."""

import hashlib
import json
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from echotouch.live import LivePipeline
from echotouch.sensors.orbbec import Observation, Sample
from echotouch.vision.backend import IsolatedDetector, ModelConfig, ReplayDetector
from echotouch.vision.contracts import Detection
from echotouch.vision.detector import YoloXNano
from echotouch.vision.rgb_motion import RGBMotion
from echotouch.vision.rgb_scene import RGBScene


def observation(sequence=0, stamp=1.0, image=None):
    return Observation(
        Sample(np.zeros((48, 64, 3), np.uint8) if image is None else image, stamp, sequence, None),
        None,
        1,
        "rgb_only_depth_unavailable",
        "unavailable",
        0,
        "recorded_rgb",
    )


def detections(x=10, confidence=0.9):
    return (Detection((x, 10, x + 20, 35), "person", confidence),)


def echo_worker(connection, config, shared_name):
    connection.send({"ready": {"selected_provider": "test"}})
    try:
        connection.recv()
        connection.send({"detections": detections(), "timings": {"inference_ns": 1}})
        connection.recv()
        time.sleep(30)
    except EOFError:
        pass


def failing_worker(connection, config, shared_name):
    connection.send({"error": "injected provider initialization failure"})


def hung_worker(connection, config, shared_name):
    connection.send({"ready": {}})
    # Deliberately never receive; the shared-memory request must not block on pixels.
    time.sleep(30)


@pytest.mark.parametrize("worker", [hung_worker, echo_worker])
def test_isolated_deadline_cleanup_and_no_large_blocking_send(worker):
    backend = IsolatedDetector(
        ModelConfig(load_timeout_s=5, inference_timeout_s=0.05), worker=worker
    )
    rgb = np.zeros((480, 640, 3), np.uint8)
    if worker is echo_worker:
        assert backend.detect(rgb) == detections()
    start = time.monotonic()
    with pytest.raises(TimeoutError):
        backend.detect(rgb)
    assert time.monotonic() - start < 2
    assert not backend.process.is_alive() and backend.memory is None
    with pytest.raises(RuntimeError):
        backend.detect(rgb)
    backend.close()


def test_provider_initialization_failure_releases_process():
    with pytest.raises(RuntimeError, match="initialization failure"):
        IsolatedDetector(ModelConfig(load_timeout_s=5), worker=failing_worker)


def test_model_checksum_and_configuration(tmp_path):
    path = tmp_path / "bad.onnx"
    path.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="SHA256"):
        YoloXNano(path, "0" * 64)
    for options in (
        {"threads": 0},
        {"inference_timeout_s": float("nan")},
        {"sha256": "unverified"},
        {"allow_cpu_fallback": "yes"},
    ):
        with pytest.raises(ValueError):
            ModelConfig(**options)
    assert ModelConfig.load(Path("configs/phase7/yolox_nano.json")).threads == 1


def test_provider_contracts_and_explicit_fallback(tmp_path, monkeypatch):
    import onnxruntime as ort

    path = tmp_path / "fake.onnx"
    path.write_bytes(b"fixture")
    sha = hashlib.sha256(path.read_bytes()).hexdigest()

    class Session:
        def __init__(self, path, sess_options=None, providers=None):
            self.providers = providers

        def get_providers(self):
            return self.providers

        def get_inputs(self):
            return [SimpleNamespace(name="x", shape=[1, 3, 416, 416], type="tensor(float)")]

        def get_outputs(self):
            return [SimpleNamespace(shape=[1, 3549, 85], type="tensor(float)")]

        def disable_fallback(self):
            pass

    monkeypatch.setattr(ort, "get_available_providers", lambda: ["CPUExecutionProvider"])
    monkeypatch.setattr(ort, "InferenceSession", Session)
    with pytest.raises(RuntimeError, match="unavailable"):
        YoloXNano(path, sha, provider="QNNExecutionProvider")
    model = YoloXNano(path, sha, provider="QNNExecutionProvider", allow_cpu_fallback=True)
    assert model.provenance["selected_provider"] == "CPUExecutionProvider"
    assert model.provenance["fallback_reason"] and not model.provenance["acceleration_verified"]
    monkeypatch.setattr(
        Session,
        "get_outputs",
        lambda self: [SimpleNamespace(shape=[1, 3549, 85], type="tensor(int8)")],
    )
    with pytest.raises(ValueError, match="output contract"):
        YoloXNano(path, sha)


def test_tracking_reappearance_exit_bounded_history_and_no_metric_fields():
    scene = RGBScene()
    rows = []
    for i in range(40):
        rows.append(scene.update(observation(i, 1 + i * 0.05), detections(), {}))
    track = rows[-1]["tracks"][0]
    key = track["track_id"]
    assert track["confirmed"] and track["hits"] == 40 and len(track["trajectory"]) == 32
    row = scene.update(observation(40, 3.0), (), {})
    assert row["tracks"][0]["missed_frames"] == 1 and not row["tracks"][0]["visible"]
    row = scene.update(observation(41, 3.05), detections(), {})
    assert row["tracks"][0]["track_id"] == key and row["events"][0]["kind"] == "reappearance"
    assert row["tracks"][0]["relative_image_velocity_px_s"] is None
    row = scene.update(observation(42, 4), (), {})
    assert not row["tracks"] and row["events"][0]["kind"] == "exit" and not scene.history
    assert all(track[k] is None for k in ["distance_m", "velocity_m_s", "ttc_s"])
    json.dumps(rows, allow_nan=False)


def test_ambiguous_association_and_low_confidence_not_confirmed():
    scene = RGBScene()
    row = scene.update(observation(), detections(confidence=0.31), {})
    assert not row["tracks"][0]["confirmed"]
    row = scene.update(observation(1, 1.1), detections() + detections(), {})
    assert all(t["association_uncertainty_heuristic"] == 1 for t in row["tracks"] if t["visible"])
    assert not any(t["confirmed"] for t in row["tracks"])


@pytest.mark.parametrize("condition", ["blank", "dark", "glare", "blur", "empty"])
def test_image_degradation_abstains_and_never_produces_metric_scene(condition):
    import cv2

    image = np.random.default_rng(4).integers(0, 256, (48, 64, 3), dtype=np.uint8)
    if condition in ("blank", "empty"):
        image[:] = 0
    if condition == "dark":
        image[:] = 1
    if condition == "glare":
        image[:] = 255
    if condition == "blur":
        image = cv2.GaussianBlur(image, (31, 31), 10)

    class Detector:
        def detect(self, rgb):
            return ()

    pipeline = LivePipeline(Detector())
    for i in range(2):
        row = pipeline.process(observation(i, 1 + i * 0.1, image))
    assert row["perception"]["schema"] == "echotouch.rgb.v1"
    assert not row["scene"]["objects"] and row["distance_decisions"] == "abstained"
    assert not row["physical_output"] and not row["perception"]["depth_available"]


def test_model_failure_does_not_stop_subsequent_sensor_observations():
    class Broken:
        last_timings = {"inference_ns": 123}

        def detect(self, rgb):
            raise MemoryError("injected memory pressure")

    pipe = LivePipeline(Broken())
    for i in range(3):
        row = pipe.process(observation(i, 1 + i * 0.1))
        assert row["perception"]["sensor_available"]
        assert "inference_ns" not in row["timing_ns"]
        assert not row["perception"]["inference_available"]
        assert "MemoryError" in row["perception"]["status"]
        assert row["guidance"]["state"] == "unavailable" and not row["physical_output"]


def test_background_translation_and_texture_abstention():
    import cv2

    motion = RGBMotion()
    rng = np.random.default_rng(8)
    image = rng.integers(0, 256, (120, 160, 3), dtype=np.uint8)
    moved = cv2.warpAffine(image, np.float32([[1, 0, 3], [0, 1, 2]]), (160, 120))
    assert motion.update(image, 1).status == "initializing"
    estimate = motion.update(moved, 1.1)
    assert estimate.shift_px == pytest.approx((3, 2), abs=0.3)
    assert not estimate.metric_motion_available
    assert RGBMotion().update(np.zeros_like(image), 1).shift_px is None
    assert motion.update(moved, 2).status == "gap_or_shape_change"


def test_recorded_outputs_require_input_hash_alignment_and_are_not_ground_truth():
    obs = observation()
    scene = RGBScene()
    row = scene.update(obs, detections(), {})
    backend = ReplayDetector([row])
    backend.frame_context(0, obs.rgb.image)
    assert backend.detect(obs.rgb.image) == detections()
    assert backend.provenance["ground_truth"] is False
    backend = ReplayDetector([row])
    backend.frame_context(0, np.ones_like(obs.rgb.image))
    with pytest.raises(ValueError, match="match input"):
        backend.detect(obs.rgb.image)


def test_schema_refuses_metric_state():
    from echotouch.vision.rgb_motion import ImageMotion
    from echotouch.vision.rgb_scene import RGBObservation

    with pytest.raises(ValueError):
        RGBObservation(
            "echotouch.rgb.v1",
            0,
            1,
            "host_receive",
            2,
            "fixture",
            {},
            "test",
            "ok",
            (),
            (),
            ImageMotion("unavailable"),
            (),
            True,
            depth_available=True,
        )


def test_motion_exception_and_repeated_low_confidence_are_explicit(monkeypatch):
    scene = RGBScene()
    for i in range(5):
        row = scene.update(observation(i, 1 + i * 0.1), detections(confidence=0.31), {})
    assert not any(t["confirmed"] for t in row["tracks"])
    monkeypatch.setattr(
        RGBMotion, "update", lambda *a: (_ for _ in ()).throw(ValueError("flow error"))
    )
    row = LivePipeline().process(observation())
    assert row["perception"]["status"].startswith("rgb_analysis_unavailable")
    assert not row["perception"]["tracks"] and not row["physical_output"]


def test_fast_pan_abstention_and_bounded_repeated_tracks():
    import cv2

    image = np.random.default_rng(12).integers(0, 256, (120, 160, 3), dtype=np.uint8)
    motion = RGBMotion()
    motion.update(image, 1)
    moved = cv2.warpAffine(image, np.float32([[1, 0, 65], [0, 1, 0]]), (160, 120))
    result = motion.update(moved, 1.1)
    assert result.shift_px is None  # unsupported flow or explicit fast-pan abstention
    scene = RGBScene()
    for i in range(10):
        scene.update(observation(i, 1 + i * 0.1), detections(i * 2), {})
    assert len(scene.tracker.states) <= 128 and len(scene.history) <= 128


def test_runtime_summary_does_not_report_failed_inference_as_success(tmp_path, monkeypatch):
    from echotouch import run as entry
    from echotouch.sensors.recording import ObservationRecorder

    recorder = ObservationRecorder(tmp_path / "recording", {})
    recorder.append(observation())

    class Backend:
        provenance = {"selected_provider": "test"}

        def detect(self, rgb):
            raise RuntimeError("injected inference failure")

        def close(self):
            pass

    monkeypatch.setattr(entry, "IsolatedDetector", lambda config: Backend())
    args = SimpleNamespace(
        output=tmp_path / "run",
        duration=1,
        mode="offline-virtual",
        observation_recording=recorder.root,
        no_dashboard=True,
        model=Path("unused"),
    )
    result = entry.run(args)
    assert result["frames"] == 1 and result["perception_success"] is False
    assert result["perception_status"].startswith("inference_unavailable")
