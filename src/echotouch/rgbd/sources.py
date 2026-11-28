"""Interchangeable depth sources; no source is silently substituted after failure."""

import hashlib
import multiprocessing as mp
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

import numpy as np

from echotouch.rgbd.contracts import Capabilities, DepthFrame, Encoding, Origin, Validator
from echotouch.vision.recording import checked_path


class UnavailableDepth(ConnectionError):
    pass


class DepthSource(Protocol):
    def initialize(self): ...
    def capabilities(self): ...
    def start(self): ...
    def read(self) -> DepthFrame: ...
    def stop(self): ...
    def snapshot(self): ...


class Source:
    def __init__(self, source_id, origin, clock=time.monotonic):
        self.source_id = source_id
        self.origin = origin
        self.clock = clock
        self.active = None
        self.state = "uninitialized"
        self.error = None
        self.frames = 0
        self.epoch = 0

    def initialize(self):
        self.state = "initialized"
        return self.capabilities()

    def capabilities(self):
        return {
            "schema": 1,
            "source_id": self.source_id,
            "origin": self.origin,
            "active": asdict(self.active) if self.active else None,
            "live_depth_verified": False,
        }

    def snapshot(self):
        return {
            **self.capabilities(),
            "state": self.state,
            "available": self.state == "streaming",
            "frames": self.frames,
            "error": self.error,
            "epoch": self.epoch,
        }

    def stop(self):
        self.state = "stopped"

    def fail(self, error):
        self.error = str(error)
        self.state = "unavailable"
        raise UnavailableDepth(self.error)

    def __enter__(self):
        try:
            self.initialize()
            self.start()
            return self
        except Exception:
            self.stop()
            raise

    def __exit__(self, *_):
        self.stop()


class UnavailableSource(Source):
    def __init__(self, reason="depth_not_available"):
        super().__init__("unavailable", Origin.LIVE)
        self.error = reason

    def start(self):
        self.state = "unavailable"

    def read(self):
        raise UnavailableDepth(self.error)


class SyntheticSource(Source):
    """Explicit analytic test fixture. Forbidden by a live DepthCapture session."""

    def __init__(self, capabilities, rows, clock=time.monotonic):
        if capabilities.origin != Origin.SYNTHETIC:
            raise ValueError("synthetic origin required")
        super().__init__(capabilities.source_id, Origin.SYNTHETIC, clock)
        self.active = capabilities
        self.rows = rows
        self.iterator = None

    def start(self):
        self.epoch += 1
        self.iterator = iter(self.rows)
        self.state = "streaming"

    def read(self):
        if self.state != "streaming":
            raise UnavailableDepth("source not started")
        try:
            raw, stamp, mask = next(self.iterator)
        except StopIteration:
            self.state = "exhausted"
            raise
        self.frames += 1
        return DepthFrame(
            str(self.frames),
            self.active,
            self.epoch,
            raw,
            raw.strides[0],
            self.clock(),
            stamp,
            (0, 65535),
            self.active.calibration_ref,
            mask,
        )


