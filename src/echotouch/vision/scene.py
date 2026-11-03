"""Current-view polar depth evidence and bounded, explicitly framed object history."""

import math
from collections import deque
from dataclasses import dataclass

import numpy as np

from echotouch.config import Config
from echotouch.input import Frame
from echotouch.perception import supported_minimum
from echotouch.research.events import Track
from echotouch.vision.contracts import CameraModel, CameraMotion
from echotouch.vision.pipeline import PerceptionResult


@dataclass(frozen=True)
class ViewCell:
    sector: int
    forward_start_m: float
    forward_end_m: float
    evidence: str  # sampled_prefix / sampled_surface / unknown; never a safe volume


@dataclass(frozen=True)
class Region:
    sector: int
    nearest_supported_z_m: float | None
    valid_fraction: float
    candidate_observed_prefix_m: float


@dataclass(frozen=True)
class TracePoint:
    timestamp_s: float
    frame_id: str
    position_m: tuple[float, float]


@dataclass(frozen=True)
class ObjectHistory:
    track_id: str
    samples: tuple[TracePoint, ...]


@dataclass(frozen=True)
class LocalScene:
    timestamp_s: float
    frame_id: str
    motion: CameraMotion
    sensor_ok: bool | None
    objects: tuple[Track, ...]
    regions: tuple[Region, ...]
    occupancy: tuple[ViewCell, ...]
    history: tuple[ObjectHistory, ...]
    calibration_id: str = "unverified"
    coordinate_semantics: str = "camera right/forward meters; no world or cane frame"


class SceneBuilder:
    def __init__(self, camera: CameraModel) -> None:
        self.camera = camera
        self.memory: dict[str, deque] = {}
        self.previous_s = -math.inf
        self.previous_motion = CameraMotion.UNKNOWN
        self.epoch = 0

    def build(
        self, frame: Frame, result: PerceptionResult, motion: CameraMotion = CameraMotion.UNKNOWN
    ) -> LocalScene:
        if frame.timestamp_s <= self.previous_s or frame.timestamp_s != result.snapshot.timestamp_s:
            raise ValueError("scene timestamps must align and strictly increase")
        if frame.depth_m.shape != (self.camera.height, self.camera.width):
            raise ValueError("scene calibration resolution mismatch")
        if not isinstance(motion, CameraMotion):
            raise ValueError("explicit camera motion required")
        if (
            motion == CameraMotion.UNKNOWN
            or self.previous_motion != motion
            or frame.timestamp_s - self.previous_s > 0.6
            or result.snapshot.sensor_ok is False
        ):
            self.epoch += 1
        self.previous_s = frame.timestamp_s
        self.previous_motion = motion
        frame_id = f"camera-epoch-{self.epoch}"
        self.memory = {
            k: samples
            for k, samples in self.memory.items()
            if frame.timestamp_s - samples[-1].timestamp_s <= 2
        }
        for track in result.snapshot.tracks:
            if track.track_id not in self.memory:
                if len(self.memory) >= 128:
                    oldest = min(self.memory, key=lambda k: self.memory[k][-1].timestamp_s)
                    del self.memory[oldest]
                self.memory[track.track_id] = deque(maxlen=16)
            self.memory[track.track_id].append(
                TracePoint(frame.timestamp_s, frame_id, track.position_m)
            )
        bearings = np.degrees(
            np.arctan((np.arange(self.camera.width) - self.camera.cx) / self.camera.fx)
        )
        sectors = np.searchsorted((-30, 0, 30), bearings, side="right")
        regions, cells = [], []
        for sector in range(4):
            columns = np.flatnonzero(sectors == sector)
            near, fraction = supported_minimum(
                frame.depth_m[:, columns], frame.confidence[:, columns], Config()
            )
            if result.snapshot.sensor_ok is False:
                near = None
            prefix = max(0.0, min(4.0, near - 0.3)) if near is not None else 0.0
            regions.append(Region(sector, near, fraction, prefix))
            for index in range(8):
                start, end = index * 0.5, (index + 1) * 0.5
                state = "unknown"
                if near is not None:
                    if end <= prefix:
                        state = "sampled_prefix"
                    elif start <= near < end:
                        state = "sampled_surface"
                cells.append(ViewCell(sector, start, end, state))
        return LocalScene(
            frame.timestamp_s,
            frame_id,
            motion,
            result.snapshot.sensor_ok,
            result.snapshot.tracks,
            tuple(regions),
            tuple(cells),
            tuple(ObjectHistory(k, tuple(v)) for k, v in sorted(self.memory.items())),
            calibration_id=self.camera.calibration_id,
        )
