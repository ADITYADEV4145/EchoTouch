"""Strict Astra UVC sessions. A disposable subprocess bounds driver open/read stalls."""

import json
import math
import mmap
import os
import platform
import select
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

ASTRA_RGB = "/dev/v4l/by-id/usb-Astra_Pro_HD_Camera_Astra_Pro_HD_Camera-video-index0"


class DeviceIdentityError(ValueError):
    """Do not retry an unapproved device or identity mismatch."""


@dataclass(frozen=True)
class UVCConfig:
    device: str = ASTRA_RGB
    width: int = 640
    height: int = 480
    fps: float = 30.0
    backend: str = "v4l2"
    open_timeout_s: float = 4.0
    read_timeout_s: float = 1.0

    def __post_init__(self):
        if self.device != ASTRA_RGB:
            raise DeviceIdentityError(
                "only the provisioned Astra RGB video-index0 by-id path is allowed"
            )
        if (
            type(self.width) is not int
            or type(self.height) is not int
            or not 1 <= self.width <= 4096
            or not 1 <= self.height <= 2160
        ):
            raise ValueError("invalid capture dimensions")
        if not math.isfinite(self.fps) or not 1 <= self.fps <= 120:
            raise ValueError("FPS must be 1..120")
        if self.backend not in ("v4l2", "any"):
            raise ValueError("backend must explicitly be v4l2 or any")
        for value in (self.open_timeout_s, self.read_timeout_s):
            if not math.isfinite(value) or not 0.05 <= value <= 10:
                raise ValueError("capture timeout must be .05..10s")


def verify_identity(device, sys_root=Path("/sys"), require_linux=True):
    if device != ASTRA_RGB:
        raise DeviceIdentityError("unapproved camera path")
    if require_linux and platform.system() != "Linux":
        raise DeviceIdentityError("Linux UVC/sysfs identity verification required")
    node = Path(device)
    if not node.is_symlink():
        raise FileNotFoundError("Astra stable by-id symlink unavailable")
    resolved = node.resolve(strict=True)
    if resolved.parent != Path("/dev") or not resolved.name.startswith("video"):
        raise DeviceIdentityError("by-id target is not a video device")
    if not stat.S_ISCHR(resolved.stat().st_mode):
        raise DeviceIdentityError("video target is not a character device")
    sys_node = (sys_root / "class/video4linux" / resolved.name / "device").resolve(strict=True)
    usb = next(
        (
            p
            for p in (sys_node, *sys_node.parents)
            if (p / "idVendor").exists() and (p / "idProduct").exists()
        ),
        None,
    )
    if (
        usb is None
        or (usb / "idVendor").read_text().strip().lower() != "2bc5"
        or (usb / "idProduct").read_text().strip().lower() != "0501"
    ):
        raise DeviceIdentityError("camera USB identity must be 2bc5:0501, never depth 0403")
    index = (sys_root / "class/video4linux" / resolved.name / "index").read_text().strip()
    if index != "0":
        raise DeviceIdentityError("Astra RGB capture index0 required")
    return {
        "device": device,
        "resolved_node": str(resolved),
        "usb_vid": "2bc5",
        "usb_pid": "0501",
        "video_index": 0,
    }


