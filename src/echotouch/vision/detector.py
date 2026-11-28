"""CPU YOLOX-Nano raw ONNX inference, explicit RGB/BGR and decode contract.

Algorithm reference: Megvii-BaseDetection/YOLOX (Apache-2.0), official ONNX demo.
This adapter is independently implemented; it does not imply Qualcomm support.
"""

import hashlib
import math
from pathlib import Path
from time import perf_counter_ns

import numpy as np

from echotouch.vision.contracts import Detection

COCO = tuple(
    (
        "person,bicycle,car,motorcycle,airplane,bus,train,truck,boat,traffic light,fire hydrant,"
        "stop sign,parking meter,bench,bird,cat,dog,horse,sheep,cow,elephant,bear,zebra,giraffe,"
        "backpack,umbrella,handbag,tie,suitcase,frisbee,skis,snowboard,"
        "sports ball,kite,baseball bat,"
        "baseball glove,skateboard,surfboard,tennis racket,bottle,wine glass,cup,fork,knife,spoon,"
        "bowl,banana,apple,sandwich,orange,broccoli,carrot,hot dog,pizza,donut,cake,chair,couch,"
        "potted plant,bed,dining table,toilet,tv,laptop,mouse,remote,keyboard,cell phone,microwave,"
        "oven,toaster,sink,refrigerator,book,clock,vase,scissors,teddy bear,hair drier,toothbrush"
    ).split(",")
)


def preprocess(rgb: np.ndarray, side: int = 416) -> tuple[np.ndarray, float]:
    import cv2

    if rgb.dtype != np.uint8 or rgb.ndim != 3 or rgb.shape[2] != 3 or min(rgb.shape[:2]) < 1:
        raise ValueError("detector requires nonempty RGB uint8 HxWx3")
    ratio = min(side / rgb.shape[0], side / rgb.shape[1])
    height, width = int(rgb.shape[0] * ratio), int(rgb.shape[1] * ratio)
    if min(height, width) < 1:
        raise ValueError("image aspect ratio cannot be resized to model input")
    padded = np.full((side, side, 3), 114, np.uint8)
    padded[:height, :width] = cv2.resize(
        rgb[..., ::-1], (width, height), interpolation=cv2.INTER_LINEAR
    )
    return np.ascontiguousarray(padded.transpose(2, 0, 1)[None], dtype=np.float32), ratio


