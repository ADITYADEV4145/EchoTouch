"""Depth-to-existing-track/evidence bridge; no live distance authority is installed."""

from collections import deque
from dataclasses import dataclass, replace
from enum import StrEnum

from echotouch.research.intelligence import Candidate, EvidenceFrame
from echotouch.rgbd.association import associate
from echotouch.rgbd.calibration import MountState
from echotouch.rgbd.contracts import Origin, Validator
from echotouch.rgbd.temporal import DistanceFilter
from echotouch.vision.contracts import CameraMotion
from echotouch.vision.tracking import Tracker


class Fallback(StrEnum):
    LIVE_RGBD = "A_live_calibrated_rgbd"
    RECORDED_RGBD = "B_recorded_rgbd_offline"
    RGB_ONLY = "C_rgb_only_metric_unavailable"
    UNAVAILABLE = "D_sensor_unavailable"
    SYNTHETIC = "S_synthetic_test_only"


@dataclass(frozen=True)
class FusionResult:
    fallback: Fallback
    associations: tuple
    distances: tuple
    evidence: EvidenceFrame
    reasons: tuple[str, ...]
    physical_guidance: bool = False
    ground_plane: None = None
    cane_to_camera_transform: None = None


class Fusion:
    def __init__(self, calibration=None):
        self.calibration = calibration
        self.validator = Validator()
        self.tracker = Tracker()
        self.filters = {}
        self.transitions = deque(maxlen=128)
        self.previous = None

    def process(
        self,
        pair,
        detections,
        *,
        now_host_s,
        utc,
        mount=None,
        rgb_available=True,
        frame_timestamp_s=None,
    ):
        mount = mount or MountState()
        if len(detections) > 128:
            raise ValueError("detection capacity exceeded")
        if pair is None:
            level = Fallback.RGB_ONLY if rgb_available else Fallback.UNAVAILABLE
            now = frame_timestamp_s if frame_timestamp_s is not None else now_host_s
            self._clear_tracking()
            return self._result(
                level,
                (),
                (),
                EvidenceFrame(now, str(now), 0, "rgbd-unavailable", "unavailable", None, (), False),
                ("depth_or_pair_unavailable",),
            )
        validation = self.validator.validate(pair.depth, now_host_s)
        now = pair.measurement_s
        origin = pair.depth.source.origin
        reasons = list(validation.reasons)
        if self.calibration:
            reasons.extend(self.calibration.check(pair, mount, utc))
        else:
            reasons.append("calibration_absent")
        if pair.quality != "synced":
            reasons.append("pair_not_synchronized")
        qualified = not reasons and origin != Origin.LIVE
        level = (
            (Fallback.RECORDED_RGBD if origin == Origin.RECORDED else Fallback.SYNTHETIC)
            if qualified
            else Fallback.RGB_ONLY
        )
        if not qualified:
            self._clear_tracking()
            return self._result(
                level,
                (),
                (),
                EvidenceFrame(
                    now,
                    pair.rgb.frame_id,
                    pair.depth.epoch,
                    pair.depth.source.source_id,
                    "unavailable",
                    None,
                    (),
                    False,
                ),
                tuple(dict.fromkeys(reasons)),
            )
        binding = (pair.depth.source, pair.depth.epoch, self.calibration.digest(), pair.clock)
        if getattr(self, "binding", None) != binding:
            self._clear_tracking()
            self.binding = binding
        associations = tuple(
            associate(pair, d, self.calibration, utc=utc, mount=mount) for d in detections
        )
        motion = (
            CameraMotion.STATIONARY_VERIFIED
            if mount.motion == "stationary_verified"
            else CameraMotion.UNKNOWN
        )
        tracks = self.tracker.update(now, tuple(a.box_observation() for a in associations), motion)
        # Tracker emits only qualified metric observations. Identity matching remains
        # conservative/ambiguous-ID rejecting, not a replacement tracker.
        distances = []
        candidates = []
        for track in tracks:
            f = self.filters.setdefault(track.track_id, DistanceFilter())
            # Match the exact camera-relative observation used by the existing tracker.
            a = next(
                a
                for a in associations
                if a.metric_usable
                and a.detection is self.tracker.states[track.track_id].observation.detection
            )
            state = f.update(
                a,
                now,
                binding=(pair.depth.source.source_id, pair.depth.epoch, self.calibration.digest()),
                motion=mount.motion,
            )
            distances.append((track.track_id, state))
            if state.distance_m is not None:
                if state.radial_velocity_m_s is None:
                    track = replace(track, velocity_m_s=None, motion_reliable=False)
                candidates.append(
                    Candidate(track.track_id, track.category, now, track.confidence, track)
                )
        active = set(self.tracker.states)
        self.filters = {k: v for k, v in self.filters.items() if k in active}
        geometry = "synthetic_metric" if origin == Origin.SYNTHETIC else "recorded_validated"
        if not candidates:
            geometry = "unavailable"
        evidence = EvidenceFrame(
            now,
            pair.rgb.frame_id,
            pair.depth.epoch,
            pair.depth.source.source_id,
            geometry,
            self.calibration.calibration_id if geometry != "unavailable" else None,
            tuple(candidates),
            bool(candidates),
        )
        return self._result(
            level,
            associations,
            tuple(distances),
            evidence,
            tuple(dict.fromkeys(r for a in associations for r in a.reasons)),
        )

    def _clear_tracking(self):
        self.tracker = Tracker()
        self.filters.clear()
        self.binding = None

    def reset(self):
        """Explicit renegotiation boundary; source/format changes otherwise latch invalid."""
        self.validator.reset()
        self._clear_tracking()

    def _result(self, level, associations, distances, evidence, reasons):
        if level != self.previous:
            self.transitions.append((evidence.timestamp_s, level))
            self.previous = level
        return FusionResult(level, associations, distances, evidence, reasons)
