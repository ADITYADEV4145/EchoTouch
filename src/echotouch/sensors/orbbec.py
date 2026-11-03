"""Exact legacy Astra Pro acquisition. RGB and depth remain separate until calibrated."""

import ctypes
import json
import math
import select
import struct
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from echotouch.input import Frame
from echotouch.vision.contracts import CameraModel


@dataclass(frozen=True)
class Sample:
    image: np.ndarray
    host_s: float
    sequence: int
    device_s: float | None
    units_m: float | None = None
    clock_domain: str = "unspecified"

    def __post_init__(self):
        if (
            not math.isfinite(self.host_s)
            or self.host_s < 0
            or type(self.sequence) is not int
            or self.sequence < 0
            or (
                self.device_s is not None
                and (not math.isfinite(self.device_s) or self.device_s < 0)
            )
        ):
            raise ValueError("invalid capture timestamp/sequence")
        if self.units_m is not None and self.units_m not in (0.001, 0.0001, 1.0):
            raise ValueError("unsupported OpenNI depth units")
        if self.units_m is None:
            if self.image.dtype != np.uint8 or self.image.ndim != 3 or self.image.shape[2] != 3:
                raise ValueError("RGB requires HxWx3 uint8")
        elif self.units_m == 1.0:
            if self.image.ndim != 2 or not np.issubdtype(self.image.dtype, np.floating):
                raise ValueError("normalized recorded depth must be floating-point meters")
        elif self.image.dtype != np.uint16 or self.image.ndim != 2:
            raise ValueError("depth requires HxW uint16")

    def depth_m(self):
        if self.units_m is None:
            raise ValueError("not a depth sample")
        if self.units_m == 1.0:
            result = self.image.astype(np.float32, copy=True)
            result[~np.isfinite(result) | (result <= 0)] = np.nan
            return result
        result = self.image.astype(np.float32) * self.units_m
        result[(self.image == 0) | (self.image == 65535)] = np.nan
        return result


def read_exact(stream, count, timeout_s=2):
    result = bytearray()
    deadline = time.monotonic() + timeout_s
    while len(result) < count:
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([stream], [], [], remaining)[0]:
            raise TimeoutError("Astra RGB read deadline")
        chunk = __import__("os").read(stream.fileno(), min(count - len(result), 1048576))
        if not chunk:
            raise ConnectionError("Astra RGB helper disconnected")
        result.extend(chunk)
    return bytes(result)


class NativeRGB:
    """macOS helper; exact-name camera selection. Bounded pipe and one frame in memory."""

    def __init__(self, executable: Path, duration_s=60):
        self.executable, self.duration = executable, duration_s
        self.process = None
        self.diagnostics = None

    def start(self):
        if self.process is not None:
            raise RuntimeError("RGB already started")
        self.diagnostics = tempfile.TemporaryFile()
        self.process = subprocess.Popen(
            [str(self.executable.resolve()), str(self.duration)],
            stdout=subprocess.PIPE,
            stderr=self.diagnostics,
            bufsize=0,
        )

    def read(self):
        if self.process is None:
            raise ConnectionError("RGB not started")
        try:
            length = struct.unpack(">I", read_exact(self.process.stdout, 4))[0]
        except (ConnectionError, TimeoutError) as exc:
            if self.diagnostics:
                self.diagnostics.seek(0, 2)
                self.diagnostics.seek(max(0, self.diagnostics.tell() - 2048))
                detail = self.diagnostics.read().decode(errors="replace")
                raise type(exc)(f"{exc}: {detail}") from exc
            raise
        if not 1 <= length <= 4096:
            raise ValueError("RGB header length")
        metadata = json.loads(read_exact(self.process.stdout, length))
        w, h = metadata["width"], metadata["height"]
        if (
            type(w) is not int
            or type(h) is not int
            or not 1 <= w <= 4096
            or not 1 <= h <= 2160
            or metadata["layout"] != "BGRA8"
            or metadata["device"] != "Astra Pro HD Camera"
            or metadata["bytes"] != w * h * 4
        ):
            raise ValueError("RGB helper contract mismatch")
        raw = np.frombuffer(read_exact(self.process.stdout, w * h * 4), np.uint8).reshape(h, w, 4)
        rgb = raw[..., [2, 1, 0]].copy()
        return Sample(
            rgb,
            float(metadata["host_s"]),
            metadata["sequence"],
            float(metadata["presentation_s"]),
            clock_domain="avfoundation_presentation",
        )

    def close(self):
        if self.process:
            self.process.terminate()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=2)
            self.process.stdout.close()
            self.process = None
        if self.diagnostics:
            self.diagnostics.close()
            self.diagnostics = None


