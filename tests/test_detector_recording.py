"""Tensor contracts and synthetic PNGs, separate from actual recorded-data smoke."""

import hashlib
import json

import numpy as np
import pytest

from echotouch.vision.detector import decode, preprocess
from echotouch.vision.recording import PNGRecording, associate, checked_path, indexed


def test_preprocessing_rgb_bgr_padding_and_scale():
    pytest.importorskip("cv2")
    rgb = np.full((208, 416, 3), [10, 20, 30], np.uint8)
    tensor, ratio = preprocess(rgb)
    assert ratio == 1 and tensor.shape == (1, 3, 416, 416)
    assert tensor[0, :, 0, 0].tolist() == [30, 20, 10]
    assert tensor[0, :, -1, 0].tolist() == [114] * 3


def test_raw_decode_grid_class_score_nms_and_clip():
    raw = np.zeros((1, 3549, 85), np.float32)
    # Identical boxes from neighboring stride8 cells; class-agnostic NMS keeps score .9.
    raw[0, 0, :4] = (1, 1, np.log(2), np.log(2))
    raw[0, 1, :4] = (0, 1, np.log(2), np.log(2))
    raw[0, :2, 4] = 1
    raw[0, 0, 5] = 0.9
    raw[0, 1, 6] = 0.8
    detections = decode(raw, (32, 32), 1)
    assert len(detections) == 1 and detections[0].category == "person"
    assert detections[0].box_xyxy == pytest.approx((0, 0, 16, 16))
    assert detections[0].confidence == pytest.approx(0.9)


@pytest.mark.parametrize("change", ["shape", "nan", "probability", "exponent"])
def test_invalid_model_outputs_fail_explicitly(change):
    raw = np.zeros((1, 3549, 85), np.float32)
    if change == "shape":
        raw = raw[:, :-1]
    if change == "nan":
        raw[0, 0, 0] = np.nan
    if change == "probability":
        raw[0, 0, 4] = 2
    if change == "exponent":
        raw[0, 0, 2] = 50
    with pytest.raises(ValueError):
        decode(raw, (32, 32), 1)


def test_association_is_bounded_ordered_one_to_one():
    rgb = indexed("0 rgb/a.png\n0.01 rgb/b.png\n0.1 rgb/c.png")
    depth = indexed("0.005 depth/a.png\n0.105 depth/c.png")
    pairs = associate(rgb, depth)
    assert len(pairs) == 2
    assert len({p[3] for p in pairs}) == 2
    for text in ("0 ../escape", "nan rgb/a", "0 a\n0 b"):
        with pytest.raises(ValueError):
            indexed(text)
    with pytest.raises(ValueError):
        checked_path(__import__("pathlib").Path("/tmp"), "../etc/a")


def test_png_stream_units_missing_depth_and_integrity(tmp_path):
    image = pytest.importorskip("PIL.Image")
    image.fromarray(np.zeros((4, 8, 3), np.uint8)).save(tmp_path / "rgb.png")
    depth = np.full((4, 8), 5000, np.uint16)
    depth[0, 0] = 0
    image.fromarray(depth).save(tmp_path / "depth.png")
    row = {"timestamp_s": 100, "depth_timestamp_s": 100.01, "rgb": "rgb.png", "depth": "depth.png"}
    for kind in ("rgb", "depth"):
        row[kind + "_sha256"] = hashlib.sha256((tmp_path / row[kind]).read_bytes()).hexdigest()
    manifest = {
        "schema_version": 1,
        "registered": True,
        "depth_units_per_m": 5000,
        "camera": {
            "width": 8,
            "height": 4,
            "fx": 8,
            "fy": 8,
            "cx": 4,
            "cy": 2,
            "calibration_id": "fixture",
        },
        "frames": [row],
    }
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest))
    frame = next(iter(PNGRecording(path)))
    assert frame.timestamp_s == 0 and frame.depth_m[1, 1] == 1
    assert np.isnan(frame.depth_m[0, 0]) and frame.confidence[0, 0] == 0
    (tmp_path / "depth.png").write_bytes(b"bad")
    with pytest.raises(ValueError, match="SHA256"):
        next(iter(PNGRecording(path)))
