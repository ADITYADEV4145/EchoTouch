"""Version1 diagnostic RGB observations built around the existing conservative Tracker."""

import hashlib
import math
import time
from collections import deque
from dataclasses import asdict, dataclass

import numpy as np

from echotouch.vision.contracts import CameraMotion, Detection
from echotouch.vision.depth import BoxObservation
from echotouch.vision.rgb_motion import ImageMotion, RGBMotion
from echotouch.vision.tracking import Tracker, iou


@dataclass(frozen=True)
class RGBTrack:
    track_id: str
    category: str
    box_xyxy: tuple[float, float, float, float]
    confidence_raw: float
    first_s: float
    last_seen_s: float
    observation_age_s: float
    lifetime_s: float
    hits: int
    missed_frames: int
    confirmed: bool
    visible: bool
    association_uncertainty_heuristic: float
    trajectory: tuple
    relative_image_velocity_px_s: tuple[float, float] | None
    log_area_rate_s: float | None
    motion_status: str
    tracking_stability_heuristic: float = 0.0
    distance_m: None = None
    velocity_m_s: None = None
    ttc_s: None = None

    def __post_init__(self):
        if any(value is not None for value in (self.distance_m, self.velocity_m_s, self.ttc_s)):
            raise ValueError("RGB tracks cannot contain metric distance/velocity/TTC")


@dataclass(frozen=True)
class RGBObservation:
    schema: str
    frame_id: int
    frame_timestamp_s: float
    timestamp_kind: str
    inference_timestamp_s: float
    input_source: str
    model: dict
    execution_provider: str
    status: str
    detections: tuple[Detection, ...]
    tracks: tuple[RGBTrack, ...]
    image_motion: ImageMotion
    events: tuple[dict, ...]
    sensor_available: bool
    image_shape: tuple = ()
    input_sha256: str = ""
    camera_diagnostics: dict | None = None
    inference_available: bool = True
    depth_available: bool = False
    metric_geometry_available: bool = False
    physical_hazard_output: bool = False
    uncertainty: str = "raw detection confidence and association/flow heuristics; uncalibrated"

    def __post_init__(self):
        if (
            self.schema != "echotouch.rgb.v1"
            or self.frame_id < 0
            or not all(
                math.isfinite(t) for t in (self.frame_timestamp_s, self.inference_timestamp_s)
            )
            or len(self.detections) > 128
            or len(self.tracks) > 128
            or self.depth_available
            or self.metric_geometry_available
            or self.physical_hazard_output
        ):
            raise ValueError("invalid diagnostic-only RGB observation")


