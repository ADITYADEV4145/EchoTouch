"""Persistent, bounded inference isolation. No silent model or provider substitution."""

import hashlib
import math
import mmap
import multiprocessing as mp
import os
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from echotouch.edge.runtime import TimedDetector
from echotouch.jsonio import read_json
from echotouch.vision.contracts import Detection
from echotouch.vision.detector import YoloXNano


class DetectionBackend(Protocol):
    provenance: dict
    last_timings: dict

    def detect(self, rgb: np.ndarray) -> tuple[Detection, ...]: ...

    def close(self) -> None: ...


@dataclass(frozen=True)
class ModelConfig:
    model_id: str = "YOLOX-Nano-ONNX-release-0.1.1rc0"
    path: str = "data/phase3/yolox_nano.onnx"
    sha256: str = "c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d"
    provider: str = "CPUExecutionProvider"
    allow_cpu_fallback: bool = False
    threads: int = 1
    threshold: float = 0.3
    load_timeout_s: float = 15
    inference_timeout_s: float = 0.2

    def __post_init__(self):
        if (
            len(self.sha256) != 64
            or any(c not in "0123456789abcdef" for c in self.sha256)
            or not self.model_id
            or not self.provider
            or type(self.allow_cpu_fallback) is not bool
        ):
            raise ValueError("model identity/provider/checksum required")
        if type(self.threads) is not int or not 1 <= self.threads <= 8:
            raise ValueError("threads must be 1..8")
        for value, lower, upper in (
            (self.threshold, 0.01, 1),
            (self.load_timeout_s, 0.1, 60),
            (self.inference_timeout_s, 0.01, 2),
        ):
            if (
                type(value) not in (int, float)
                or not math.isfinite(value)
                or not lower <= value <= upper
            ):
                raise ValueError("invalid bounded model threshold/deadline")

    @classmethod
    def load(cls, path):
        values = read_json(path)
        schema = values.pop("schema", None)
        if type(schema) is not int or schema != 1:
            raise ValueError("model config schema1 required")
        return cls(**values)


def model_worker(connection, config, shared_name):
    storage = open(shared_name, "r+b")
    memory = mmap.mmap(storage.fileno(), 0)
    try:
        model = YoloXNano(
            Path(config.path),
            config.sha256,
            config.threshold,
            provider=config.provider,
            allow_cpu_fallback=config.allow_cpu_fallback,
            threads=config.threads,
        )
        timed = TimedDetector(model)
        start = time.perf_counter_ns()
        timed.detect(np.zeros((416, 416, 3), np.uint8))
        provenance = dict(
            model.provenance,
            model_id=config.model_id,
            warmup_ms=(time.perf_counter_ns() - start) / 1e6,
            warmup_scope="discarded synthetic initialization; not measured scene",
        )
        connection.send({"ready": provenance})
        while True:
            shape = connection.recv()
            if shape is None:
                break
            rgb = np.ndarray(shape, dtype=np.uint8, buffer=memory)
            rgb.setflags(write=False)
            result = timed.detect(rgb)
            connection.send({"detections": result, "timings": timed.last_timings})
    except EOFError:
        pass
    except Exception as exc:
        try:
            connection.send({"error": f"{type(exc).__name__}: {exc}"})
        except (BrokenPipeError, OSError):
            pass
    finally:
        connection.close()
        memory.close()
        storage.close()


class IsolatedDetector:
    """One synchronous request in flight, no inference backlog; kill owned worker on fault."""

    def __init__(self, config, *, worker=model_worker):
        self.config = config
        self.provenance, self.last_timings = {}, {}
        self.failed = None
        context = mp.get_context("spawn")
        self.connection, child = context.Pipe()
        if hasattr(os, "memfd_create"):
            self.storage = os.fdopen(os.memfd_create("echotouch-inference"), "w+b")
            shared_name = f"/proc/{os.getpid()}/fd/{self.storage.fileno()}"
        else:
            self.storage = tempfile.NamedTemporaryFile(prefix="echotouch-inference-")
            shared_name = self.storage.name
        self.storage.truncate(4096 * 2160 * 3)
        self.memory = mmap.mmap(self.storage.fileno(), 0)
        self.process = context.Process(
            target=worker, args=(child, config, shared_name), daemon=True
        )
        started = time.perf_counter_ns()
        try:
            self.process.start()
            child.close()
            self.provenance = self._receive(config.load_timeout_s)["ready"]
            self.provenance["worker_startup_ms"] = (time.perf_counter_ns() - started) / 1e6
        except Exception:
            child.close()
            self.close()
            raise

    def _receive(self, timeout):
        if not self.connection.poll(timeout):
            raise TimeoutError("inference worker deadline exceeded")
        value = self.connection.recv()
        if "error" in value:
            raise RuntimeError(value["error"])
        return value

    def detect(self, rgb):
        if self.failed:
            raise RuntimeError(self.failed)
        if (
            not isinstance(rgb, np.ndarray)
            or rgb.dtype != np.uint8
            or rgb.ndim != 3
            or rgb.shape[2] != 3
            or not 0 < rgb.size <= 4096 * 2160 * 3
        ):
            raise ValueError("bounded nonempty RGB uint8 input required")
        try:
            start = time.perf_counter_ns()
            np.ndarray(rgb.shape, dtype=np.uint8, buffer=self.memory)[:] = rgb
            self.connection.send(rgb.shape)
            result = self._receive(self.config.inference_timeout_s)
            detections = tuple(result["detections"])
            if len(detections) > 128 or any(not isinstance(d, Detection) for d in detections):
                raise ValueError("invalid backend detections")
            self.last_timings = dict(result["timings"])
            self.last_timings["inference_worker_roundtrip_ns"] = time.perf_counter_ns() - start
            return detections
        except Exception as exc:
            self.failed = f"{type(exc).__name__}: {exc}"
            self.close()
            raise

    def close(self):
        if self.process.is_alive():
            self.process.terminate()
            self.process.join(0.3)
            if self.process.is_alive():
                self.process.kill()
                self.process.join(1)
        self.connection.close()
        if self.memory is not None:
            self.memory.close()
            self.storage.close()
            self.memory = None


class ReplayDetector:
    """Explicit recorded model outputs, not inference or automatic ground truth."""

    def __init__(self, rows):
        self.rows = iter(rows)
        self.last_timings = {}
        self.provenance = {
            "model_id": "recorded-output",
            "selected_provider": "replay",
            "ground_truth": False,
        }
        self.sequence = -1
        self.expected = None

    def frame_context(self, frame_id, rgb):
        self.expected = (
            frame_id,
            tuple(rgb.shape),
            hashlib.sha256(np.ascontiguousarray(rgb)).hexdigest(),
        )

    def detect(self, rgb):
        row = next(self.rows)
        if self.expected != (row["frame_id"], tuple(row["image_shape"]), row["input_sha256"]):
            raise ValueError("recorded detections do not match input frame ID/shape/hash")
        if row["frame_id"] <= self.sequence:
            raise ValueError("recorded detection ordering")
        self.sequence = row["frame_id"]
        result = tuple(Detection(**v) for v in row["detections"])
        if len(result) > 128:
            raise ValueError("recorded output capacity")
        return result

    def close(self):
        pass
