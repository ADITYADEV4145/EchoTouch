"""Strict startup configuration, including checksummed external references."""

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path

from echotouch.research.intelligence import METHODS, Policy
from echotouch.runtime.contracts import Mode
from echotouch.vision.backend import ModelConfig


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate config key {key}")
        result[key] = value
    return result


def read_json(path):
    if Path(path).stat().st_size > 1048576:
        raise ValueError("configuration size limit")
    return json.loads(
        Path(path).read_text(),
        object_pairs_hook=unique,
        parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x)),
    )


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
class RuntimeConfig:
    schema: int = 1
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
        if type(self.schema) is not int or self.schema != 1:
            raise ValueError("runtime schema1 required")
        object.__setattr__(self, "mode", Mode(self.mode))
        if self.scheduler_method not in METHODS:
            raise ValueError("unknown scheduler method")
        if self.mode == Mode.GUIDANCE:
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
        if self.mode == Mode.LIVE and inp.kind != "live":
            raise ValueError("live mode needs live input")
        if self.mode == Mode.REPLAY and inp.kind not in ("evidence_replay", "rgb_recording"):
            raise ValueError("replay mode needs recording")
        if self.mode == Mode.SIMULATION and inp.kind != "synthetic":
            raise ValueError("simulation requires synthetic input")
        if tx.kind in ("serial", "ble") and self.mode != Mode.BENCH:
            raise PermissionError(
                "real wearable transports are restricted to read-only bench diagnostics"
            )
        if self.mode == Mode.LIVE and tx.kind != "none":
            raise ValueError("live perception mode has no wearable output")
        if tx.kind == "serial" and (not tx.port or tx.address):
            raise ValueError("exact serial port required")
        if tx.kind == "ble" and (not tx.address or tx.device is None):
            raise ValueError("exact bonded BLE peer/device required")
        if tx.kind in ("none", "native") and any(
            v is not None for v in (tx.port, tx.address, tx.device)
        ):
            raise ValueError("unexpected real-device fields")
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
            ):
                raise ValueError("invalid fault scenario")

    @classmethod
    def load(cls, path):
        d = read_json(path)
        for key, kind in (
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
        refs = {self.policy: hashlib.sha256(Path(self.policy).read_bytes()).hexdigest()}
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
                refs[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
        for p in (self.input.model_config, self.input.camera_config, self.input.detection_replay):
            if p:
                refs[p] = hashlib.sha256(Path(p).read_bytes()).hexdigest()
        return refs

    def json(self):
        return asdict(self)

    def checksum(self):
        return hashlib.sha256(
            json.dumps(self.json(), sort_keys=True, allow_nan=False).encode()
        ).hexdigest()