class UVC:
    """Linux RGB must use an explicitly provisioned /dev/v4l/by-id Astra path."""

    def __init__(self, path):
        if not str(path).startswith("/dev/v4l/by-id/") or "astra" not in str(path).lower():
            raise ValueError("explicit Astra by-id UVC path required")
        self.path, self.capture, self.sequence = str(path), None, 0

    def start(self):
        import cv2

        self.capture = cv2.VideoCapture(self.path, cv2.CAP_V4L2)
        if not self.capture.isOpened():
            self.close()
            raise ConnectionError("Astra UVC open failed")

    def read(self):
        import cv2

        ok, bgr = self.capture.read()
        if not ok:
            raise ConnectionError("Astra UVC read failed")
        value = Sample(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), time.monotonic(), self.sequence, None)
        self.sequence += 1
        return value

    def close(self):
        if self.capture is not None:
            self.capture.release()
        self.capture = None


class OpenNIDepth:
    """Vendor C++ bridge; library and vendor plugins must match actual target ABI."""

    def __init__(self, library: Path, uri=""):
        self.lib = ctypes.CDLL(str(library.resolve()))
        self.lib.et_astra_open.argtypes = [ctypes.c_char_p]
        self.lib.et_astra_open.restype = ctypes.c_void_p
        self.lib.et_astra_error.restype = ctypes.c_char_p
        self.lib.et_astra_info.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
        self.lib.et_astra_read.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.POINTER(ctypes.c_uint64),
            ctypes.POINTER(ctypes.c_int),
        ]
        self.lib.et_astra_close.argtypes = [ctypes.c_void_p]
        self.uri, self.handle, self.metadata = uri, None, None

    def start(self):
        self.handle = self.lib.et_astra_open(self.uri.encode())
        if not self.handle:
            error = self.lib.et_astra_error()
            raise ConnectionError(
                "Exact Astra Pro depth open failed: "
                + (error or b"not uniquely available").decode(errors="replace")
            )
        buffer = ctypes.create_string_buffer(2048)
        length = self.lib.et_astra_info(self.handle, buffer, len(buffer))
        if not 0 < length < len(buffer):
            self.close()
            raise ValueError("OpenNI metadata overflow")
        self.metadata = json.loads(buffer.value)
        if (
            self.metadata["usb_vid"] != 0x2BC5
            or self.metadata["usb_pid"] != 0x0403
            or self.metadata["pixel_format"] not in (100, 101)
            or self.metadata["width"] != 640
            or self.metadata["height"] != 480
        ):
            self.close()
            raise ValueError("wrong camera or depth format")

    def read(self):
        if not self.handle:
            raise ConnectionError("OpenNI not started")
        raw = np.empty((self.metadata["height"], self.metadata["width"]), np.uint16)
        stamp, sequence = ctypes.c_uint64(), ctypes.c_int()
        result = self.lib.et_astra_read(
            self.handle, raw.ctypes.data, raw.size, ctypes.byref(stamp), ctypes.byref(sequence)
        )
        if result == 1:
            raise TimeoutError("OpenNI depth timeout (100 ms)")
        if result:
            raise ConnectionError(f"OpenNI read failed: {result}")
        return Sample(
            raw,
            time.monotonic(),
            sequence.value,
            stamp.value / 1e6,
            0.001 if self.metadata["pixel_format"] == 100 else 0.0001,
            clock_domain="openni_device_microseconds",
        )

    def close(self):
        if self.handle:
            self.lib.et_astra_close(self.handle)
        self.handle = None


@dataclass(frozen=True)
class Observation:
    rgb: Sample | None
    depth: Sample | None
    epoch: int
    status: str
    pairing: str
    dropped: int


