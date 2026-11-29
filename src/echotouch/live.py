"""Existing spatial pipeline driven by explicit live/offline sensor capabilities."""

import json
import threading
import time
from dataclasses import asdict
from enum import Enum
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from queue import Queue
from time import perf_counter_ns
from urllib.parse import parse_qs, urlsplit

import numpy as np

from echotouch.research.events import Snapshot
from echotouch.research.intelligence import EvidenceFrame, HazardEngine, Policy
from echotouch.research.scheduling import EventScheduler
from echotouch.sensors.recording import ObservationRecorder
from echotouch.sensors.transport import LatestObservations  # noqa: F401 — compatibility export
from echotouch.spatial_runtime import SpatialRuntime
from echotouch.tactile import Preferences, VirtualWrist, dispatch
from echotouch.vision.contracts import CameraMotion
from echotouch.vision.rgb_scene import RGBScene
from echotouch.web.template import dashboard_template


def json_default(value):
    if isinstance(value, Enum):
        return value.value
    raise TypeError(type(value).__name__)


class DetectorDeadline:
    """Single bounded daemon worker; late results are discarded, never actuated."""

    def __init__(self, detector, timeout_s=0.2):
        self.detector, self.timeout = detector, timeout_s
        self.tasks = Queue(maxsize=1)
        self.failed = False
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while True:
            rgb, event, slot = self.tasks.get()
            try:
                slot["result"] = self.detector.detect(rgb)
            except Exception as exc:
                slot["error"] = exc
            finally:
                event.set()

    def detect(self, rgb):
        if self.failed:
            raise RuntimeError("inference worker requires new session")
        event, slot = threading.Event(), {}
        self.tasks.put_nowait((rgb, event, slot))
        if not event.wait(self.timeout):
            self.failed = True
            raise TimeoutError("inference deadline exceeded; late result discarded")
        if "error" in slot:
            self.failed = True
            raise slot["error"]
        return slot["result"]


