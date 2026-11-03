"""Bounded recorded/mock edge pipeline. CPU timing and virtual time remain separate."""

import math
from collections import deque
from dataclasses import asdict, dataclass
from time import perf_counter_ns

import numpy as np

from echotouch.edge.motion import RGBDMotion, compensated_velocity
from echotouch.edge.wire import Op
from echotouch.research.scheduling import EventScheduler
from echotouch.spatial_runtime import scheduler_input
from echotouch.tactile import Preferences, VirtualWrist, dispatch
from echotouch.vision.contracts import CameraMotion
from echotouch.vision.depth import estimate_box
from echotouch.vision.navigation import EventEstimator, suggest
from echotouch.vision.pipeline import PerceptionResult
from echotouch.vision.scene import SceneBuilder
from echotouch.vision.tracking import Tracker


@dataclass(frozen=True)
class Envelope:
    frame: object
    captured_host_ms: int
    sequence: int


class LatestQueue:
    def __init__(self, capacity=2):
        if type(capacity) is not int or not 1 <= capacity <= 8:
            raise ValueError("queue capacity 1..8")
        self.items = deque(maxlen=capacity)
        self.dropped = 0
        self.previous = -1

    def put(self, envelope):
        if type(envelope.sequence) is not int or envelope.sequence <= self.previous:
            raise ValueError("frame sequence disorder")
        self.previous = envelope.sequence
        if len(self.items) == self.items.maxlen:
            self.dropped += 1
        self.items.append(envelope)

    def latest(self):
        if not self.items:
            return None
        self.dropped += len(self.items) - 1
        result = self.items.pop()
        self.items.clear()
        return result


