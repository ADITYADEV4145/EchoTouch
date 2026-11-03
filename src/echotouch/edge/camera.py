"""DepthAI v3 device boundary and timestamp-validated injected RGB-D adapter.

Physical operation is unverified. Output calibration approval is mandatory: raw sensor
intrinsics alone do not certify the resized/undistorted registered RGB output.
"""

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from echotouch.input import Frame
from echotouch.vision.contracts import CameraModel


@dataclass(frozen=True)
class Packet:
    rgb: np.ndarray
    depth_mm: np.ndarray
    rgb_s: float
    depth_s: float
    host_capture_s: float
    sequence: int
    device_id: str
    intrinsic: np.ndarray | None = None


class CameraAdapter:
    def __init__(
        self,
        backend,
        camera: CameraModel,
        device_id: str,
        *,
        output_calibration_verified: bool = False,
    ):
        self.backend, self.camera, self.device_id = backend, camera, device_id
        self.approved = output_calibration_verified is True
        self.previous = -1.0
        self.sequence = -1
        self.connected = False
        self.diagnostics = {"received": 0, "dropped": 0, "failures": 0, "reconnects": 0}

    def connect(self):
        if not self.approved:
            raise RuntimeError("output calibration not verified; metric acquisition blocked")
        if self.connected:
            raise RuntimeError("close current acquisition before reconnect")
        try:
            self.backend.connect(self.device_id, self.camera.width, self.camera.height)
        except Exception:
            self.backend.close()
            self.diagnostics["failures"] += 1
            raise
        self.connected = True
        self.previous, self.sequence = -1.0, -1
        self.diagnostics["reconnects"] += 1
        return self.backend.calibration  # keep raw calibration alongside output approval

    def close(self):
        self.connected = False
        self.backend.close()

    def read(self, host_now_s):
        if not self.connected:
            raise ConnectionError("camera disconnected")
        try:
            p = self.backend.poll()
            host_now_s = host_now_s() if callable(host_now_s) else host_now_s
            if p is None:
                raise TimeoutError("RGB-D receive timeout")
            h, w = self.camera.height, self.camera.width
            if (
                p.device_id != self.device_id
                or p.rgb.dtype != np.uint8
                or p.rgb.shape != (h, w, 3)
                or p.depth_mm.shape != (h, w)
                or p.depth_mm.dtype != np.uint16
            ):
                raise ValueError("device identity or RGB-D contract mismatch")
            if p.intrinsic is not None:
                c = self.camera
                expected = np.array([[c.fx, 0, c.cx], [0, c.fy, c.cy], [0, 0, 1]])
                if p.intrinsic.shape != (3, 3) or not np.allclose(
                    p.intrinsic, expected, rtol=1e-4, atol=1e-4
                ):
                    raise ValueError("output intrinsics differ from approved calibration")
            if (
                not np.isfinite([p.rgb_s, p.depth_s, p.host_capture_s, host_now_s]).all()
                or min(p.rgb_s, p.depth_s, p.host_capture_s) < 0
                or abs(p.rgb_s - p.depth_s) > 0.02
                or p.rgb_s <= self.previous
                or p.sequence <= self.sequence
                or not 0 <= host_now_s - p.host_capture_s <= 0.25
            ):
                raise ValueError("unsynchronized, unordered or stale packet")
            if self.sequence >= 0:
                self.diagnostics["dropped"] += p.sequence - self.sequence - 1
            self.previous, self.sequence = p.rgb_s, p.sequence
            self.diagnostics["received"] += 1
            depth = p.depth_mm.astype(np.float32) / 1000
            valid = (depth >= 0.15) & (depth <= 8)
            depth[~valid] = np.nan
            if valid.mean() < 0.5:
                raise ValueError("depth coverage failure")
            return Frame(p.rgb_s, p.rgb, depth, valid.astype(np.float32))
        except Exception:
            self.diagnostics["failures"] += 1
            self.close()
            raise


