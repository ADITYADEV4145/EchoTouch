"""Optional genuine-model/recording smoke. No downloads happen during pytest."""

import json
import shutil
from pathlib import Path

import pytest

from echotouch.spatial_runtime import SpatialRuntime
from echotouch.vision.detector import YoloXNano
from echotouch.vision.recording import PNGRecording

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/phase3"


@pytest.mark.skipif(
    not (DATA / "tum-fr1-xyz-smoke-v1/manifest.json").exists()
    or not (DATA / "yolox_nano.onnx").exists(),
    reason="optional licensed local recording/model not acquired",
)
def test_real_png_frames_actual_pretrained_cpu_inference_scene_and_motors():
    pytest.importorskip("onnxruntime")
    pytest.importorskip("cv2")
    recording = PNGRecording(DATA / "tum-fr1-xyz-smoke-v1/manifest.json")
    detector = YoloXNano(
        DATA / "yolox_nano.onnx", "c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d"
    )
    runtime = SpatialRuntime(recording.camera)
    frame = next(iter(recording))
    detections = detector.detect(frame.rgb)
    assert detections  # Processing smoke, not correctness of predicted classes/boxes.
    row = runtime.step(frame, detections, source_ok=True)
    assert row["scene"]["objects"]
    assert row["guidance"]["state"] == "unavailable"
    assert all(any(s["motors"]) for s in row["systems"].values())


@pytest.mark.skipif(
    not (DATA / "tum-fr1-xyz-smoke-v1/manifest.json").exists()
    or not (DATA / "yolox_nano.onnx").exists(),
    reason="optional local assets not acquired",
)
def test_recording_integrity_failure_is_reported_without_success_claim(tmp_path):
    pytest.importorskip("onnxruntime")
    from phase3.demo import run

    root = DATA / "tum-fr1-xyz-smoke-v1"
    manifest = json.loads((root / "manifest.json").read_text())
    manifest["frames"] = manifest["frames"][:2]
    manifest["fault_injection"] = "second RGB checksum deliberately corrupted; software test"
    for row in manifest["frames"]:
        for kind in ("rgb", "depth"):
            destination = tmp_path / row[kind]
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / row[kind], destination)
    manifest["frames"][1]["rgb_sha256"] = "0" * 64
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest))
    output = tmp_path / "output"
    with pytest.raises(ValueError, match="SHA256"):
        run(
            path,
            DATA / "yolox_nano.onnx",
            "c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d",
            output,
        )
    failure = json.loads((output / "FAILED.json").read_text())
    assert failure["completed_frames"] == 1
    assert failure["fault"]["state"] == "unavailable"
    assert not (output / "summary.json").exists()
    assert (output / "partial_trace.jsonl").exists()