class RecordedSource(Source):
    """Small raw JSON fixtures, or hash-checked existing TUM uint16 PNG manifests."""

    def __init__(self, manifest, clock=time.monotonic):
        self.path = Path(manifest)
        self.root = self.path.parent
        super().__init__("recording", Origin.RECORDED, clock)
        self.data = None
        self.position = 0

    def initialize(self):
        if self.path.stat().st_size > 4194304:
            raise ValueError("depth manifest size limit")
        from echotouch.runtime.config import read_json

        self.data = read_json(self.path)
        if self.data.get("schema_version") == 1 and self.data.get("depth_units_per_m") == 5000:
            if self.data.get("registered") is not True:
                raise ValueError("TUM manifest must explicitly declare registered depth")
            c = self.data["camera"]
            self.active = Capabilities(
                "tum:registered_depth",
                Origin.RECORDED,
                c["width"],
                c["height"],
                Encoding.DOCUMENTED,
                1 / 5000,
                "TUM manifest depth_units_per_m=5000",
                "tum_dataset_clock",
                c["calibration_id"],
            )
            self.format = "tum"
            self.rows = self.data["frames"]
        elif (
            self.data.get("schema") == 1 and self.data.get("format") == "echotouch.depth.fixture.v1"
        ):
            self.active = Capabilities(
                **{
                    **self.data["capabilities"],
                    "origin": Origin(self.data["capabilities"]["origin"]),
                    "encoding": Encoding(self.data["capabilities"]["encoding"]),
                }
            )
            self.origin = self.active.origin
            self.source_id = self.active.source_id
            self.format = "fixture"
            self.rows = self.data["frames"]
        else:
            raise ValueError("unsupported recorded depth manifest")
        if self.active.origin == Origin.LIVE:
            raise ValueError("file replay cannot declare live acquisition")
        self.origin = self.active.origin
        self.source_id = self.active.source_id
        if len(self.rows) > 12000:
            raise ValueError("recording frame count limit")
        self.state = "initialized"
        return self.capabilities()

    def start(self):
        if self.data is None:
            self.initialize()
        self.position = 0
        self.epoch += 1
        self.state = "streaming"

    def read(self):
        if self.state != "streaming":
            raise UnavailableDepth("recording not started")
        if self.position >= len(self.rows):
            self.state = "exhausted"
            raise StopIteration
        row = self.rows[self.position]
        self.position += 1
        if self.format == "tum":
            from PIL import Image

            path = checked_path(self.root, row["depth"])
            if path.stat().st_size > 33554432:
                raise ValueError("depth file size limit")
            if hashlib.sha256(path.read_bytes()).hexdigest() != row["depth_sha256"]:
                raise ValueError("recorded depth hash mismatch")
            with Image.open(path) as image:
                if image.size != (self.active.width, self.active.height):
                    raise ValueError("recording size mismatch")
                raw = np.asarray(image).copy()
            stamp = row["depth_timestamp_s"]
            invalid = (0,)
            mask = None
        else:
            dtype = "<f4" if self.active.encoding == Encoding.METERS else "<u2"
            values = np.asarray(row["raw"], dtype=float)
            if self.active.encoding != Encoding.METERS and (
                not np.isfinite(values).all()
                or np.any(values < 0)
                or np.any(values > 65535)
                or np.any(values != np.floor(values))
            ):
                raise ValueError("raw uint16 fixture values out of bounds")
            raw = values.astype(dtype)
            stamp = row["sensor_s"]
            invalid = tuple(row["invalid_values"])
            mask = (
                np.array(row["validity"], dtype=float) if row.get("validity") is not None else None
            )
        self.frames += 1
        return DepthFrame(
            str(self.position),
            self.active,
            self.epoch,
            raw,
            raw.strides[0],
            self.clock(),
            stamp,
            invalid,
            self.active.calibration_ref,
            mask,
        )


def openni_worker(pipe, pixels, library, uri, backend_factory):
    backend = None
    try:
        if backend_factory is None:
            from echotouch.sensors.orbbec import OpenNIDepth

            backend = OpenNIDepth(Path(library), uri)
        else:
            backend = backend_factory()
        backend.start()
        import json

        metadata = backend.metadata
        if len(json.dumps(metadata)) > 2048:
            raise ValueError("OpenNI metadata size limit")
        pipe.send(("ready", metadata))
        storage = np.frombuffer(pixels, dtype=np.uint16).reshape(480, 640)
        while True:
            op = pipe.recv()
            if op == "stop":
                break
            if op != "read":
                raise ValueError("worker protocol")
            sample = backend.read()
            if sample.image.shape != (480, 640) or sample.image.dtype != np.uint16:
                raise ValueError("OpenNI changed format")
            storage[:] = sample.image
            pipe.send(
                (
                    "frame",
                    {
                        "host_s": sample.host_s,
                        "sensor_s": sample.device_s,
                        "sequence": sample.sequence,
                        "units_m": sample.units_m,
                    },
                )
            )
    except Exception as exc:
        try:
            pipe.send(("error", type(exc).__name__ + ":" + str(exc)[:1000]))
        except (BrokenPipeError, EOFError, OSError):
            pass
    finally:
        if backend:
            try:
                backend.close()
            except Exception:
                pass
        pipe.close()


