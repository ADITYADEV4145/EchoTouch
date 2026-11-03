"""Observed/predicted/uncertain events; conditional local suggestions only."""

import math
from dataclasses import dataclass

from echotouch.research.risk import collision_entry_s
from echotouch.vision.contracts import CameraMotion
from echotouch.vision.scene import LocalScene


@dataclass(frozen=True)
class SpatialEvent:
    timestamp_s: float
    kind: str
    evidence: str
    track_id: str | None
    sector: int | None
    ttc_s: float | None = None
    time_to_event_s: float | None = None


class EventEstimator:
    def __init__(self) -> None:
        self.previous: LocalScene | None = None

    def step(self, scene: LocalScene) -> tuple[SpatialEvent, ...]:
        if self.previous is not None and scene.timestamp_s <= self.previous.timestamp_s:
            raise ValueError("event times must strictly increase")
        events = []
        prior = {t.track_id: t for t in self.previous.objects} if self.previous else {}
        if scene.sensor_ok is not True:
            events.append(
                SpatialEvent(
                    scene.timestamp_s,
                    "perception_unavailable",
                    "sensor_failure" if scene.sensor_ok is False else "uncertain",
                    None,
                    None,
                )
            )
        for track in scene.objects:

            def emit(kind: str, evidence: str, ttc: float | None = None, track=track) -> None:
                events.append(
                    SpatialEvent(
                        scene.timestamp_s, kind, evidence, track.track_id, track.sector, ttc
                    )
                )

            if track.track_id not in prior:
                emit("entered_observed_region", "observed")
            if track.distance_m <= 1.5:
                emit("nearby_obstruction", "observed")
                if track.persistence_s >= 1:
                    emit("persistent_obstruction", "observed")
            if (
                track.track_id in prior
                and self.previous is not None
                and 0 < scene.timestamp_s - self.previous.timestamp_s <= 0.6
            ):
                delta = abs(track.distance_m - prior[track.track_id].distance_m)
                if delta > 0.5:
                    emit("rapid_apparent_range_change", "uncertain")
            if (
                scene.motion == CameraMotion.STATIONARY_VERIFIED
                and track.motion_reliable
                and track.velocity_m_s is not None
                and track.depth_std_m <= 0.15
                and track.confidence >= 0.6
                and scene.sensor_ok is True
            ):
                x, z = track.position_m
                vx, vz = track.velocity_m_s
                if x * vx + z * vz < 0:
                    emit("approaching_camera", "predicted")
                if abs(x) > 0.6 and x * vx < 0:
                    when = (math.copysign(0.6, x) - x) / vx
                    if 0 <= when <= 3 and 0 < z + when * vz <= 3:
                        events.append(
                            SpatialEvent(
                                scene.timestamp_s,
                                "crossing_potential_corridor",
                                "predicted",
                                track.track_id,
                                track.sector,
                                time_to_event_s=when,
                            )
                        )
                ttc = collision_entry_s(track.position_m, track.velocity_m_s, 0.6)
                if ttc is not None and ttc <= 3:
                    emit("potential_corridor_intersection", "predicted", ttc)
            elif track.velocity_m_s is not None or scene.motion == CameraMotion.UNKNOWN:
                emit("motion_unverified", "uncertain")
        for region in scene.regions:
            if region.nearest_supported_z_m is None:
                events.append(
                    SpatialEvent(
                        scene.timestamp_s, "depth_region_unknown", "uncertain", None, region.sector
                    )
                )
            elif region.nearest_supported_z_m <= 1.5:
                events.append(
                    SpatialEvent(
                        scene.timestamp_s, "depth_surface_nearby", "observed", None, region.sector
                    )
                )
        self.previous = scene
        return tuple(events)


@dataclass(frozen=True)
class Guidance:
    state: str
    reason: str
    candidate_sector: int | None = None


def suggest(
    scene: LocalScene,
    *,
    body_alignment_verified: bool = False,
    ground_support_verified: bool = False,
) -> Guidance:
    if type(body_alignment_verified) is not bool or type(ground_support_verified) is not bool:
        raise ValueError("guidance evidence must be explicit boolean")
    if scene.sensor_ok is not True or scene.motion != CameraMotion.STATIONARY_VERIFIED:
        return Guidance("unavailable", "perception_or_camera_motion_unverified")
    if not body_alignment_verified or not ground_support_verified:
        return Guidance("unavailable", "body_alignment_and_ground_support_required")
    candidates = [
        r for r in scene.regions if r.valid_fraction >= 0.9 and r.candidate_observed_prefix_m >= 2
    ]
    if not candidates:
        return Guidance("uncertain", "insufficient_observed_space")
    chosen = max(candidates, key=lambda r: (r.candidate_observed_prefix_m, -abs(r.sector - 1.5)))
    return Guidance("candidate", "observed_region_only_not_verified_route", chosen.sector)
