"""Lifecycle/health/delivery coordinator behind the existing echotouch.run command."""

import asyncio
import hashlib
import json
import os
import resource
import signal
import threading
import time
import uuid
from collections import Counter, deque
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

from echotouch.evidence import freeze_package
from echotouch.live import Dashboard, LivePipeline
from echotouch.research.intelligence import EvidenceFrame, HapticIntent, HazardEngine, Policy
from echotouch.runtime.config import RuntimeConfig
from echotouch.runtime.contracts import Message, Mode, Stage
from echotouch.runtime.inputs import decode, encode, metric_inputs
from echotouch.runtime.safety import Health, State, Supervisor
from echotouch.runtime.telemetry import TraceLog
from echotouch.sensors.orbbec import Observation, Sample
from echotouch.sensors.stream import RGBStream, process_usage
from echotouch.wearable.cli import build_native
from echotouch.wearable.host import Host
from echotouch.wearable.native import NativeController
from echotouch.wearable.protocol import PATTERNS, Op
from echotouch.wearable.transport import BleLink, Client, NativeLink, SerialLink

PATTERN_NAMES = {"left_obstacle": 1, "right_obstacle": 2, "ahead_obstruction": 3}


class Coordinator:
    def __init__(
        self, config, output, *, activate=False, camera=None, detector=None, log_factory=TraceLog
    ):
        self.config = config
        self.output = Path(output)
        self.activated = activate
        if type(activate) is not bool:
            raise ValueError("explicit operator boolean required")
        if activate and (
            config.transport.kind in ("serial", "ble") or config.mode in (Mode.LIVE, Mode.BENCH)
        ):
            raise PermissionError(
                "real bench transport is read-only; Phase9 operator self-test is separate"
            )
        self.supervisor = Supervisor(config.mode)
        self.references = config.references()
        self.policy = Policy.load(config.policy)
        if config.references() != self.references:
            raise ValueError("configuration changed during loading")
        self.engine = HazardEngine(self.policy, method=config.scheduler_method, auto_ack=False)
        self.camera = camera
        self.detector = detector
        self.pipeline = None
        self.dashboard = None
        self.client = self.core = self.log = None
        self.log_factory = log_factory
        self.stop = threading.Event()
        self.closed = False
        self.reason = None
        self.counts = Counter()
        self.costs = {}
        self.errors = deque(maxlen=128)
        self.clock_ms = 1000
        self.pending_capture_fault = False
        self.previous = None
        self.capture_key = None
        self.last_rgb = None
        self.rgb_unchanged_since = None
        self.health = Health()
        self.summary = {}
        self.frame_number = 0
        self.input_hash = hashlib.sha256()
        self.decisions = hashlib.sha256()
        self.recovery_started = None
        self.recovery = deque(maxlen=4096)
        self.latched_operator = activate
        self.owned_detector = False
        self.owned_camera = False
        self.owns_output = False
        self.original_handlers = {}
        self.run_id = uuid.uuid4().hex
        self.wall_started = time.monotonic()
        self.camera_stats = {}
        self.next_camera_stats = 0
        self.message_index = 0
        self.last_message_id = None

    def now_ms(self):
        return (
            self.clock_ms
            if self.config.input.kind in ("synthetic", "evidence_replay")
            else int(time.monotonic() * 1000)
        )

    def fault(self, reason, now, *, critical=False):
        self.errors.append(reason)
        self.latched_operator = False
        self.health = replace(
            self.health,
            operator=False,
            ack=False if reason in ("delivery_failure", "heartbeat_failure") else self.health.ack,
            controller=False
            if reason in ("delivery_failure", "heartbeat_failure")
            else self.health.controller,
            resources=False if "trace" in reason else self.health.resources,
        )
        self.supervisor.update(self.health, now, critical=(reason,) if critical else ())
        self.counts["fault:" + reason] += 1

    def request_stop(self, reason="operator_shutdown"):
        self.reason = reason
        self.stop.set()

    def _signals(self):
        if threading.current_thread() is threading.main_thread():
            for sig in (signal.SIGINT, signal.SIGTERM):
                self.original_handlers[sig] = signal.getsignal(sig)
                signal.signal(sig, lambda s, f: self.request_stop(signal.Signals(s).name))

    async def startup(self):
        if self.config.references() != self.references:
            raise ValueError("configuration changed before startup")
        self.output.mkdir(parents=True, exist_ok=False, mode=0o700)
        self.owns_output = True
        source_hash = freeze_package(self.output)
        self.summary = {
            "schema": "echotouch.runtime.summary.v1",
            "mode": self.config.mode,
            "run_id": self.run_id,
            "mode_history": [
                {
                    "from": None,
                    "to": self.config.mode,
                    "reason": "operator_selected_config",
                    "host_s": time.monotonic(),
                }
            ],
            "config": self.config.json(),
            "config_sha256": self.config.checksum(),
            "references": self.references,
            "effective_risk_policy": asdict(self.policy),
            "source_sha256": source_hash,
            "physical_output": False,
            "physical_guidance_qualified": False,
            "operator_activation_requested": self.activated,
            "timing_scope": (
                "host CPU durations; synthetic/recorded clocks labeled; "
                "no physical actuation latency"
            ),
        }
        (self.output / "config.json").write_text(json.dumps(self.config.json(), indent=2))
        if (
            self.config.input.kind in ("synthetic", "evidence_replay")
            and self.config.mode != Mode.BENCH
        ):
            total = 0
            with (self.output / "inputs.jsonl").open("x") as stream:
                for i, frame in enumerate(metric_inputs(self.config)):
                    if i >= self.config.max_frames:
                        break
                    data = encode(frame)
                    total += len(data.encode())
                    if total > 67108864:
                        raise ValueError("frozen input byte limit")
                    stream.write(data)
                    self.input_hash.update(data.encode())
        self._signals()
        self.log = self.log_factory(self.output / "trace.jsonl", self.config.logging)
        tx = self.config.transport
        if tx.kind != "none":
            if tx.kind == "native":
                self.core = NativeController(build_native(self.output / "core.so"))
                link = NativeLink(self.core, clock=self.now_ms)
            elif tx.kind == "serial":
                link = SerialLink(tx.port)
            else:
                link = BleLink(tx.address)
            self.client = Client(link, Host(expected_device=tx.device), clock=self.now_ms)
            caps = await self.client.open()
            if tx.kind == "native" and not caps.flags & 1:
                raise PermissionError("native controller must be dry-run")
            self.summary["controller"] = {
                "device": caps.device,
                "boot": caps.boot,
                "session": caps.session,
                "firmware": caps.duration_ms,
                "dry_run": bool(caps.flags & 1),
            }
        if self.config.input.kind in ("live", "rgb_recording"):
            if self.detector is None:
                from echotouch.vision.backend import IsolatedDetector, ModelConfig, ReplayDetector

                if self.config.input.detection_replay:
                    # bounded iterator, file lifetime owned by coordinator
                    self.replay_stream = Path(self.config.input.detection_replay).open()
                    self.detector = ReplayDetector(
                        json.loads(line)["perception"] for line in self.replay_stream
                    )
                else:
                    self.detector = IsolatedDetector(
                        ModelConfig.load(Path(self.config.input.model_config))
                    )
                self.owned_detector = True
            self.summary["model"] = getattr(self.detector, "provenance", {})
            self.pipeline = LivePipeline(self.detector, hazard_policy=self.policy)
            self.pipeline.hazard_engine.auto_ack = False
        if self.config.input.kind == "live":
            if self.camera is None:
                from argparse import Namespace

                from echotouch.camera import source

                self.camera = source(
                    Namespace(
                        camera_config=Path(self.config.input.camera_config),
                        duration=self.config.duration_s,
                    )
                )
                self.owned_camera = True
            if not isinstance(self.camera, RGBStream) and self.owned_camera:
                raise ValueError("coordinated live path currently requires managed RGBStream")
            if hasattr(self.camera, "queue"):
                self.camera.queue.on_drop = self.capture_drop
            self.camera.start()
        if self.config.dashboard:
            self.dashboard = Dashboard(self.output, self.summary)
            self.dashboard.enable_images = False
            self.dashboard.allow_recording = False
            self.summary["dashboard_port"] = self.dashboard.serve(self.config.dashboard_port)
        self.supervisor.transition(
            State.DIAGNOSTIC, 0, ("startup_complete_no_guidance_permission",)
        )

    def capture_drop(self, event):
        if not self.log or self.log.closed:
            return
        event_id = self.run_id + ":drop:" + str(time.monotonic_ns())
        message = Message(
            event_id,
            None,
            "camera_queue",
            "echotouch.runtime.drop.v1",
            Stage.FRAME,
            event.reported_host_s,
            "host_monotonic",
            event.host_s if event.host_s is not None else event.reported_host_s,
            self.config.max_age_s,
            "dropped",
            reasons=(event.reason,),
            host_emitted_ns=time.monotonic_ns(),
        )
        if not self.log.submit(
            {
                "schema": "echotouch.runtime.drop.v1",
                "message": message.json(),
                "drop": asdict(event),
                "physical_output": False,
            }
        ):
            self.pending_capture_fault = True
            self.stop.set()

    def _measure(self, name, ns):
        self.costs.setdefault(name, deque(maxlen=4096)).append(ns / 1e6)

    async def _stop_output(self):
        if self.client and self.client.host.state != "disconnected":
            try:
                await self.client.command(Op.STOP_ALL)
            except Exception:
                await self.client.close()

    def message(self, stage, frame, status, *, duration=0, queue_ns=0, reasons=()):
        root = f"{self.run_id}:{self.frame_number}:{frame.source}:{frame.epoch}:{frame.frame_id}"
        identity = root + ":" + stage + ":" + str(self.message_index)
        self.message_index += 1
        parent = self.last_message_id
        self.last_message_id = identity
        return Message(
            identity,
            parent,
            frame.source,
            "echotouch.runtime." + stage + ".v1",
            stage,
            frame.timestamp_s,
            "simulation"
            if self.config.input.kind in ("synthetic", "evidence_replay")
            else ("recorded" if self.config.input.kind == "rgb_recording" else "host_monotonic"),
            frame.timestamp_s,
            self.config.max_age_s,
            status,
            duration,
            queue_ns,
            tuple(reasons),
            time.monotonic_ns(),
        )

    def _injections(self, index):
        return {f["kind"] for f in self.config.faults if f["frame"] == index}

    async def process(self, frame, *, observation=None):
        start = time.perf_counter_ns()
        index = self.frame_number
        injected = self._injections(index)
        messages = []
        self.message_index = 0
        self.last_message_id = None
        reasons = []
        queue_ns = 0
        row = None
        pipeline_ns = 0
        observation_validation_ns = 0
        if not isinstance(frame, EvidenceFrame):
            self.fault("malformed_observation", self.now_ms() / 1000, critical=True)
            await self._stop_output()
            return
        if self.config.input.kind in ("synthetic", "evidence_replay"):
            self.clock_ms = max(self.clock_ms, 1000 + int(frame.timestamp_s * 1000))
        if self.previous is not None and frame.timestamp_s <= self.previous:
            reasons.append("time_disorder")
        self.previous = max(frame.timestamp_s, self.previous or 0)
        capture_key = (frame.source, frame.epoch, frame.frame_id)
        if self.capture_key == capture_key:
            reasons.append("repeated_frame_identity")
        if self.capture_key is not None and self.capture_key[:2] != capture_key[:2]:
            self.last_rgb = self.rgb_unchanged_since = None
        self.capture_key = capture_key
        if "malformed" in injected:
            reasons.append("malformed_observation")
        if "frozen" in injected:
            reasons.append("frozen_source")
        if "camera_loss" in injected:
            frame = replace(frame, sensor_available=False)
        if "missing_depth" in injected:
            frame = replace(frame, geometry="unavailable", calibration_id=None)
        if "empty" in injected:
            frame = replace(frame, candidates=())
        if observation is not None:
            stamps = [s.host_s for s in (observation.rgb, observation.depth) if s is not None]
            age = (time.monotonic() - min(stamps)) if self.config.input.kind == "live" else 0
            queue_ns = int(max(0, age) * 1e9)
            if not stamps or not 0 <= age < self.config.max_age_s:
                reasons.append("stale_before_inference")
            if observation.rgb is not None:
                fingerprint = hashlib.sha256(observation.rgb.image.tobytes()).hexdigest()
                if fingerprint == self.last_rgb:
                    if (
                        self.rgb_unchanged_since is not None
                        and frame.timestamp_s - self.rgb_unchanged_since
                        >= self.config.frozen_window_s
                    ):
                        reasons.append("suspected_frozen_pixels")
                else:
                    self.rgb_unchanged_since = frame.timestamp_s
                self.last_rgb = fingerprint
            observation_validation_ns = time.perf_counter_ns() - start
            if not reasons:
                pstart = time.perf_counter_ns()
                row = self.pipeline.process(observation)
                pipeline_ns = time.perf_counter_ns() - pstart
                self._measure("perception_scene_block", pipeline_ns)
                frame = EvidenceFrame.rgb(row["perception"], observation.epoch)
                if row["perception"]["status"] != "ok":
                    reasons.append("inference_unavailable")
                if (
                    self.config.input.kind == "live"
                    and time.monotonic() - min(stamps) >= self.config.max_age_s
                ):
                    reasons.append("stale_after_inference")
        if "slow_inference" in injected:
            reasons.append("simulated_inference_deadline")
        if "resources" in injected:
            reasons.append("low_resources")
        if "excessive_alerts" in injected:
            reasons.append("candidate_capacity_exceeded")
        if self.log.progress[3]:
            reasons.append("trace_writer_failed")
        controller = self.client is not None and self.client.host.state != "disconnected"
        h = Health(
            camera=frame.sensor_available,
            depth=(observation.depth is not None)
            if observation
            else frame.geometry != "unavailable",
            calibration=frame.geometry == "synthetic_metric",
            inference="inference_unavailable" not in reasons,
            tracks=all(c.confidence >= self.policy.min_confidence for c in frame.candidates),
            fresh=not reasons,
            controller=controller,
            ack=controller and not self.supervisor.latched,
            operator=self.latched_operator,
            firmware_watchdog=bool(self.core) and controller and not self.supervisor.latched,
            resources="low_resources" not in reasons,
        )
        self.health = h
        if not h.camera:
            reasons.append("camera_unavailable")
            if self.recovery_started is None:
                self.recovery_started = frame.timestamp_s
        elif self.recovery_started is not None:
            self.recovery.append(frame.timestamp_s - self.recovery_started)
            self.recovery_started = None
        critical = tuple(
            x
            for x in reasons
            if x
            in (
                "time_disorder",
                "malformed_observation",
                "trace_writer_failed",
                "haptic_queue_full",
            )
        )
        self.supervisor.update(h, frame.timestamp_s, critical=critical)
        if reasons or not h.camera:
            self.latched_operator = False
        h = replace(h, operator=self.latched_operator)
        self.health = h
        permit = self.supervisor.virtual_allowed(replace(h, operator=self.latched_operator))
        frame = replace(frame, controller_available=permit, timing_available=not reasons)
        if not permit:
            await self._stop_output()
        # LivePipeline already called the same Phase8 engine for RGB. Geometry is
        # unavailable there, so no independently accepted metric output is possible.
        hazard = row["hazard_intelligence"] if row else self.engine.step(frame)
        self._measure("observation_to_decision", time.perf_counter_ns() - start)
        if observation is not None:
            self._measure("host_receive_to_observation", queue_ns + observation_validation_ns)
        messages.extend(
            [
                self.message(
                    Stage.FRAME,
                    frame,
                    "validated" if not reasons else "rejected",
                    queue_ns=queue_ns,
                    reasons=reasons,
                ),
                self.message(
                    Stage.OBSERVATION,
                    frame,
                    "available" if h.camera else "unavailable",
                    queue_ns=queue_ns,
                ),
                self.message(
                    Stage.PERCEPTION,
                    frame,
                    "model" if row else "bypassed_simulated_measurements",
                    duration=row.get("timing_ns", {}).get("inference_ns", 0) if row else 0,
                ),
                self.message(
                    Stage.SCENE,
                    frame,
                    "tracks_available" if frame.candidates else "empty",
                    duration=row.get("timing_ns", {}).get("rgb_tracking_ns", 0) if row else 0,
                ),
                self.message(
                    Stage.EVIDENCE, frame, hazard["status"], duration=hazard.get("processing_ns", 0)
                ),
            ]
        )
        accepted = {
            d.get("intent_id") for d in hazard["delivery"] if d["state"] == "virtual_accepted"
        }
        deliveries = []
        for raw in hazard["intents"]:
            intent = HapticIntent(**raw)
            messages.append(
                self.message(
                    Stage.INTENT,
                    frame,
                    "local_virtual_acceptance" if intent.intent_id in accepted else "refused",
                )
            )
            if intent.intent_id not in accepted:
                continue
            if not permit or self.config.transport.kind != "native":
                raise PermissionError("supervisor/transport refused unsupported output")
            entry = {
                "intent_id": intent.intent_id,
                "hazard_ids": intent.hazard_ids,
                "state": "not_sent",
                "packet_hex": None,
                "ack": None,
            }
            decision_done = time.perf_counter_ns()
            entry["decision_host_ns"] = time.monotonic_ns()
            try:
                if "disconnect" in injected:
                    self.client.link.connected = False
                if "controller_reset" in injected:
                    old = self.core
                    self.core = NativeController(self.output / "core.so", boot=2)
                    self.client.link.core = self.core
                    old.close()
                if self.client.host.state != "enabled":
                    enable = await self.client.command(Op.ENABLE)
                    if enable.op != Op.COMMAND_ACK:
                        raise RuntimeError("enable_refused")
                if "queue_full" in injected:
                    self.client.link.queue.extend([b"bounded injected response"] * 4)
                if "lost_ack" in injected:
                    self.client.link.drop_ack = True
                if self.now_ms() - int(1000 + frame.timestamp_s * 1000) > 200:
                    raise TimeoutError("expired_intent")
                pattern = PATTERN_NAMES[intent.pattern]
                packet = self.client.host.command(
                    Op.START_PATTERN,
                    self.now_ms(),
                    source_ms=self.now_ms(),
                    pattern=pattern,
                    priority=intent.urgency,
                    duration_ms=min(int(intent.max_duration_s * 1000), PATTERNS[pattern][1]),
                )
                sent = time.perf_counter_ns()
                entry["packet_hex"] = packet.hex()
                entry["command_host_ns"] = time.monotonic_ns()
                self._measure("decision_to_command", sent - decision_done)
                ack = await self.client.exchange(packet)
                self._measure("command_to_ack", time.perf_counter_ns() - sent)
                entry["ack"] = asdict(ack)
                entry["ack_host_ns"] = time.monotonic_ns()
                ok = ack.op == Op.COMMAND_ACK and ack.value in (0, 1)
                entry["state"] = "native_acknowledged" if ok else "native_refused"
                entry["feedback"] = self.engine.feedback(intent.intent_id, frame.timestamp_s, ok)
            except Exception as exc:
                entry["state"] = "delivery_failed"
                entry["error"] = type(exc).__name__ + ":" + str(exc)
                entry["feedback"] = self.engine.feedback(intent.intent_id, frame.timestamp_s, False)
                self.fault("delivery_failure", frame.timestamp_s, critical=True)
                await self._stop_output()
            deliveries.append(entry)
            self.counts[entry["state"]] += 1
            messages.extend(
                [
                    self.message(Stage.COMMAND, frame, entry["state"]),
                    self.message(Stage.ACK, frame, entry["state"]),
                ]
            )
        if permit and not accepted and self.client:
            try:
                if self.client.host.state == "enabled":
                    await self.client.command(Op.HEARTBEAT, source_ms=self.now_ms())
            except Exception:
                self.fault("heartbeat_failure", frame.timestamp_s, critical=True)
                await self._stop_output()
        self.frame_number += 1
        self.counts["frames"] += 1
        self.counts["rejected_frames"] += bool(reasons)
        for reason in reasons:
            self.counts["drop:" + reason] += 1
        messages.append(
            self.message(
                Stage.HEALTH, frame, self.supervisor.state, reasons=self.supervisor.reasons
            )
        )
        wall = time.monotonic()
        if self.camera and wall >= self.next_camera_stats:
            self.camera_stats = self.camera.snapshot()
            self.next_camera_stats = wall + 1
        telemetry = {
            "capture_fps": self.camera_stats.get("capture_fps"),
            "processed_observation_fps": self.frame_number / max(wall - self.wall_started, 0.001),
            "inference_fps": self.counts["model_frames"] / max(wall - self.wall_started, 0.001),
            "tracked_objects": len(frame.candidates),
            "hazard_candidates": len(hazard["hazards"]),
            "alert_intents": len(hazard["intents"]),
            "connection": self.client.host.state if self.client else "not_connected",
            "transport": self.config.transport.kind,
            "model_latency_ns": row.get("timing_ns", {}).get("inference_ns") if row else None,
            "fault_history": list(self.supervisor.history)[-16:],
        }
        self.counts["model_frames"] += bool(row and row["perception"]["status"] == "ok")
        record = {
            "schema": "echotouch.runtime.trace.v1",
            "correlation_id": messages[0].identity.rsplit(":", 1)[0],
            "messages": [m.json() for m in messages],
            "health": asdict(self.health),
            "telemetry": telemetry,
            "safety_state": self.supervisor.state,
            "reasons": reasons,
            "injected_faults": sorted(injected),
            "fault_detection_software_ns": time.perf_counter_ns() - start if injected else None,
            "hazard": hazard,
            "delivery": deliveries,
            "physical_output": False,
            "input_queue": self.camera.queue.snapshot()
            if self.camera and hasattr(self.camera, "queue")
            else {"capacity": 1, "depth": 0},
            "perception": row.get("perception") if row else None,
            "pipeline_timings_ns": row.get("timing_ns") if row else None,
            "logging": self.log.snapshot(),
            "process": process_usage(os.getpid()),
        }
        logical = {
            "frame": frame.frame_id,
            "state": self.supervisor.state,
            "reasons": reasons,
            "decisions": [
                {k: d.get(k) for k in ("intent_id", "state", "packet_hex")} for d in deliveries
            ],
        }
        self.decisions.update(json.dumps(logical, sort_keys=True).encode())
        if not self.log.submit(record):
            self.fault("trace_backpressure_or_failure", frame.timestamp_s, critical=True)
            await self._stop_output()
        self._measure("frame_to_completed_software_step", time.perf_counter_ns() - start + queue_ns)
        if self.dashboard:
            with self.dashboard.lock:
                self.dashboard.row = {
                    "runtime": {
                        k: record[k]
                        for k in (
                            "safety_state",
                            "health",
                            "reasons",
                            "delivery",
                            "input_queue",
                            "logging",
                            "process",
                            "telemetry",
                        )
                    },
                    "physical_output": False,
                }
                self.dashboard.health = self.supervisor.state
                self.dashboard.frames = self.frame_number
                self.dashboard.metrics = {
                    "runtime": self.dashboard.row["runtime"],
                    "frames": self.frame_number,
                }
        return record

    async def close(self):
        if self.closed:
            return
        self.closed = True
        self.stop.set()
        if self.client:
            try:
                await self.client.close()
            except Exception as exc:
                self.errors.append("cleanup_controller:" + type(exc).__name__)
        for name, item in (
            ("core", self.core),
            ("detector", self.detector),
            ("replay_stream", getattr(self, "replay_stream", None)),
            ("camera", self.camera),
            ("dashboard", self.dashboard),
        ):
            if item is not None and hasattr(item, "close"):
                try:
                    item.close()
                except Exception as exc:
                    self.errors.append("cleanup_" + name + ":" + type(exc).__name__)
        if self.camera and hasattr(self.camera, "queue"):
            self.camera.queue.discard(reason="shutdown_discard")
        if self.pending_capture_fault:
            self.errors.append("capture_trace_failure")
            self.supervisor.update(
                self.health, self.now_ms() / 1000, critical=("capture_trace_failure",)
            )
        if self.log and not self.log.close():
            self.errors.append("trace_incomplete")
            self.supervisor.update(
                self.health, self.now_ms() / 1000, critical=("trace_incomplete",)
            )
        self.supervisor.transition(
            State.SHUTDOWN, self.now_ms() / 1000, (self.reason or "run_complete",)
        )
        for sig, previous in self.original_handlers.items():
            signal.signal(sig, previous)
        self.original_handlers.clear()

    async def execute(self):
        try:
            await self.startup()
            started = time.monotonic()
            if self.config.mode == Mode.BENCH:
                if not self.client:
                    raise ValueError("bench requires transport")
                response = await self.client.command(Op.DEVICE_STATUS)
                self.summary["bench_status"] = asdict(response)
            elif self.config.input.kind in ("synthetic", "evidence_replay"):
                with (self.output / "inputs.jsonl").open() as inputs:
                    for line in inputs:
                        frame = decode(json.loads(line))
                        if (
                            self.stop.is_set()
                            or self.frame_number >= self.config.max_frames
                            or time.monotonic() - started >= self.config.duration_s
                        ):
                            break
                        await self.process(frame)
                        await asyncio.sleep(0)
            else:
                if self.config.input.kind == "rgb_recording":
                    from echotouch.sensors.recording import replay

                    path = Path(self.config.input.path)
                    if path.is_file():
                        from echotouch.vision.recording import PNGRecording

                        png = PNGRecording(path)
                        self.summary["recording"] = png.metadata
                        recording = (
                            Observation(
                                Sample(f.rgb, f.timestamp_s, i, None),
                                Sample(f.depth_m.copy(), f.timestamp_s, i, None, 1.0),
                                1,
                                "offline_registered_recording",
                                "recording_registration_declared",
                                0,
                                "recorded_rgb",
                            )
                            for i, f in enumerate(png)
                        )
                    else:
                        recording = iter(replay(path))
                while (
                    not self.stop.is_set()
                    and self.frame_number < self.config.max_frames
                    and time.monotonic() - started < self.config.duration_s
                ):
                    try:
                        observation = self.camera.read()[0] if self.camera else next(recording)
                    except TimeoutError:
                        if self.camera and not self.camera.available():
                            changed = self.health.camera
                            self.health = replace(self.health, camera=False, operator=False)
                            self.latched_operator = False
                            now = time.monotonic()
                            self.supervisor.update(self.health, now)
                            if changed:
                                event = Message(
                                    self.run_id + ":camera-health",
                                    None,
                                    "camera",
                                    "echotouch.runtime.health.v1",
                                    Stage.HEALTH,
                                    now,
                                    "host_monotonic",
                                    now,
                                    self.config.max_age_s,
                                    "unavailable",
                                    reasons=("camera_unavailable",),
                                    host_emitted_ns=time.monotonic_ns(),
                                )
                                if not self.log.submit(
                                    {
                                        "schema": "echotouch.runtime.health.v1",
                                        "message": event.json(),
                                        "physical_output": False,
                                    }
                                ):
                                    self.fault("trace_failure", now, critical=True)
                            if self.dashboard:
                                self.dashboard.invalidate(
                                    "camera_unavailable", self.camera.snapshot()
                                )
                            await self._stop_output()
                        await asyncio.sleep(0.001)
                        continue
                    except StopIteration:
                        break
                    if not isinstance(observation, Observation) or observation.rgb is None:
                        self.fault("malformed_observation", time.monotonic(), critical=True)
                        break
                    frame = EvidenceFrame(
                        observation.rgb.host_s,
                        str(observation.rgb.sequence),
                        observation.epoch,
                        "RGB",
                        "unavailable",
                        None,
                        (),
                        True,
                    )
                    await self.process(frame, observation=observation)
                    await asyncio.sleep(0)
            self.summary["duration_s"] = time.monotonic() - started
        except Exception as exc:
            self.errors.append(type(exc).__name__ + ":" + str(exc))
            self.supervisor.update(
                self.health, self.now_ms() / 1000, critical=("runtime_exception",)
            )
        finally:
            await self.close()
        self.summary.update(
            frames=self.frame_number,
            counts=dict(self.counts),
            errors=list(self.errors),
            safety_history=list(self.supervisor.history),
            final_state=self.supervisor.state,
            inputs_sha256=self.input_hash.hexdigest(),
            logical_decision_sha256=self.decisions.hexdigest(),
            log=self.log.snapshot() if self.log else None,
            camera=self.camera.snapshot()
            if self.camera and hasattr(self.camera, "snapshot")
            else None,
            latency_ms={
                k: {
                    "n": len(v),
                    "p50": float(np.percentile(v, 50)),
                    "p95": float(np.percentile(v, 95)),
                    "p99": float(np.percentile(v, 99)),
                }
                for k, v in self.costs.items()
                if v
            },
            sensor_recovery_s=list(self.recovery),
            command_to_physical_motor_ms=None,
            camera_to_actuation_ms=None,
        )
        duration = self.summary.get("duration_s", 0)
        self.summary["processed_observation_fps"] = self.frame_number / max(duration, 0.001)
        self.summary["model_processing_fps"] = self.counts["model_frames"] / max(duration, 0.001)
        self.summary["peak_rss_raw"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        self.summary["rss_units"] = "bytes macOS / KiB Linux; peak, not current memory stability"
        self.summary["success"] = (
            not self.errors
            and bool(self.frame_number or self.config.mode == Mode.BENCH)
            and bool(self.log and self.log.complete)
        )
        if self.owns_output:
            (self.output / "summary.json").write_text(
                json.dumps(self.summary, indent=2, allow_nan=False)
            )
        return self.summary


def run_config(args):
    config = RuntimeConfig.load(args.runtime_config)
    if args.output is None:
        raise ValueError("new output directory required")
    return asyncio.run(
        Coordinator(config, args.output, activate=getattr(args, "activate", False)).execute()
    )