class CVSession:
    """Runs in the worker for hardware, or under an injected capture factory in tests."""

    def __init__(
        self, config, capture_factory=None, identity=verify_identity, clock=time.monotonic
    ):
        self.config, self.factory, self.identity, self.clock = (
            config,
            capture_factory,
            identity,
            clock,
        )
        self.capture, self.metadata, self.sequence = None, {}, 0
        self.output_buffer = None

    def start(self):
        import cv2

        identity = self.identity(self.config.device)
        backend = cv2.CAP_V4L2 if self.config.backend == "v4l2" else cv2.CAP_ANY
        self.capture = (self.factory or cv2.VideoCapture)(self.config.device, backend)
        try:
            if not self.capture.isOpened():
                raise ConnectionError("Astra RGB open failed")
            settings = {
                "width": (cv2.CAP_PROP_FRAME_WIDTH, self.config.width),
                "height": (cv2.CAP_PROP_FRAME_HEIGHT, self.config.height),
                "fps": (cv2.CAP_PROP_FPS, self.config.fps),
                "convert_rgb": (cv2.CAP_PROP_CONVERT_RGB, 1),
                "buffer_size": (cv2.CAP_PROP_BUFFERSIZE, 2),
            }
            accepted = {k: bool(self.capture.set(prop, v)) for k, (prop, v) in settings.items()}
            width = int(self.capture.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(self.capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
            if (width, height) != (self.config.width, self.config.height):
                raise ValueError(f"negotiated resolution {width}x{height} differs from request")
            fps = float(self.capture.get(cv2.CAP_PROP_FPS))
            self.fourcc = int(self.capture.get(cv2.CAP_PROP_FOURCC))
            self.metadata = {
                **identity,
                "requested": asdict(self.config),
                "width": width,
                "height": height,
                "fps": fps if math.isfinite(fps) and fps > 0 else None,
                "fourcc": self.fourcc,
                "backend": self.capture.getBackendName(),
                "property_set_accepted": accepted,
                "channel_order": "RGB8",
                "timestamp_kind": "host_receive_monotonic",
                "exposure_timestamp_available": False,
                "depth_available": False,
            }
            # Property setters and nominal FPS are not measured delivery guarantees.
        except Exception:
            self.close()
            raise

    def read(self):
        import cv2

        from echotouch.sensors.orbbec import Sample

        if self.capture is None:
            raise ConnectionError("UVC session not started")
        began = self.clock()
        ok, bgr = self.capture.read()
        received = self.clock()
        if not ok:
            raise ConnectionError("Astra RGB read failed/disconnected")
        if (
            not isinstance(bgr, np.ndarray)
            or bgr.dtype != np.uint8
            or bgr.shape != (self.config.height, self.config.width, 3)
            or bgr.size == 0
        ):
            raise ValueError("invalid BGR frame or unexpected resolution/pixel format")
        if int(self.capture.get(cv2.CAP_PROP_FOURCC)) != self.fourcc:
            raise ValueError("capture pixel format changed during stream")
        self.last_read_s = received - began
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB, dst=self.output_buffer).view()
        rgb.setflags(write=False)
        result = Sample(rgb, received, self.sequence, None, clock_domain="host_receive_monotonic")
        self.sequence += 1
        return result

    def close(self):
        if self.capture is not None:
            self.capture.release()
        self.capture = None


def read_exact(stream, count, deadline):
    output = bytearray()
    while len(output) < count:
        left = deadline - time.monotonic()
        if left <= 0 or not select.select([stream], [], [], left)[0]:
            raise TimeoutError("UVC worker I/O deadline exceeded")
        piece = os.read(stream.fileno(), min(count - len(output), 1024 * 1024))
        if not piece:
            raise ConnectionError("UVC worker disconnected")
        output.extend(piece)
    return output


class UVC:
    """Owned worker process: close can terminate a blocked driver without leaking threads."""

    def __init__(self, path=ASTRA_RGB, *, config=None):
        self.config = config or UVCConfig(device=str(path))
        self.process, self.metadata = None, {}
        self.shared_file = self.shared = self.shared_view = None
        self.frame_lock = threading.Lock()
        self.last_read_s = 0

    def _header(self, timeout_s):
        deadline = time.monotonic() + timeout_s
        size = struct.unpack(">I", read_exact(self.process.stdout, 4, deadline))[0]
        if not 1 <= size <= 8192:
            raise ValueError("invalid UVC protocol header length")
        header = json.loads(read_exact(self.process.stdout, size, deadline))
        if not isinstance(header, dict):
            raise ValueError("invalid UVC protocol object")
        if "error" in header:
            error = (
                DeviceIdentityError
                if header.get("fatal")
                else ValueError
                if header.get("error_type") == "ValueError"
                else ConnectionError
            )
            raise error(header["error"])
        return header, deadline

    def start(self):
        if self.process is not None:
            raise RuntimeError("UVC worker already started")
        verify_identity(self.config.device)
        size = self.config.width * self.config.height * 3
        self.shared_file = (
            os.fdopen(os.memfd_create("echotouch-rgb", os.MFD_CLOEXEC), "w+b")
            if hasattr(os, "memfd_create")
            else tempfile.TemporaryFile()
        )
        self.shared_file.truncate(size)
        self.shared = mmap.mmap(self.shared_file.fileno(), size)
        self.shared_view = np.ndarray(
            (self.config.height, self.config.width, 3), np.uint8, buffer=self.shared
        )
        command = {"capture": asdict(self.config), "frame_fd": self.shared_file.fileno()}
        try:
            self.process = subprocess.Popen(
                [sys.executable, "-m", "echotouch.sensors.uvc", json.dumps(command)],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                stdin=subprocess.PIPE,
                pass_fds=(self.shared_file.fileno(),),
                bufsize=0,
            )
        except Exception:
            self.close()
            raise
        try:
            header, _ = self._header(self.config.open_timeout_s)
            if (
                header.get("event") != "ready"
                or header.get("metadata", {}).get("usb_pid") != "0501"
            ):
                raise ValueError("invalid UVC worker handshake")
            self.metadata = header["metadata"]
        except Exception:
            self.close()
            raise

    def read(self):
        from echotouch.sensors.orbbec import Sample

        if self.process is None:
            raise ConnectionError("UVC worker not started")
        header, _ = self._header(self.config.read_timeout_s)
        expected = self.config.width * self.config.height * 3
        if (
            header.get("event") != "frame"
            or header.get("bytes") != expected
            or header.get("shape") != [self.config.height, self.config.width, 3]
            or header.get("channel_order") != "RGB8"
        ):
            raise ValueError("UVC worker frame contract mismatch")
        if header.get("transport") != "shared_mmap_rgb8":
            raise ValueError("unapproved frame transport")
        # One owned copy is necessary: the producer reuses the shared slot after ACK.
        with self.frame_lock:
            if self.process is None or self.shared_view is None:
                raise ConnectionError("UVC stopped before frame copy")
            rgb = self.shared_view.copy()
            rgb.setflags(write=False)
            self.process.stdin.write(b"\x01")
        self.last_read_s = float(header["read_call_s"])
        if not math.isfinite(self.last_read_s) or self.last_read_s < 0:
            raise ValueError("invalid worker read timing")
        return Sample(
            rgb, header["host_s"], header["sequence"], None, clock_domain="host_receive_monotonic"
        )

    def close(self):
        proc, self.process = self.process, None
        if proc is not None:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=0.3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=1)
            proc.stdout.close()
            proc.stdin.close()
        with self.frame_lock:
            self.shared_view = None
            if self.shared is not None:
                self.shared.close()
                self.shared = None
            if self.shared_file is not None:
                self.shared_file.close()
                self.shared_file = None


