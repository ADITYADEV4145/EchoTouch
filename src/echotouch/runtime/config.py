"""Strict startup configuration, including checksummed external references."""

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path

from echotouch.jsonio import read_json as read_json
from echotouch.jsonio import unique as unique
from echotouch.research.intelligence import METHODS, Policy
from echotouch.runtime.contracts import Mode
from echotouch.vision.backend import ModelConfig


def reference_sha(path, maximum=1048576):
    path = Path(path)
    if path.stat().st_size > maximum:
        raise ValueError("reference byte limit")
    digest = hashlib.sha256()
    total = 0
    with path.open("rb") as stream:
        while True:
            data = stream.read(min(1048576, maximum - total + 1))
            if not data:
                break
            total += len(data)
            if total > maximum:
                raise ValueError("reference grew past byte limit")
            digest.update(data)
    return digest.hexdigest()


@dataclass(frozen=True)
class InputConfig:
    kind: str = "synthetic"
    scenario: str = "approaching"
    seed: int = 10100
    path: str | None = None
    camera_config: str | None = None
    model_config: str | None = None
    detection_replay: str | None = None


@dataclass(frozen=True)
class TransportConfig:
    kind: str = "none"
    port: str | None = None
    address: str | None = None
    device: int | None = None


@dataclass(frozen=True)
class LogConfig:
    capacity: int = 64
    max_event_bytes: int = 262144
    max_bytes: int = 33554432
    close_timeout_s: float = 2


@dataclass(frozen=True)
class IntegrationConfig:
    transport_capacity: int = 1
    transport_timeout_s: float = 0.1
    supervisor_period_s: float = 0.02
    profile: str | None = None
    health_profile: str | None = None
    geometry: str | None = None
    evidence_paths: tuple = ()
    physical_bench_output: bool = False

    def __post_init__(self):
        if (
            type(self.transport_capacity) is not int
            or not 1 <= self.transport_capacity <= 4
            or any(
                type(v) not in (int, float) or not math.isfinite(v)
                for v in (self.transport_timeout_s, self.supervisor_period_s)
            )
            or not 0.01 <= self.transport_timeout_s <= 0.15
            or not 0.005 <= self.supervisor_period_s <= 0.05
            or type(self.physical_bench_output) is not bool
            or len(self.evidence_paths) > 16
        ):
            raise ValueError("invalid integration bounds")
        if self.physical_bench_output:
            raise PermissionError(
                "Physical bench blocked: electrical/cutoff acceptance missing; no JSON override"
            )
        object.__setattr__(self, "evidence_paths", tuple(self.evidence_paths))