class EdgeRuntime:
    """Synchronous inference with post-call deadline enforcement, NOT preemptive timeout.

    Actual target needs an independent worker/process watchdog and physical timer. A
    blocked inference call cannot invoke this supervisor; host/device leases must run
    independently. Motion estimates are diagnostic until body alignment is validated.
    """

    def __init__(
        self, camera, detector, host, link, clock_ms, *, algorithm="C", inference_limit_ms=100
    ):
        self.camera, self.detector, self.host, self.link = camera, detector, host, link
        self.clock_ms, self.limit = clock_ms, inference_limit_ms
        self.tracker, self.builder = Tracker(), SceneBuilder(camera)
        self.motion, self.events = RGBDMotion(camera), EventEstimator()
        self.scheduler = EventScheduler(algorithm, Preferences().scheduler())
        self.wrist = VirtualWrist()
        self.positions = {}
        self.last_frame_s = -math.inf
        self.state = "initializing"

    def fail(self, reason):
        self.state = reason
        self.positions.clear()
        self.tracker.states.clear()
        self.builder.memory.clear()
        self.motion.previous = None
        self.motion.failed(reason)
        self.host.fail(self.clock_ms(), reason)
        return {
            "state": reason,
            "guidance": "unavailable",
            "motors_stopped": not self.link.wrist.mask,
            "hardware": "simulated",
        }

    def step(self, envelope):
        timing = {}

        def measured(name, fn):
            start = perf_counter_ns()
            value = fn()
            timing[name] = perf_counter_ns() - start
            return value

        frame = envelope.frame
        now = self.clock_ms()
        if not 0 <= now - envelope.captured_host_ms < 250 or frame.timestamp_s <= self.last_frame_s:
            return self.fail("stale_or_disordered_frame")
        self.last_frame_s = frame.timestamp_s
        try:
            start_ms = self.clock_ms()
            detections = measured("detector_total_ns", lambda: self.detector.detect(frame.rgb))
            timing.update(getattr(self.detector, "last_timings", {}))
            if (
                self.clock_ms() - start_ms > self.limit
                or timing["detector_total_ns"] > self.limit * 1e6
            ):
                return self.fail("inference_deadline_exceeded")
            if not 0 <= self.clock_ms() - envelope.captured_host_ms < 250:
                return self.fail("post_inference_stale")
            valid = np.isfinite(frame.depth_m) & (frame.depth_m > 0.15) & (frame.depth_m <= 8)
            if valid.mean() < 0.5:
                return self.fail("invalid_depth_coverage")
            observations = measured(
                "depth_association_ns",
                lambda: tuple(estimate_box(frame, d, self.camera) for d in detections),
            )
            tracks = measured(
                "tracking_ns",
                lambda: self.tracker.update(frame.timestamp_s, observations, CameraMotion.UNKNOWN),
            )
            motion = measured(
                "ego_motion_ns",
                lambda: self.motion.update(frame.rgb, frame.depth_m, frame.timestamp_s),
            )
            compensated = {}
            positions = {}
            for key, state in self.tracker.states.items():
                if state.last_s != frame.timestamp_s or state.observation.position_m is None:
                    continue
                xyz = state.observation.position_m
                positions[key] = (xyz, frame.timestamp_s, motion.epoch)
                if key in self.positions:
                    prior, when, epoch = self.positions[key]
                    if epoch == motion.epoch:
                        v = compensated_velocity(prior, xyz, motion, frame.timestamp_s - when)
                        if v is not None:
                            compensated[key] = v.tolist()
            self.positions = positions
            # Recorded/mock source has explicit healthy status after coverage check;
            # geometry accuracy and body alignment remain unverified.
            from echotouch.research.events import Snapshot

            result = PerceptionResult(
                Snapshot(frame.timestamp_s, tracks, "camera_motion", True), observations, 0
            )
            scene = measured(
                "scene_ns", lambda: self.builder.build(frame, result, CameraMotion.UNKNOWN)
            )
            events = measured("spatial_reasoning_ns", lambda: self.events.step(scene))
            snapshot = scheduler_input(scene, self.camera)
            step = measured("risk_and_scheduling_ns", lambda: self.scheduler.step(snapshot))
            timing["risk_scoring_ns"] = self.scheduler.last_risk_ns
            timing["alert_scheduling_ns"] = (
                timing["risk_and_scheduling_ns"] - self.scheduler.last_risk_ns
            )
            messages = measured(
                "haptic_arbitration_ns",
                lambda: dispatch(
                    self.wrist,
                    step.cues,
                    frame.timestamp_s,
                    health_unknown=step.health == "sensor_unknown",
                    camera_motion=True,
                ),
            )
            sent = []
            now = self.clock_ms()
            self.host.tick(now)
            if self.host.state == "disconnected":
                return self.fail(self.host.reason)
            if self.host.state == "disarmed":
                self.host.issue(Op.ARM, now, envelope.captured_host_ms)
                self.link.deliver(self.host, now)
            for message in messages:
                if message["reason"] == "emitted":
                    ok = measured(
                        "transport_serialization_and_mock_ns",
                        lambda message=message: self.host.issue(
                            Op.ALERT,
                            now,
                            envelope.captured_host_ms,
                            message["pattern"],
                            amplitude=int(self.wrist.preferences.camera_motion_intensity * 127),
                        ),
                    )
                    actuated = measured("mock_ack_ns", lambda: self.link.deliver(self.host, now))
                    sent.append(
                        {
                            "pattern": message["pattern"],
                            "accepted_for_send": ok,
                            "firmware_result": self.host.last_result,
                            "actuated": bool(ok and actuated),
                        }
                    )
            if (not sent or not any(s["actuated"] for s in sent)) and self.host.pending is None:
                self.host.issue(Op.HEARTBEAT, now, envelope.captured_host_ms)
                self.link.deliver(self.host, now)
            if self.host.state == "disconnected":
                return self.fail(self.host.reason)
            self.state = "degraded_camera_body_alignment_unverified"
            if any(s["firmware_result"] == 9 for s in sent):
                self.state = "degraded_wrist_rate_limited"
            return {
                "state": self.state,
                "timestamp_s": frame.timestamp_s,
                "captured_host_ms": envelope.captured_host_ms,
                "finished_host_ms": self.clock_ms(),
                "timing_ns": timing,
                "detections": len(detections),
                "tracks": len(tracks),
                "motion": {
                    "state": motion.state,
                    "epoch": motion.epoch,
                    "confidence_heuristic": motion.confidence,
                },
                "compensated_velocity_current_camera_m_s": compensated,
                "guidance": asdict(suggest(scene)),
                "events": len(events),
                "scheduler": asdict(step),
                "delivery": messages,
                "wire": sent,
                "native_motor_mask": self.link.wrist.mask,
                "hardware": "simulated",
            }
        except Exception as exc:
            return self.fail(f"pipeline_failure:{type(exc).__name__}")


class TimedDetector:
    """Same model/preprocessing/decoding; disjoint CPU timestamps."""

    def __init__(self, detector):
        self.detector = detector
        self.last_timings = {}

    def detect(self, rgb):
        from echotouch.vision.detector import decode, preprocess

        d = self.detector
        start = perf_counter_ns()
        tensor, ratio = preprocess(rgb)
        pre = perf_counter_ns()
        raw = d.session.run(None, {d.input_name: tensor})[0]
        inferred = perf_counter_ns()
        result = decode(raw, rgb.shape[:2], ratio, d.threshold)
        end = perf_counter_ns()
        self.last_timings = {
            "preprocessing_ns": pre - start,
            "inference_ns": inferred - pre,
            "decode_ns": end - inferred,
        }
        return result