def worker():
    session = None
    shared = None
    frame = None
    stream = sys.stdout.buffer

    def send(header):
        encoded = json.dumps(header, allow_nan=False).encode()
        stream.write(struct.pack(">I", len(encoded)))
        stream.write(encoded)
        stream.flush()

    try:
        command = json.loads(sys.argv[1])
        config = UVCConfig(**command["capture"])
        shared = mmap.mmap(command["frame_fd"], config.width * config.height * 3)
        session = CVSession(config)
        session.output_buffer = np.ndarray(
            (config.height, config.width, 3), np.uint8, buffer=shared
        )
        session.start()
        send({"event": "ready", "metadata": session.metadata})
        while True:
            frame = session.read()
            send(
                {
                    "event": "frame",
                    "host_s": frame.host_s,
                    "sequence": frame.sequence,
                    "bytes": frame.image.nbytes,
                    "shape": list(frame.image.shape),
                    "channel_order": "RGB8",
                    "read_call_s": session.last_read_s,
                    "transport": "shared_mmap_rgb8",
                }
            )
            if sys.stdin.buffer.read(1) != b"\x01":
                break
    except Exception as exc:
        try:
            send(
                {
                    "error": f"{type(exc).__name__}: {exc}",
                    "error_type": type(exc).__name__,
                    "fatal": isinstance(exc, DeviceIdentityError),
                }
            )
        except (BrokenPipeError, OSError):
            pass
    finally:
        frame = None
        if session:
            session.output_buffer = None
            session.close()
        if shared is not None:
            shared.close()


if __name__ == "__main__":
    worker()