class LivePipeline:
    def __init__(self, detector=None, registration=None, preferences=None, hazard_policy=None):
        self.instrument_runtime = False
        self.preferences = preferences or Preferences()
        self.detector = detector
        self.registration = registration
        self.runtime = (
            SpatialRuntime(registration.rgb_camera, self.preferences) if registration else None
        )
        self.schedulers = {k: EventScheduler(k, self.preferences.scheduler()) for k in "ABC"}
        self.wrists = {k: VirtualWrist(self.preferences) for k in "ABC"}
        self.previous = -1.0
        self.epoch = None
        self.rgb_scene = RGBScene()
        self.hazard_policy = hazard_policy or Policy()
        self.hazard_engine = HazardEngine(self.hazard_policy)

    def _degraded(self, now, reason, detections=()):
        systems = {}
        if self.runtime is not None:
            systems = self.runtime.fail(now, reason)["systems"]
        for key, scheduler in self.schedulers.items():
            step = scheduler.step(Snapshot(now, (), "camera_motion", False))
            messages = dispatch(
                self.wrists[key], (), now, health_unknown=step.health == "sensor_unknown"
            )
            if self.runtime is None:
                systems[key] = {
                    "scheduler": asdict(step),
                    "transport": messages,
                    "motors": self.wrists[key].state_at(now),
                }
        return {
            "timestamp_s": now,
            "detections": [asdict(d) for d in detections],
            "scene": {
                "frame_id": "unregistered",
                "sensor_ok": False,
                "objects": [],
                "regions": [],
                "occupancy": [],
            },
            "box_depth": [],
            "events": [],
            "guidance": {"state": "unavailable", "reason": reason},
            "systems": systems,
            "post_detection_ns": 0,
            "timing_ns": {},
            "spatial_status": reason,
        }

    def process(self, observation):
        start = perf_counter_ns()
        samples = [s for s in (observation.rgb, observation.depth) if s is not None]
        if not samples:
            raise ValueError("empty observation")
        now = max(s.host_s for s in samples)
        if now <= self.previous:
            raise ValueError("observation timestamp disorder")
        if self.epoch != observation.epoch:
            instrument = self.instrument_runtime
            self.__init__(self.detector, self.registration, self.preferences, self.hazard_policy)
            self.instrument_runtime = instrument
            self.epoch = observation.epoch
        self.previous = now
        detections = ()
        runtime_t1 = time.monotonic_ns() if self.instrument_runtime else None
        inference_start = perf_counter_ns()
        perception_status = "ok" if self.detector is not None else "detector_disabled"
        if observation.rgb is not None and self.detector is not None:
            try:
                if hasattr(self.detector, "frame_context"):
                    self.detector.frame_context(observation.rgb.sequence, observation.rgb.image)
                detections = self.detector.detect(observation.rgb.image)
            except Exception as exc:
                perception_status = f"inference_unavailable:{type(exc).__name__}: {exc}"
        runtime_t2 = time.monotonic_ns() if self.instrument_runtime else None
        inference_finished = time.monotonic()
        detector_ns = perf_counter_ns() - inference_start
        reason = observation.status if perception_status == "ok" else perception_status
        frame = None
        if self.registration and perception_status in ("ok", "detector_disabled"):
            try:
                frame = self.registration.frame(observation)
            except ValueError as exc:
                reason = str(exc)
        if frame is not None:
            row = self.runtime.step(frame, detections, source_ok=True, motion=CameraMotion.UNKNOWN)
            row["spatial_status"] = "registered_camera_relative_estimates"
        else:
            row = self._degraded(now, reason, detections)
        row["detector_ns"] = detector_ns
        row["pipeline_ns"] = perf_counter_ns() - start
        row["timing_ns"].update(
            {"detector_total_ns": detector_ns, "pipeline_compute_ns": row["pipeline_ns"]}
        )
        actual = getattr(self.detector, "detector", None)
        if perception_status == "ok":
            row["timing_ns"].update(getattr(actual, "last_timings", {}))
        row["image"] = "/rgb.jpg"
        row["sensor_status"] = observation.status
        row["pairing"] = observation.pairing
        row["input_kind"] = observation.input_kind
        row["depth_available"] = observation.depth is not None
        row["distance_decisions"] = (
            "available_camera_relative" if frame is not None else "abstained"
        )
        row["physical_output"] = False
        if observation.rgb is not None:
            provenance = getattr(self.detector, "provenance", {})
            try:
                row["perception"] = self.rgb_scene.update(
                    observation, detections, provenance, perception_status, inference_finished
                )
            except Exception as exc:
                reason = f"rgb_analysis_unavailable:{type(exc).__name__}: {exc}"
                row["perception"] = self.rgb_scene.unavailable(observation, provenance, reason)
            row["timing_ns"].update(self.rgb_scene.last_timings)
            if perception_status == "ok":
                row["timing_ns"].update(getattr(self.detector, "last_timings", {}))
        runtime_t3 = time.monotonic_ns() if self.instrument_runtime else None
        if "perception" in row:
            row["hazard_intelligence"] = self.hazard_engine.step(
                EvidenceFrame.rgb(row["perception"], observation.epoch)
            )
            row["timing_ns"]["hazard_intelligence_ns"] = row["hazard_intelligence"].get(
                "processing_ns", 0
            )
        if self.instrument_runtime:
            row["runtime_marks_ns"] = {
                "T1": runtime_t1,
                "T2": runtime_t2,
                "T3": runtime_t3,
                "T4": time.monotonic_ns(),
            }
        row["pipeline_ns"] = perf_counter_ns() - start
        row["timing_ns"]["pipeline_compute_ns"] = row["pipeline_ns"]
        return row

    def offline(self, frame, camera):
        if self.runtime is None:
            self.runtime = SpatialRuntime(camera, self.preferences)
        start = perf_counter_ns()
        detections = self.detector.detect(frame.rgb) if self.detector else ()
        inferred = perf_counter_ns()
        row = self.runtime.step(frame, detections, source_ok=True)
        row.update(
            detector_ns=inferred - start,
            pipeline_ns=perf_counter_ns() - start,
            image="/rgb.jpg",
            sensor_status="offline_registered_recording",
            physical_output=False,
        )
        return row