class DepthAIBackend:
    """Lazy SDK v3 host API; no camera/USB claims until target bench tests pass."""

    def __init__(self):
        self.pipeline = None
        self.calibration = None

    def connect(self, device_id, width, height):
        from datetime import timedelta

        import depthai as dai

        if not str(dai.__version__).startswith("3."):
            raise RuntimeError("requires DepthAI 3.x; tested API still needs device execution")
        devices = dai.Device.getAllAvailableDevices()
        selected = [d for d in devices if d.getMxId() == device_id]
        if len(selected) != 1:
            raise ConnectionError("approved camera not uniquely discovered")
        device = dai.Device(selected[0])
        self.device = device
        if device.getPlatform() != dai.Platform.RVC2:
            device.close()
            raise RuntimeError("target requires OAK-D S2 RVC2")
        # Identity alone is not model verification; provisioning must also verify S2 label.
        self.calibration = device.readCalibration().eepromToJson()
        p = dai.Pipeline(device)
        self.pipeline = p
        color = p.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_A)
        left = p.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_B)
        right = p.create(dai.node.Camera).build(dai.CameraBoardSocket.CAM_C)
        stereo = p.create(dai.node.StereoDepth)
        sync = p.create(dai.node.Sync)
        sync.setSyncThreshold(timedelta(milliseconds=20))
        rgb = color.requestOutput(size=(width, height), fps=15, enableUndistortion=True)
        left.requestOutput(size=(640, 400), fps=15).link(stereo.left)
        right.requestOutput(size=(640, 400), fps=15).link(stereo.right)
        rgb.link(stereo.inputAlignTo)
        rgb.link(sync.inputs["rgb"])
        stereo.depth.link(sync.inputs["depth"])
        self.queue = sync.out.createOutputQueue(maxSize=2, blocking=False)
        self.device_id = device_id
        p.start()

    def poll(self):
        from time import monotonic, sleep

        import depthai as dai

        if self.pipeline is None or not self.pipeline.isRunning():
            raise ConnectionError("DepthAI pipeline stopped")
        deadline = monotonic() + 0.1
        group = self.queue.tryGet()
        while group is None and monotonic() < deadline and self.pipeline.isRunning():
            sleep(0.001)
            group = self.queue.tryGet()
        if group is None:
            return None  # caller retries polling within its bounded acquisition deadline
        rgb, depth = group["rgb"], group["depth"]
        color_transform, depth_transform = rgb.getTransformation(), depth.getTransformation()
        if (
            not color_transform.isValid()
            or not depth_transform.isValid()
            or not depth_transform.isAlignedTo(color_transform)
        ):
            raise ValueError("missing or unaligned output transformation metadata")
        # getTimestamp() is mapped by DepthAI to dai.Clock host monotonic epoch.
        # Callers MUST pass dai.Clock.now().total_seconds(), not wall-clock epoch.
        host_time = rgb.getTimestamp().total_seconds()
        if dai.Clock.now().total_seconds() - host_time > 0.25:
            raise TimeoutError("DepthAI stale queue")
        return Packet(
            rgb.getCvFrame()[..., ::-1].copy(),
            depth.getFrame(),
            rgb.getTimestampDevice().total_seconds(),
            depth.getTimestampDevice().total_seconds(),
            host_time,
            rgb.getSequenceNum(),
            self.device_id,
            np.asarray(color_transform.getIntrinsicMatrix(), dtype=np.float64),
        )

    def close(self):
        try:
            if self.pipeline is not None:
                self.pipeline.stop()
        finally:
            if hasattr(self, "device"):
                self.device.close()
            self.pipeline = None


class StreamRecorder:
    """One NPZ at a time, append-only index; no full recording retained in RAM."""

    def __init__(self, root: Path, camera: CameraModel, metadata: dict):
        root.mkdir(parents=True, exist_ok=False)
        self.root, self.count = root, 0
        (root / "manifest.json").write_text(
            json.dumps({"schema": 1, "camera": asdict(camera), "metadata": metadata}, indent=2)
        )

    def append(self, frame):
        path = self.root / f"{self.count:08d}.npz"
        with path.open("xb") as stream:
            np.savez_compressed(
                stream,
                rgb=frame.rgb,
                depth_m=frame.depth_m,
                confidence=frame.confidence,
                timestamp_s=frame.timestamp_s,
            )
        with (self.root / "index.jsonl").open("a") as stream:
            stream.write(
                json.dumps(
                    {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                )
                + "\n"
            )
        self.count += 1


def replay_stream(root: Path):
    previous = -1.0
    with (root / "index.jsonl").open() as index:
        for line in index:
            row = json.loads(line)
            path = root / row["file"]
            if not path.resolve().is_relative_to(root.resolve()):
                raise ValueError("recording path escapes root")
            if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
                raise ValueError("recording hash mismatch")
            with np.load(path, allow_pickle=False) as data:
                frame = Frame(
                    float(data["timestamp_s"]), data["rgb"], data["depth_m"], data["confidence"]
                )
            if frame.timestamp_s <= previous:
                raise ValueError("unordered recording")
            previous = frame.timestamp_s
            yield frame