class RGBScene:
    def __init__(self):
        self.tracker = Tracker()
        self.motion = RGBMotion()
        self.history = {}
        self.last_timings = {}

    def unavailable(self, observation, provenance, reason):
        self.__init__()
        sample = observation.rgb
        return asdict(
            RGBObservation(
                "echotouch.rgb.v1",
                sample.sequence,
                sample.host_s,
                sample.clock_domain,
                time.monotonic(),
                observation.input_kind,
                provenance,
                provenance.get("selected_provider", "test_or_none"),
                reason,
                (),
                (),
                ImageMotion("unavailable"),
                (),
                True,
                image_shape=tuple(sample.image.shape),
                input_sha256=hashlib.sha256(np.ascontiguousarray(sample.image)).hexdigest(),
                inference_available=False,
            )
        )

    def update(self, observation, detections, provenance, status="ok", inference_finished=None):
        start = time.perf_counter_ns()
        sample = observation.rgb
        now = sample.host_s
        motion = self.motion.update(sample.image, now, detections)
        moved = time.perf_counter_ns()
        old = dict(self.tracker.states)
        if status != "ok" or motion.status == "fast_pan_abstained":
            self.tracker.states.clear()
        if status != "ok":
            detections = ()
        boxes = tuple(BoxObservation(d, None, None, 0, 0, "depth_unavailable") for d in detections)
        self.tracker.update(now, boxes, CameraMotion.UNKNOWN)
        events, tracks = [], []
        keys = set(self.tracker.states)
        for key in old.keys() - keys:
            events.append({"kind": "exit", "track_id": key, "reason": "expired_or_reset"})
        for key, state in self.tracker.states.items():
            visible = state.last_s == now
            prior = self.history.get(key)
            trajectory = deque(prior["trajectory"] if prior else (), maxlen=32)
            hits = (prior["hits"] if prior else 0) + int(visible)
            misses = 0 if visible else (prior["misses"] + 1 if prior else 1)
            box = state.observation.detection.box_xyxy
            uncertainty = 1.0
            velocity, expansion, motion_status = None, None, "unavailable"
            if visible:
                candidates = sorted(
                    (
                        iou(box, s.observation.detection.box_xyxy)
                        for s in old.values()
                        if s.observation.detection.category == state.observation.detection.category
                    ),
                    reverse=True,
                )
                if key in old and candidates:
                    uncertainty = max(
                        1 - candidates[0],
                        1
                        - min(
                            1, (candidates[0] - (candidates[1] if len(candidates) > 1 else 0)) / 0.1
                        ),
                    )
                if trajectory and motion.shift_px is not None and uncertainty < 0.7:
                    when, prior_box = trajectory[-1]
                    dt = now - when
                    if 0 < dt <= 0.5 and prior is not None and prior["misses"] == 0:
                        center = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
                        previous = (
                            (prior_box[0] + prior_box[2]) / 2,
                            (prior_box[1] + prior_box[3]) / 2,
                        )
                        velocity = tuple(
                            (c - p - shift) / dt
                            for c, p, shift in zip(center, previous, motion.shift_px, strict=True)
                        )
                        area = (box[2] - box[0]) * (box[3] - box[1])
                        old_area = (prior_box[2] - prior_box[0]) * (prior_box[3] - prior_box[1])
                        expansion = math.log(area / old_area) / dt
                        motion_status = "relative_image_evidence_uncalibrated"
                trajectory.append((now, box))
                if not prior:
                    events.append({"kind": "entry", "track_id": key})
                elif prior["misses"]:
                    events.append({"kind": "reappearance", "track_id": key})
            confirmed = (
                hits >= 3
                and now - state.first_s >= 0.1
                and visible
                and uncertainty < 0.7
                and state.observation.detection.confidence >= 0.5
            )
            tracks.append(
                RGBTrack(
                    key,
                    state.observation.detection.category,
                    box,
                    state.observation.detection.confidence,
                    state.first_s,
                    state.last_s,
                    now - state.last_s,
                    now - state.first_s,
                    hits,
                    misses,
                    confirmed,
                    visible,
                    uncertainty,
                    tuple(trajectory),
                    velocity,
                    expansion,
                    motion_status,
                    tracking_stability_heuristic=hits
                    / (hits + (prior.get("total_misses", 0) if prior else 0) + int(not visible)),
                )
            )
            self.history[key] = {
                "trajectory": trajectory,
                "hits": hits,
                "misses": misses,
                "total_misses": (prior.get("total_misses", 0) if prior else 0) + int(not visible),
            }
        self.history = {k: v for k, v in self.history.items() if k in keys}
        ended = time.perf_counter_ns()
        self.last_timings = {"rgb_motion_ns": moved - start, "rgb_tracking_ns": ended - moved}
        return asdict(
            RGBObservation(
                "echotouch.rgb.v1",
                sample.sequence,
                now,
                sample.clock_domain,
                inference_finished if inference_finished is not None else time.monotonic(),
                observation.input_kind,
                provenance,
                provenance.get("selected_provider", "test_or_none"),
                status,
                tuple(detections),
                tuple(tracks),
                motion,
                tuple(events),
                True,
                image_shape=tuple(sample.image.shape),
                input_sha256=hashlib.sha256(np.ascontiguousarray(sample.image)).hexdigest(),
                inference_available=status == "ok",
            )
        )