class AstraPro:
    """Injectable source boundary. Never synthesizes a missing image or depth value.

    Sequential independent streams are paired by HOST arrival only, not exposure
    synchronization. Registered fusion additionally requires external time/calibration
    evidence. Reconnect creates a new epoch and resets timestamp/sequence history.
    """

    def __init__(self, rgb=None, depth=None, clock=time.monotonic):
        if rgb is None and depth is None:
            raise ValueError("at least one real/injected source required")
        self.rgb, self.depth, self.clock = rgb, depth, clock
        self.connected, self.epoch = False, 0
        self.previous, self.dropped = {}, 0

    def start(self):
        if self.connected:
            raise RuntimeError("close before reconnect")
        try:
            for backend in (self.rgb, self.depth):
                if backend is not None:
                    backend.start()
        except Exception:
            self.close()
            raise
        self.connected = True
        self.epoch += 1
        self.previous = {}

    def read(self):
        if not self.connected:
            raise ConnectionError("Astra source disconnected")
        try:
            samples = {}
            for key, backend in [("rgb", self.rgb), ("depth", self.depth)]:
                if backend is None:
                    continue
                sample = backend.read()
                if not 0 <= self.clock() - sample.host_s <= 0.25:
                    raise ValueError(f"{key} stale/future host timestamp")
                prior = self.previous.get(key)
                if prior is not None:
                    if (
                        sample.sequence <= prior.sequence
                        or sample.host_s <= prior.host_s
                        or (
                            sample.device_s is not None
                            and prior.device_s is not None
                            and sample.device_s <= prior.device_s
                        )
                    ):
                        raise ValueError(f"{key} timestamp/sequence disorder; new session required")
                    self.dropped += sample.sequence - prior.sequence - 1
                self.previous[key] = sample
                samples[key] = sample
            rgb, depth = samples.get("rgb"), samples.get("depth")
            pairing = (
                "host_arrival_close_exposure_unverified"
                if rgb and depth and abs(rgb.host_s - depth.host_s) <= 0.02
                else "unavailable"
            )
            return Observation(
                rgb,
                depth,
                self.epoch,
                "rgb_depth_unregistered"
                if rgb and depth
                else ("rgb_only_depth_unavailable" if rgb else "depth_only_rgb_unavailable"),
                pairing,
                self.dropped,
            )
        except Exception:
            self.close()
            raise

    def close(self):
        self.connected = False
        for backend in (self.rgb, self.depth):
            if backend is not None:
                backend.close()


@dataclass(frozen=True)
class Registration:
    depth_camera: CameraModel
    rgb_camera: CameraModel
    rotation: np.ndarray
    translation_m: np.ndarray
    evidence: str
    device_binding: str
    verified: bool
    timing_verified: bool

    def __post_init__(self):
        r, t = np.asarray(self.rotation), np.asarray(self.translation_m)
        if (
            r.shape != (3, 3)
            or t.shape != (3,)
            or not np.isfinite(r).all()
            or not np.isfinite(t).all()
            or not np.allclose(r.T @ r, np.eye(3), atol=1e-5)
            or not np.isclose(np.linalg.det(r), 1, atol=1e-5)
            or not self.evidence
            or self.device_binding != "2bc5:0403+2bc5:0501"
            or type(self.verified) is not bool
            or type(self.timing_verified) is not bool
        ):
            raise ValueError("invalid calibration/evidence/device binding")

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text())
        if data.pop("schema_version") != 1 or data.pop("images_rectified") is not True:
            raise ValueError("requires rectified images and schema1")
        data["depth_camera"] = CameraModel(**data["depth_camera"])
        data["rgb_camera"] = CameraModel(**data["rgb_camera"])
        data["rotation"] = np.asarray(data["rotation"])
        data["translation_m"] = np.asarray(data["translation_m"])
        return cls(**data)

    def frame(self, observation):
        if not self.verified or not self.timing_verified:
            raise ValueError("spatial fusion blocked: calibration/exposure timing not verified")
        rgb, depth = observation.rgb, observation.depth
        if rgb is None or depth is None or observation.pairing == "unavailable":
            raise ValueError("RGB-depth correspondence unavailable")
        c, d = self.rgb_camera, self.depth_camera
        if rgb.image.shape != (c.height, c.width, 3) or depth.image.shape != (d.height, d.width):
            raise ValueError("calibration does not match active image sizes")
        z = depth.depth_m()
        v, u = np.indices(z.shape)
        valid = np.isfinite(z) & (z > 0)
        xyz = np.stack(
            ((u[valid] - d.cx) * z[valid] / d.fx, (v[valid] - d.cy) * z[valid] / d.fy, z[valid])
        )
        points = self.rotation @ xyz + self.translation_m[:, None]
        good = points[2] > 0
        points = points[:, good]
        x = np.rint(c.fx * points[0] / points[2] + c.cx).astype(int)
        y = np.rint(c.fy * points[1] / points[2] + c.cy).astype(int)
        inside = (x >= 0) & (x < c.width) & (y >= 0) & (y < c.height)
        output = np.full(c.height * c.width, np.inf, np.float32)
        np.minimum.at(output, y[inside] * c.width + x[inside], points[2, inside])
        output = output.reshape(c.height, c.width)
        output[~np.isfinite(output)] = np.nan
        return Frame(
            max(rgb.host_s, depth.host_s), rgb.image, output, np.isfinite(output).astype(np.float32)
        )