class AstraOpenNI(Source):
    """Process-isolated wrapper around the existing exact-device bridge, not a new SDK."""

    def __init__(
        self, library, uri="", *, open_timeout_s=5, read_timeout_s=0.3, backend_factory=None
    ):
        if not 0.01 <= open_timeout_s <= 30 or not 0.01 <= read_timeout_s <= 1:
            raise ValueError("invalid SDK deadlines")
        super().__init__("astra:2bc5:0403", Origin.LIVE)
        self.library = str(library)
        self.uri = uri
        self.open_timeout = open_timeout_s
        self.read_timeout = read_timeout_s
        self.factory = backend_factory
        self.process = self.pipe = None
        self.pixels = None

    def initialize(self):
        self.state = "initialized"
        return {
            **self.capabilities(),
            "candidate_encodings": [Encoding.MM, Encoding.UM100],
            "registration": "unavailable_external_uvc",
            "firmware_verified": False,
        }

    def _receive(self, deadline):
        if not self.pipe.poll(deadline):
            raise TimeoutError("OpenNI worker deadline")
        kind, value = self.pipe.recv()
        if kind == "error":
            raise UnavailableDepth(value)
        return kind, value

    def start(self):
        if self.process is not None:
            raise RuntimeError("stop before restarting depth adapter")
        ctx = mp.get_context("spawn")
        parent, child = ctx.Pipe()
        self.pixels = ctx.RawArray("H", 640 * 480)
        self.pipe = parent
        self.process = ctx.Process(
            target=openni_worker, args=(child, self.pixels, self.library, self.uri, self.factory)
        )
        self.process.start()
        child.close()
        try:
            kind, meta = self._receive(self.open_timeout)
            if (
                kind != "ready"
                or meta.get("pixel_format") not in (100, 101)
                or (meta.get("width"), meta.get("height")) != (640, 480)
            ):
                raise ValueError("invalid negotiated OpenNI metadata")
            if meta.get("usb_vid") != 0x2BC5 or meta.get("usb_pid") != 0x0403:
                raise ValueError("not exact Astra Pro depth")
            enc = Encoding.MM if meta["pixel_format"] == 100 else Encoding.UM100
            self.active = Capabilities(
                self.source_id,
                Origin.LIVE,
                640,
                480,
                enc,
                0.001 if enc == Encoding.MM else 0.0001,
                "existing OpenNI pixel format100/101 ABI; live units NOT VERIFIED",
                "openni_device_microseconds",
                None,
            )
            self.epoch += 1
            self.state = "streaming"
        except Exception as exc:
            self.stop()
            self.fail(exc)

    def read(self):
        if self.state != "streaming":
            raise UnavailableDepth("OpenNI unavailable")
        try:
            self.pipe.send("read")
            kind, meta = self._receive(self.read_timeout)
            if kind != "frame" or meta["units_m"] != self.active.scale_m:
                raise ValueError("OpenNI frame format changed")
            raw = np.frombuffer(self.pixels, dtype=np.uint16).reshape(480, 640).copy()
            self.frames += 1
            return DepthFrame(
                str(meta["sequence"]),
                self.active,
                self.epoch,
                raw,
                raw.strides[0],
                meta["host_s"],
                meta["sensor_s"],
                (0, 65535),
            )
        except Exception as exc:
            self.stop()
            self.fail(exc)

    def stop(self):
        if self.process is not None:
            if self.process.is_alive():
                try:
                    self.pipe.send("stop")
                    self.process.join(0.05)
                except (BrokenPipeError, EOFError, OSError):
                    pass
            if self.process.is_alive():
                self.process.terminate()
                self.process.join(0.5)
            if self.process.is_alive():
                self.process.kill()
                self.process.join(1)
            self.process = None
        if self.pipe is not None:
            self.pipe.close()
            self.pipe = None
        self.pixels = None
        super().stop()


@dataclass(frozen=True)
class CaptureEvent:
    frame: DepthFrame | None
    status: str
    reasons: tuple[str, ...]


class DepthCapture:
    def __init__(self, source, *, operational_origin, validator=None):
        self.source = source
        self.origin = Origin(operational_origin)
        self.validator = validator or Validator()

    def events(self, max_frames=300, duration_s=10):
        if (
            type(max_frames) is not int
            or not 1 <= max_frames <= 12000
            or not 0 < duration_s <= 3600
        ):
            raise ValueError("bounded capture required")
        try:
            self.source.initialize()
            if self.source.origin != self.origin:
                raise PermissionError(
                    "source origin mismatch; no synthetic/recorded depth in live acquisition"
                )
            self.source.start()
            start = time.monotonic()
            for _ in range(max_frames):
                if time.monotonic() - start >= duration_s:
                    break
                try:
                    frame = self.source.read()
                except StopIteration:
                    break
                result = self.validator.validate(frame, time.monotonic())
                yield CaptureEvent(
                    frame if result.usable else None,
                    "usable" if result.usable else "invalid",
                    result.reasons,
                )
        except Exception as exc:
            yield CaptureEvent(None, "unavailable", (type(exc).__name__ + ":" + str(exc),))
        finally:
            self.source.stop()
