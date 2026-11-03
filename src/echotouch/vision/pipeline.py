"""Registered RGB-D + image detections to existing A/B/C Snapshot contracts."""

from dataclasses import dataclass
from time import perf_counter_ns

import numpy as np

from echotouch.input import Frame
from echotouch.research.events import Snapshot
from echotouch.vision.contracts import CameraModel, CameraMotion, Detection
from echotouch.vision.depth import BoxObservation, estimate_box
from echotouch.vision.tracking import Tracker


@dataclass(frozen=True)
class PerceptionResult:
    snapshot: Snapshot
    observations: tuple[BoxObservation, ...]
    processing_ns: int
    depth_ns: int = 0
    tracking_ns: int = 0


class PerceptionPipeline:
    def __init__(self, camera: CameraModel, max_tracks: int = 128) -> None:
        self.camera = camera
        self.tracker = Tracker(max_tracks)

    def process(
        self,
        frame: Frame,
        detections: tuple[Detection, ...],
        *,
        source_ok: bool | None = None,
        motion: CameraMotion = CameraMotion.UNKNOWN,
    ) -> PerceptionResult:
        start = perf_counter_ns()
        if source_ok is not None and type(source_ok) is not bool:
            raise ValueError("source_ok must be a boolean or None")
        if not isinstance(motion, CameraMotion):
            raise ValueError("camera motion must be explicit")
        if len(detections) > self.tracker.capacity:
            raise ValueError("detection count exceeds tracker capacity")
        if frame.depth_m.shape != (self.camera.height, self.camera.width):
            raise ValueError("frame resolution does not match camera calibration")
        depth_start = perf_counter_ns()
        observations = tuple(estimate_box(frame, d, self.camera) for d in detections)
        depth_ns = perf_counter_ns() - depth_start
        valid = np.isfinite(frame.depth_m) & (frame.depth_m > 0) & (frame.confidence >= 0.5)
        # Coverage can refute source health; it cannot by itself prove it. Even
        # explicit true does not establish stereo accuracy, calibration or RF health.
        health = False if float(valid.mean()) < 0.5 else source_ok
        tracking_start = perf_counter_ns()
        tracks = self.tracker.update(
            frame.timestamp_s,
            observations if health is not False else (),
            motion if health is not False else CameraMotion.UNKNOWN,
        )
        tracking_ns = perf_counter_ns() - tracking_start
        if health is False:
            tracks = ()
        snapshot = Snapshot(
            frame.timestamp_s,
            tracks,
            "unknown" if motion == CameraMotion.STATIONARY_VERIFIED else "camera_motion",
            health,
        )
        return PerceptionResult(
            snapshot, observations, perf_counter_ns() - start, depth_ns, tracking_ns
        )
