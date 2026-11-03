"""One deterministic RGB-D observation stream into scene, A/B/C and virtual wrists."""

import math
from dataclasses import asdict, replace
from time import perf_counter_ns

from echotouch.input import Frame
from echotouch.research.events import Snapshot, Track
from echotouch.research.scheduling import EventScheduler
from echotouch.tactile import Preferences, VirtualWrist, dispatch
from echotouch.vision.contracts import CameraModel, CameraMotion, Detection
from echotouch.vision.navigation import EventEstimator, suggest
from echotouch.vision.pipeline import PerceptionPipeline
from echotouch.vision.scene import LocalScene, SceneBuilder


def scheduler_input(scene: LocalScene, camera: CameraModel) -> Snapshot:
    """Include detector-independent depth surfaces; IDs denote view evidence.

    Depth surfaces can overlap detector objects. They are separate evidence, not
    additional labeled physical actors. Unknown-motion IDs never span camera epochs.
    """
    mapping = {
        name: "vehicle" for name in ("car", "truck", "bus", "train", "bicycle", "motorcycle")
    }
    mapping.update(
        {name: "furniture" for name in ("chair", "couch", "bed", "bench", "dining table")}
    )
    tracks = [
        replace(
            t,
            category=mapping.get(
                t.category,
                t.category if t.category in {"person", "vehicle", "furniture"} else "obstacle",
            ),
        )
        for t in scene.objects
    ]
    for region in scene.regions:
        z = region.nearest_supported_z_m
        if z is None or scene.sensor_ok is False:
            continue
        # Choose a bearing inside both the sector and actual camera FOV.
        fov_left = math.degrees(math.atan(-camera.cx / camera.fx))
        fov_right = math.degrees(math.atan((camera.width - 1 - camera.cx) / camera.fx))
        left = max((-90, -30, 0, 30)[region.sector], fov_left)
        right = min((-30, 0, 30, 90)[region.sector], fov_right)
        angle = math.radians((left + right) / 2)
        tracks.append(
            Track(
                f"depth-{scene.frame_id}-{region.sector}",
                (z * math.tan(angle), z),
                scene.timestamp_s,
                confidence=min(0.75, region.valid_fraction),
                depth_std_m=0.15,
                persistence_s=0,
                category="obstacle",
                motion_reliable=False,
            )
        )
    return Snapshot(
        scene.timestamp_s,
        tuple(tracks),
        "camera_motion" if scene.motion == CameraMotion.UNKNOWN else "unknown",
        scene.sensor_ok,
    )


class SpatialRuntime:
    def __init__(self, camera: CameraModel, preferences: Preferences | None = None) -> None:
        preferences = preferences or Preferences()
        self.camera = camera
        self.perception = PerceptionPipeline(camera)
        self.builder = SceneBuilder(camera)
        self.events = EventEstimator()
        self.schedulers = {key: EventScheduler(key, preferences.scheduler()) for key in "ABC"}
        self.wrists = {key: VirtualWrist(preferences) for key in "ABC"}
        self.previous_source_unavailable = False

    def fail(self, now: float, reason: str) -> dict:
        """Explicit offline failure callback; never claims a physical stop deadline."""
        if not math.isfinite(now) or now < 0 or now <= self.perception.tracker.previous_s:
            raise ValueError("failure time must follow observations")
        if not isinstance(reason, str) or not reason:
            raise ValueError("failure reason required")
        systems = {}
        for key, scheduler in self.schedulers.items():
            decision = scheduler.step(Snapshot(now, (), "camera_motion", False))
            messages = dispatch(self.wrists[key], (), now, health_unknown=True)
            systems[key] = {
                "scheduler": asdict(decision),
                "transport": messages,
                "motors": self.wrists[key].state_at(now),
            }
        self.perception.tracker.states.clear()
        self.perception.tracker.previous_s = now
        self.builder.memory.clear()
        self.builder.previous_s = now
        self.builder.previous_motion = CameraMotion.UNKNOWN
        self.events.previous = None
        self.previous_source_unavailable = True
        return {
            "timestamp_s": now,
            "state": "unavailable",
            "reason": reason,
            "systems": systems,
            "clock_scope": "offline callback time, not a physical latency guarantee",
        }

    def step(
        self,
        frame: Frame,
        detections: tuple[Detection, ...],
        *,
        source_ok: bool | None,
        motion: CameraMotion = CameraMotion.UNKNOWN,
    ) -> dict:
        result = self.perception.process(frame, detections, source_ok=source_ok, motion=motion)
        timing = {"depth_association_ns": result.depth_ns, "tracking_ns": result.tracking_ns}
        stage_start = perf_counter_ns()
        scene = self.builder.build(frame, result, motion)
        timing["scene_ns"] = perf_counter_ns() - stage_start
        stage_start = perf_counter_ns()
        events = self.events.step(scene)
        timing["spatial_reasoning_ns"] = perf_counter_ns() - stage_start
        snapshot = scheduler_input(scene, self.camera)
        systems = {}
        approaching = {e.track_id for e in events if e.kind == "approaching_camera"}
        unavailable = scene.sensor_ok is not True
        newly_unavailable = unavailable and not self.previous_source_unavailable
        for key, scheduler in self.schedulers.items():
            stage_start = perf_counter_ns()
            decision = scheduler.step(snapshot)
            timing[f"risk_{key}_ns"] = scheduler.last_risk_ns
            timing[f"scheduling_{key}_ns"] = (
                perf_counter_ns() - stage_start - scheduler.last_risk_ns
            )
            wrist = self.wrists[key]
            transport = dispatch(
                wrist,
                () if unavailable else decision.cues,
                frame.timestamp_s,
                health_unknown=newly_unavailable or decision.health == "sensor_unknown",
                approaching_ids=frozenset(approaching),
                camera_motion=motion == CameraMotion.UNKNOWN,
            )
            if unavailable:
                transport.extend(
                    {"cue": asdict(c), "reason": "source_health_unverified"} for c in decision.cues
                )
            systems[key] = {
                "scheduler": asdict(decision),
                "transport": transport,
                "motors": wrist.state_at(frame.timestamp_s),
                "motor_timeline": [asdict(p) for p in wrist.simulator.events],
            }
        self.previous_source_unavailable = unavailable
        return {
            "timestamp_s": frame.timestamp_s,
            "detections": [asdict(d) for d in detections],
            "box_depth": [asdict(o) for o in result.observations],
            "scene": asdict(scene),
            "events": [asdict(e) for e in events],
            "guidance": asdict(suggest(scene)),
            "snapshot": asdict(snapshot),
            "systems": systems,
            "post_detection_ns": result.processing_ns,
            "timing_ns": timing,
        }