@dataclass(frozen=True)
class RuntimeConfig:
    schema: int = 1
    integration: IntegrationConfig = field(default_factory=IntegrationConfig)
    mode: Mode = Mode.SIMULATION
    input: InputConfig = field(default_factory=InputConfig)
    transport: TransportConfig = field(default_factory=TransportConfig)
    logging: LogConfig = field(default_factory=LogConfig)
    policy: str = "configs/phase8/policy.json"
    scheduler_method: str = "risk_gated"
    duration_s: float = 8
    max_frames: int = 300
    max_age_s: float = 0.25
    frozen_window_s: float = 1
    dashboard: bool = False
    dashboard_port: int = 8765
    faults: tuple = ()

    def __post_init__(self):
        if type(self.schema) is not int or self.schema not in (1, 2):
            raise ValueError("runtime schema1 or2 required")
        object.__setattr__(self, "mode", Mode(self.mode))
        if self.scheduler_method not in METHODS:
            raise ValueError("unknown scheduler method")
        if self.schema == 2 and self.mode not in (
            Mode.SIMULATION,
            Mode.REPLAY,
            Mode.LIVE_RGB_DIAGNOSTIC,
            Mode.LIVE_RGBD_DIAGNOSTIC,
            Mode.HAPTIC_BENCH_TEST,
            Mode.INTEGRATED_BENCH_TEST,
            Mode.VALIDATED_GUIDANCE,
        ):
            raise ValueError("schema2 requires an explicit seven-mode contract")
        if self.schema == 1 and self.mode not in (
            Mode.SIMULATION,
            Mode.REPLAY,
            Mode.LIVE,
            Mode.BENCH,
            Mode.INTEGRATED,
            Mode.GUIDANCE,
        ):
            raise ValueError("new mode names require schema2")
        if self.schema == 1 and self.integration != IntegrationConfig():
            raise ValueError("integration options require schema2")
        if self.mode in (Mode.GUIDANCE, Mode.VALIDATED_GUIDANCE):
            raise PermissionError(
                "Physical guidance unqualified: depth, electrical, wearable and study gates open"
            )
        if (
            type(self.dashboard) is not bool
            or type(self.max_frames) is not int
            or not 1 <= self.max_frames <= 12000
        ):
            raise ValueError("invalid dashboard/frame bounds")
        if (
            not all(
                type(v) in (int, float) and math.isfinite(v)
                for v in (self.duration_s, self.max_age_s, self.frozen_window_s)
            )
            or not 0 < self.duration_s <= 3600
            or not 0.01 <= self.max_age_s <= 0.25
            or not 0.2 <= self.frozen_window_s <= 5
            or type(self.dashboard_port) is not int
            or not 0 <= self.dashboard_port <= 65535
        ):
            raise ValueError("invalid timing/port")
        log = self.logging
        if (
            any(type(v) is not int for v in (log.capacity, log.max_event_bytes, log.max_bytes))
            or not 1 <= log.capacity <= 256
            or not 4096 <= log.max_event_bytes <= 524288
            or log.capacity * log.max_event_bytes > 16777216
            or not log.max_event_bytes <= log.max_bytes <= 268435456
            or type(log.close_timeout_s) not in (int, float)
            or not 0.1 <= log.close_timeout_s <= 5
        ):
            raise ValueError("invalid bounded logging configuration")
        inp = self.input
        tx = self.transport
        if inp.kind not in (
            "synthetic",
            "evidence_replay",
            "rgb_recording",
            "live",
        ) or tx.kind not in ("none", "native", "serial", "ble"):
            raise ValueError("unknown input/transport")
        from echotouch.research.scenarios import FAMILIES

        if inp.kind == "synthetic" and inp.scenario not in FAMILIES:
            raise ValueError("unknown synthetic scenario")
        if type(inp.seed) is not int or not 0 <= inp.seed < 2**32:
            raise ValueError("invalid seed")
        if self.mode.bench and inp.kind != "synthetic":
            raise ValueError("haptic-only bench cannot start a camera")
        if self.mode.live and inp.kind != "live":
            raise ValueError("live mode needs live input")
        if self.mode == Mode.REPLAY and inp.kind not in ("evidence_replay", "rgb_recording"):
            raise ValueError("replay mode needs recording")
        if self.mode == Mode.SIMULATION and inp.kind != "synthetic":
            raise ValueError("simulation requires synthetic input")
        if tx.kind in ("serial", "ble") and not (
            self.mode.bench or (self.schema == 2 and self.mode.integrated)
        ):
            raise PermissionError(
                "real wearable transports are restricted to read-only bench diagnostics"
            )
        if self.mode.live and tx.kind != "none":
            raise ValueError("live perception mode has no wearable output")
        if tx.kind == "serial" and (not tx.port or tx.address):
            raise ValueError("exact serial port required")
        if tx.kind == "ble" and (not tx.address or tx.device is None):
            raise ValueError("exact bonded BLE peer/device required")
        if tx.kind in ("none", "native") and any(
            v is not None for v in (tx.port, tx.address, tx.device)
        ):
            raise ValueError("unexpected real-device fields")
        if (
            self.schema == 2
            and self.mode.integrated
            and inp.kind not in ("synthetic", "evidence_replay", "rgb_recording", "live")
        ):
            raise ValueError("integrated bench requires explicit input")
        if (
            self.schema == 2
            and self.mode.integrated
            and inp.kind != "live"
            and tx.kind in ("serial", "ble")
        ):
            raise PermissionError("offline observations cannot attach a physical controller")
        if inp.kind in ("evidence_replay", "rgb_recording") and not inp.path:
            raise ValueError("replay path required")
        if inp.kind == "live" and (not inp.camera_config or not inp.model_config):
            raise ValueError("explicit camera and model configs required")
        if inp.kind not in ("live", "rgb_recording") and any(
            (inp.camera_config, inp.model_config, inp.detection_replay)
        ):
            raise ValueError("synthetic metric input cannot claim RGB/model inference")
        if inp.kind == "rgb_recording" and not (inp.model_config or inp.detection_replay):
            raise ValueError("recording needs explicit model or detection replay")
        if self.faults and inp.kind not in ("synthetic", "evidence_replay"):
            raise ValueError("injection only allowed on explicit simulated inputs")
        allowed = {
            "depth_unavailable",
            "calibration_invalid",
            "corrupt_frame",
            "cpu_overload",
            "memory_pressure",
            "stale_packet",
            "duplicate_packet",
            "scheduler_overload",
            "emergency_disable",
            "process_termination",
            "camera_loss",
            "missing_depth",
            "slow_inference",
            "frozen",
            "empty",
            "malformed",
            "disconnect",
            "lost_ack",
            "controller_reset",
            "resources",
            "excessive_alerts",
            "queue_full",
        }
        for f in self.faults:
            if (
                set(f) != {"frame", "kind"}
                or type(f["frame"]) is not int
                or f["frame"] < 0
                or f["kind"] not in allowed
                or (
                    self.schema == 1
                    and f["kind"]
                    in {
                        "depth_unavailable",
                        "calibration_invalid",
                        "corrupt_frame",
                        "cpu_overload",
                        "memory_pressure",
                        "stale_packet",
                        "duplicate_packet",
                        "scheduler_overload",
                        "emergency_disable",
                        "process_termination",
                    }
                )
            ):
                raise ValueError("invalid fault scenario")

    @classmethod
    def load(cls, path):
        d = read_json(path)
        for key, kind in (
            ("integration", IntegrationConfig),
            ("input", InputConfig),
            ("transport", TransportConfig),
            ("logging", LogConfig),
        ):
            if key in d:
                d[key] = kind(**d[key])
        if "faults" in d:
            d["faults"] = tuple(d["faults"])
        c = cls(**d)
        c.references()
        return c

    def references(self):
        refs = {self.policy: reference_sha(self.policy)}
        policy = Policy(**read_json(self.policy))
        if self.max_age_s > policy.max_age_s:
            raise ValueError("runtime must not relax hazard freshness")
        if self.input.model_config:
            read_json(self.input.model_config)
            ModelConfig.load(Path(self.input.model_config))
        if self.input.camera_config:
            read_json(self.input.camera_config)
            from argparse import Namespace

            from echotouch.camera import settings

            _, stream, _ = settings(
                Namespace(camera_config=Path(self.input.camera_config), duration=self.duration_s)
            )
            from echotouch.sensors.stream import RGBStream

            RGBStream(None, **stream)
        if self.input.path:
            path = Path(self.input.path)
            if not path.is_file():
                path = path / "manifest.json"
            if path.exists():
                refs[str(path)] = reference_sha(
                    path, 67108864 if self.input.kind == "evidence_replay" else 1048576
                )
        for p in (self.input.model_config, self.input.camera_config, self.input.detection_replay):
            if p:
                refs[p] = reference_sha(
                    p,
                    67108864
                    if p == self.input.detection_replay or p in self.integration.evidence_paths
                    else 1048576,
                )
        if self.schema == 2:
            for p in (
                self.integration.profile,
                self.integration.health_profile,
                self.integration.geometry,
                *self.integration.evidence_paths,
            ):
                if p:
                    refs[p] = reference_sha(
                        p,
                        67108864
                        if p == self.input.detection_replay or p in self.integration.evidence_paths
                        else 1048576,
                    )
        if self.integration.health_profile:
            from echotouch.runtime.reliability import HealthProfile

            HealthProfile.load(self.integration.health_profile)
        return refs

    def json(self):
        value = asdict(self)
        if self.schema == 1:
            value.pop("integration")
        return value

    def checksum(self):
        return hashlib.sha256(
            json.dumps(self.json(), sort_keys=True, allow_nan=False).encode()
        ).hexdigest()