class Dashboard:
    """Same recorded/live dashboard, loopback only; no actuation endpoint."""

    def __init__(self, root, summary):
        self.lock = threading.Lock()
        self.root = Path(root)
        self.summary = summary
        self.row = None
        self.rgb = None
        self.depth = None
        self.frames = 0
        self.health = "initializing"
        self.recording = False
        self.recorder = None
        self.record_number = 0
        self.metrics = {}
        self.server = None
        self.recording_options = {}
        self.enable_images = True
        self.allow_recording = True
        self.depth_values = None

    def invalidate(self, reason, metrics=None):
        with self.lock:
            self.row = self.rgb = self.depth = self.depth_values = None
            self.health = reason
            self.metrics = metrics or {}

    def update(self, observation, row, metrics):
        import cv2

        rgb = observation.rgb.image if observation.rgb else None
        depth = observation.depth.depth_m() if observation.depth else None
        rgb_bytes = None
        depth_bytes = None
        if rgb is not None and self.enable_images:
            rgb_bytes = cv2.imencode(".jpg", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))[1].tobytes()
        if depth is not None and self.enable_images:
            display = np.zeros(depth.shape, np.uint8)
            valid = np.isfinite(depth) & (depth > 0)
            display[valid] = (255 * np.clip(depth[valid] / 8, 0, 1)).astype(np.uint8)
            depth_bytes = cv2.imencode(".png", display)[1].tobytes()
        with self.lock:
            self.frames += 1
            self.row = row
            self.rgb = rgb_bytes
            self.depth = depth_bytes
            self.depth_values = depth
            self.health = row["spatial_status"] if "spatial_status" in row else row["sensor_status"]
            self.metrics = metrics
            if self.recording:
                if not self.recorder.append(observation):
                    self.recording = False

    def set_recording(self, enabled):
        if type(enabled) is not bool:
            raise ValueError("recording state must be boolean")
        with self.lock:
            if enabled and not self.recording:
                self.record_number += 1
                self.recorder = ObservationRecorder(
                    self.root / f"recording-{self.record_number:04d}",
                    {
                        "kind": "private laboratory capture; no labels",
                        "physical_output": False,
                        "alignment": "unverified unless supplied calibration evidence",
                    },
                    **self.recording_options,
                )
            self.recording = enabled

    def snapshot(self):
        with self.lock:
            return {
                "health": self.health,
                "frames": self.frames,
                "row": self.row,
                "summary": self.summary,
                "recording": self.recording,
                "recording_status": self.recorder.status() if self.recorder else None,
                "metrics": self.metrics,
                "has_depth": self.depth is not None,
                "depth_status": "Measured depth; click depth-image pixels (not RGB pixels)"
                if self.depth
                else "Depth unavailable; object distances unknown",
            }

    def serve(self, port):
        dashboard = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def send(self, status, body, kind="application/json"):
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                route = urlsplit(self.path)
                if route.path == "/":
                    payload = json.dumps({"live": True, "rows": [], "summary": {}}, allow_nan=False)
                    page = dashboard_template().replace("/*PAYLOAD*/", payload).encode()
                    self.send(200, page, "text/html; charset=utf-8")
                    return
                if route.path == "/api/state":
                    self.send(
                        200,
                        json.dumps(
                            dashboard.snapshot(), default=json_default, allow_nan=False
                        ).encode(),
                    )
                    return
                if route.path in ("/rgb.jpg", "/depth.png"):
                    with dashboard.lock:
                        data = dashboard.rgb if route.path == "/rgb.jpg" else dashboard.depth
                    self.send(
                        200 if data else 404,
                        data or b"Unavailable",
                        "image/jpeg" if route.path == "/rgb.jpg" else "image/png",
                    )
                    return
                if route.path == "/api/pixel":
                    try:
                        params = parse_qs(route.query)
                        x = int(params["x"][0])
                        y = int(params["y"][0])
                        with dashboard.lock:
                            d = dashboard.depth_values
                            if d is None or not 0 <= x < d.shape[1] or not 0 <= y < d.shape[0]:
                                raise ValueError("pixel unavailable")
                            value = float(d[y, x])
                            value = value if np.isfinite(value) else None
                        self.send(
                            200,
                            json.dumps(
                                {
                                    "x": x,
                                    "y": y,
                                    "axial_depth_m": value,
                                    "scope": "depth camera pixel",
                                }
                            ).encode(),
                        )
                    except (KeyError, ValueError, AttributeError):
                        self.send(400, b'{"error":"pixel unavailable"}')
                    return
                self.send(404, b"{}")

            def do_POST(self):
                if not dashboard.allow_recording:
                    self.send(403, b"{}")
                    return
                host = f"127.0.0.1:{self.server.server_port}"
                if (
                    self.path != "/api/record"
                    or self.headers.get("Host") != host
                    or self.headers.get("Origin") not in (None, "http://" + host)
                ):
                    self.send(403, b"{}")
                    return
                try:
                    length = int(self.headers.get("Content-Length", "0"))
                    if not 0 < length <= 256:
                        raise ValueError("body size")
                    data = json.loads(self.rfile.read(length))
                    if not isinstance(data, dict):
                        raise ValueError("object required")
                    dashboard.set_recording(data["enabled"])
                    self.send(200, json.dumps({"recording": dashboard.recording}).encode())
                except (ValueError, KeyError):
                    self.send(400, b"{}")

        self.server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self.server.server_port

    def close(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