def decode(
    raw: np.ndarray, shape: tuple[int, int], ratio: float, threshold: float = 0.3, nms: float = 0.45
) -> tuple[Detection, ...]:
    if not (math.isfinite(ratio) and ratio > 0 and 0 < threshold <= 1 and 0 < nms < 1):
        raise ValueError("invalid decode settings")
    if raw.shape != (1, 3549, 85) or not np.isfinite(raw).all():
        raise ValueError("requires finite raw YOLOX-Nano 416 output [1,3549,85]")
    values = raw[0].astype(np.float64, copy=True)
    if np.any((values[:, 4:] < 0) | (values[:, 4:] > 1)):
        raise ValueError("YOLOX object/class scores must already be probabilities")
    grids, scales = [], []
    for stride in (8, 16, 32):
        x, y = np.meshgrid(np.arange(416 // stride), np.arange(416 // stride))
        grids.append(np.stack((x, y), axis=-1).reshape(-1, 2))
        scales.extend([stride] * x.size)
    stride = np.array(scales)[:, None]
    values[:, :2] = (values[:, :2] + np.concatenate(grids)) * stride
    # Reject impossible exponentials rather than silently overflowing/actuating.
    if np.any(np.abs(values[:, 2:4]) > 30):
        raise ValueError("invalid raw box exponent")
    values[:, 2:4] = np.exp(values[:, 2:4]) * stride
    scores = values[:, 4:5] * values[:, 5:]
    classes = scores.argmax(axis=1)
    confidence = scores[np.arange(len(scores)), classes]
    indices = np.flatnonzero(confidence >= threshold)
    if len(indices) > 1000:
        raise ValueError("detector candidate overload")
    boxes = (
        np.concatenate(
            (values[:, :2] - values[:, 2:4] / 2, values[:, :2] + values[:, 2:4] / 2), axis=1
        )
        / ratio
    )
    # Class-agnostic NMS with +1 area convention used by the upstream demo.
    order = sorted(indices, key=lambda i: (-confidence[i], int(i)))
    keep = []
    while order:
        index = order.pop(0)
        keep.append(index)
        if not order:
            break
        other = np.array(order)
        wh = np.maximum(
            0,
            np.minimum(boxes[index, 2:], boxes[other, 2:])
            - np.maximum(boxes[index, :2], boxes[other, :2])
            + 1,
        )
        intersection = wh.prod(axis=1)
        area = (boxes[:, 2:] - boxes[:, :2] + 1).prod(axis=1)
        overlap = intersection / (area[index] + area[other] - intersection)
        order = [i for i, overlap_i in zip(order, overlap, strict=True) if overlap_i <= nms]
    detections = []
    height, width = shape
    for i in keep:
        box = np.clip(boxes[i], [0, 0, 0, 0], [width, height, width, height])
        if box[2] > box[0] and box[3] > box[1]:
            detections.append(
                Detection(tuple(map(float, box)), COCO[classes[i]], float(confidence[i]))
            )
    if len(detections) > 128:
        raise ValueError("detector output exceeds downstream capacity")
    return tuple(detections)


class YoloXNano:
    def __init__(
        self,
        path: Path,
        sha256: str,
        threshold: float = 0.3,
        *,
        provider="CPUExecutionProvider",
        allow_cpu_fallback=False,
        threads=1,
    ) -> None:
        import onnxruntime as ort

        start = perf_counter_ns()
        ort.disable_telemetry_events()
        if path.stat().st_size > 64 * 1024 * 1024:
            raise ValueError("model exceeds 64MiB deployment budget")
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha256:
            raise ValueError("model SHA256 mismatch")
        if not 0 < threshold <= 1:
            raise ValueError("invalid detector threshold")
        if type(threads) is not int or not 1 <= threads <= 8:
            raise ValueError("inference threads must be 1..8")
        available = ort.get_available_providers()
        selected, fallback = provider, None
        if provider not in available:
            if not allow_cpu_fallback or "CPUExecutionProvider" not in available:
                raise RuntimeError(f"provider {provider} unavailable; installed={available}")
            selected, fallback = "CPUExecutionProvider", f"{provider} unavailable"
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        if selected != "CPUExecutionProvider" and not allow_cpu_fallback:
            options.add_session_config_entry("session.disable_cpu_ep_fallback", "1")
        try:
            self.session = ort.InferenceSession(
                str(path), sess_options=options, providers=[selected]
            )
            if selected not in self.session.get_providers():
                raise RuntimeError("requested provider missing from initialized session")
        except Exception as exc:
            if selected == "CPUExecutionProvider" or not allow_cpu_fallback:
                raise
            fallback = f"{selected} initialization failed: {type(exc).__name__}"
            cpu_options = ort.SessionOptions()
            cpu_options.intra_op_num_threads = threads
            cpu_options.inter_op_num_threads = 1
            self.session = ort.InferenceSession(
                str(path), sess_options=cpu_options, providers=["CPUExecutionProvider"]
            )
            selected = "CPUExecutionProvider"
        self.session.disable_fallback()
        inputs = self.session.get_inputs()
        outputs = self.session.get_outputs()
        if (
            len(inputs) != 1
            or inputs[0].shape != [1, 3, 416, 416]
            or inputs[0].type != "tensor(float)"
        ):
            raise ValueError("unsupported model input contract")
        if (
            len(outputs) != 1
            or outputs[0].shape != [1, 3549, 85]
            or outputs[0].type != "tensor(float)"
        ):
            raise ValueError("unsupported model output contract")
        self.input_name = inputs[0].name
        self.threshold = threshold
        self.provenance = {
            "model_sha256": sha256,
            "model_bytes": path.stat().st_size,
            "runtime": ort.__version__,
            "providers": self.session.get_providers(),
            "input": "RGB→BGR, bilinear top-left letterbox114, float32 0..255 CHW",
            "decode": "raw strides8/16/32, objectness*class, class-agnostic NMS0.45",
            "score_threshold": threshold,
            "threads": threads,
            "available_providers": available,
            "requested_provider": provider,
            "selected_provider": selected,
            "fallback_reason": fallback,
            "acceleration_verified": False,
            "provider_scope": "session providers; hardware node placement not measured",
            "load_ms": (perf_counter_ns() - start) / 1e6,
        }

    def detect(self, rgb: np.ndarray) -> tuple[Detection, ...]:
        tensor, ratio = preprocess(rgb)
        raw = self.session.run(None, {self.input_name: tensor})[0]
        return decode(raw, rgb.shape[:2], ratio, self.threshold)
