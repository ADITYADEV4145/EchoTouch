"""Schema2 extensions of the existing Coordinator, not a second orchestration loop."""

import asyncio
import hashlib
import json
import os
import sys
import time
from dataclasses import asdict, replace

from echotouch.runtime.contracts import Mode
from echotouch.runtime.delivery import DeliveryWorker
from echotouch.runtime.ledger import latency_summary
from echotouch.runtime.readiness import startup_report


class IntegrationSupport:
    def init_integration(self):
        self.health_monitor = None
        self.urgent_stop_task = None
        self.delivery_worker = None
        self.supervisor_task = None
        self.last_source_host_s = None
        self.supervisor_ticks = 0
        self.delivery_marks = []
        self.abstract_digest = hashlib.sha256()
        self.latest_decision_ns = None
        self.last_causal_id = None
        self.controller_caps = None
        self.controller_status = None
        self._supervisor_fault = None
        self.processing_marks = {}
        if self.config.schema == 2:
            from echotouch.wristband.cli import build_native
            from echotouch.wristband.host import Host
            from echotouch.wristband.native import NativeController
            from echotouch.wristband.transport import BleLink, SerialLink

            self.native_factory = NativeController
            self.host_factory = Host
            self.native_builder = build_native
            self.serial_factory = SerialLink
            self.ble_factory = BleLink

    def preflight_integration(self):
        if self.config.schema != 2:
            return
        report = startup_report(self.config)
        self.summary["startup_report"] = report
        (self.output / "startup.json").write_text(json.dumps(report, indent=2))
        if self.config.mode == Mode.LIVE_RGBD_DIAGNOSTIC:
            raise PermissionError(
                "Live RGB-D blocked: Astra failure and missing unit/calibration acceptance"
            )

    async def start_integration(self):
        if self.config.schema != 2:
            return
        status = None
        if self.client:
            from echotouch.wristband.protocol import Op

            status = await self.client.command(Op.GET_STATUS)
            self.controller_status = status
            if self.controller_caps.duration_ms != 1500:
                raise PermissionError("v4 firmware required")
            self.health = replace(
                self.health,
                controller=True,
                ack=True,
                firmware_watchdog=bool(self.core),
                bench_capable=bool(self.core and status.flags & 1),
                emergency=bool(status.flags & 16),
                operator=self.latched_operator,
            )
        self.summary["startup_report"] = startup_report(
            self.config, caps=self.controller_caps, status=status, camera=self.camera
        )
        (self.output / "startup.json").write_text(
            json.dumps(self.summary["startup_report"], indent=2)
        )
        if self.config.integration.health_profile:
            from echotouch.runtime.health_monitor import HealthMonitor

            self.health_monitor = HealthMonitor(self, self.config.integration.health_profile)
            await self.health_monitor.sample()
            self.health_monitor.task = asyncio.create_task(
                self.health_monitor.run(), name="echotouch-host-health"
            )
        self.delivery_worker = DeliveryWorker(self)
        self.delivery_worker.start()
        self.supervisor_task = asyncio.create_task(
            self.supervise_integration(), name="echotouch-supervisor"
        )

    async def supervise_integration(self):
        while not self.stop.is_set():
            await asyncio.sleep(self.config.integration.supervisor_period_s)
            if self.stop.is_set():
                break
            self.supervisor_ticks += 1
            cause = None
            if self.health_monitor:
                monitor = self.health_monitor
                if (
                    monitor.task.done()
                    or not monitor.latest
                    or time.monotonic() - monitor.latest["monotonic_s"]
                    > monitor.profile.interval_s * 3
                ):
                    cause = "health_monitor_stale"
            if self.log and self.log.progress[3]:
                cause = "trace_writer_failed"
            if self.client and self.health.controller and self.client.host.state == "disconnected":
                cause = "controller_disconnected"
            if self.config.input.kind == "live" and self.last_source_host_s is not None:
                if time.monotonic() - self.last_source_host_s >= self.config.max_age_s:
                    self.health = replace(self.health, fresh=False, operator=False)
                    self.latched_operator = False
                    self.supervisor.update(self.health, time.monotonic())
                    cause = "source_freshness_expired"
            if self.delivery_worker and self.delivery_worker.task.done():
                cause = "delivery_worker_failed"
            if cause and cause != self._supervisor_fault:
                self._supervisor_fault = cause
                self.fault(cause, time.monotonic(), critical=cause != "source_freshness_expired")
                await self._stop_output()

    async def deliver_job(self, job):
        from echotouch.wristband.protocol import PATTERNS, Op, Packet

        frame, intent, entry = job.frame, job.intent, job.entry
        marks = {
            "T0": None,
            "T1": None,
            "T2": None,
            "T3": None,
            "T4": entry["decision_host_ns"],
            "T5": job.enqueued_ns,
            "T6": None,
            "T7": None,
            "T8": None,
        }
        try:
            if (
                time.monotonic_ns() - job.enqueued_ns
            ) / 1e9 > self.config.integration.transport_timeout_s:
                raise TimeoutError("haptic_queue_expired")
            if (
                self.stop.is_set()
                or not self.supervisor.virtual_allowed(self.health)
                or self.config.transport.kind != "native"
            ):
                raise PermissionError("authoritative supervisor revoked virtual output")
            if intent is not None and not self.health.evidence:
                raise PermissionError("hazard evidence no longer current")
            if not self.core or not self.controller_caps.flags & 1:
                raise PermissionError("integrated output requires native dry-run firmware")
            if self.now_ms() - job.source_ms > 200:
                raise TimeoutError("source_expired_before_transport")
            if intent is None:
                if self.client.host.state == "enabled":
                    marks["T6"] = time.monotonic_ns()
                    ack = await self.client.command(Op.HEARTBEAT, source_ms=job.source_ms)
                    marks["T7"] = time.monotonic_ns()
                    if ack.op != Op.ACK or ack.flags & 8:
                        raise ConnectionError("heartbeat refused")
                    entry["state"] = "heartbeat_acknowledged"
                else:
                    entry["state"] = "heartbeat_not_needed"
                entry["timestamps_ns"] = marks
                self.counts[entry["state"]] += 1
                if not self.log.submit(
                    {
                        "schema": "echotouch.runtime.delivery.v2",
                        "frame_correlation_id": entry["frame_correlation_id"],
                        "command_id": entry["command_id"],
                        "entry": entry,
                        "physical_output": False,
                    }
                ):
                    raise OSError("heartbeat telemetry failed")
                return
            if "disconnect" in job.injected:
                self.client.link.connected = False
            if "controller_reset" in job.injected:
                old = self.core
                self.core = self.native_factory(self.output / "core.so", boot=2)
                self.client.link.core = self.core
                old.close()
            if self.client.host.state != "enabled":
                ack = await self.client.command(Op.ENABLE_BENCH_OUTPUT)
                if ack.op != Op.ACK:
                    raise PermissionError("bench enable refused")
            if not self.supervisor.virtual_allowed(self.health):
                raise PermissionError("late supervisor refusal")
            if "lost_ack" in job.injected:
                self.client.link.drop_ack = True
            if "queue_full" in job.injected:
                self.client.link.queue.extend([b"injected bounded overflow"] * 4)
            pattern = {"left_obstacle": 1, "right_obstacle": 2, "ahead_obstruction": 3}[
                intent.pattern
            ]
            packet = self.client.host.command(
                Op.PLAY_PATTERN,
                self.now_ms(),
                source_ms=job.source_ms,
                pattern=pattern,
                priority=intent.urgency,
                duration_ms=min(int(intent.max_duration_s * 1000), PATTERNS[pattern][1]),
            )
            if "stale_packet" in job.injected:
                packet = replace(
                    Packet.unpack(packet), device_ms=self.client.link.device_now
                ).pack()
            marks["T6"] = time.monotonic_ns()
            entry["packet_hex"] = packet.hex()
            ack = await asyncio.wait_for(
                self.client.exchange(packet), self.config.integration.transport_timeout_s
            )
            if "duplicate_packet" in job.injected:
                duplicate = Packet.unpack(self.core.exchange(packet, self.client.link.device_now))
                if duplicate.value != 1:
                    raise RuntimeError("duplicate unexpectedly applied")
                entry["duplicate_result"] = asdict(duplicate)
            marks["T7"] = time.monotonic_ns()
            entry["ack"] = asdict(ack)
            ok = ack.op == Op.ACK and ack.value in (0, 1) and not ack.flags & 8
            entry["state"] = "native_acknowledged" if ok else "native_refused"
            entry["feedback"] = self.engine.feedback(intent.intent_id, frame.timestamp_s, ok)
            if not ok:
                self.fault("delivery_failure", frame.timestamp_s, critical=True)
                await self._stop_output()
        except Exception as exc:
            entry["state"] = "delivery_failed"
            entry["error"] = type(exc).__name__ + ":" + str(exc)
            entry["feedback"] = (
                self.engine.feedback(intent.intent_id, frame.timestamp_s, False) if intent else None
            )
            self.fault("delivery_failure", frame.timestamp_s, critical=True)
            await self._stop_output()
        self.counts[entry["state"]] += 1
        entry["timestamps_ns"] = marks
        entry["T6_scope"] = "host transport dispatch; wire transmission unobserved"
        self.delivery_marks.append(marks)
        if len(self.delivery_marks) > 4096:
            self.delivery_marks.pop(0)
        if not self.log.submit(
            {
                "schema": "echotouch.runtime.delivery.v2",
                "frame_correlation_id": entry["frame_correlation_id"],
                "command_id": entry["command_id"],
                "entry": entry,
                "safety_state": self.supervisor.state,
                "physical_output": False,
                "physical_vibration_observed": False,
            }
        ):
            self.fault("trace_delivery_failure", frame.timestamp_s, critical=True)
            await self._stop_output()

    async def confirm_bench(self, token):
        if not sys.stdin.isatty():
            raise PermissionError("Physical bench requires an interactive terminal")
        loop = asyncio.get_running_loop()
        answer = loop.create_future()
        buffer = bytearray()

        def receive():
            try:
                data = os.read(sys.stdin.fileno(), 256)
                buffer.extend(data)
                if not data or len(buffer) > 128:
                    if not answer.done():
                        answer.set_exception(PermissionError("invalid confirmation input"))
                elif b"\n" in buffer and not answer.done():
                    answer.set_result(buffer.decode("utf8").strip())
            except Exception as exc:
                if not answer.done():
                    answer.set_exception(exc)

        print(
            f"Off-body electrical review required. Type {token!r} within30s: ", end="", flush=True
        )
        loop.add_reader(sys.stdin.fileno(), receive)
        started = time.monotonic()
        try:
            while not answer.done():
                if self.stop.is_set():
                    raise PermissionError("operator shutdown during confirmation")
                if time.monotonic() - started > 30:
                    raise TimeoutError("bench confirmation expired")
                await asyncio.sleep(0.02)
            if answer.result() != token:
                raise PermissionError("physical bench not confirmed")
        finally:
            loop.remove_reader(sys.stdin.fileno())
            if not answer.done():
                answer.cancel()

    async def bench_integration(self):
        from echotouch.wristband.protocol import Op

        if not self.client:
            raise ValueError("bench requires a controller")
        pulse_requested = self.activated or self.bench_pulse is not None
        physical = self.config.transport.kind in ("serial", "ble")
        if pulse_requested and physical:
            if (
                self.bench_pulse is None
                or not self.electrical_reviewed
                or self.config.transport.device is None
                or not self.controller_caps.flags & 2
                or self.controller_caps.flags & 1
                or self.controller_status.flags & (8 | 16)
            ):
                raise PermissionError(
                    "physical bench requires reviewed circuit, exact identity and ready/clear MCU"
                )
            token = f"BENCH MOTOR {self.bench_pulse} DEVICE {self.controller_caps.device}"
            await self.confirm_bench(token)
            # Refresh clock/session AFTER a potentially long operator prompt.
            caps = await self.client.exchange(self.client.host.hello(self.now_ms()))
            status = await self.client.command(Op.GET_STATUS)
            if caps.duration_ms != 1500 or not caps.flags & 2 or status.flags & (8 | 16):
                raise PermissionError(
                    "controller reboot/fault/emergency invalidated bench permission"
                )
            self.client.host.physical_authorized = True
            self.health = replace(
                self.health, bench_capable=True, firmware_watchdog=True, operator=True
            )
            self.summary["physical_output_possible"] = True
            self.summary["physical_output_measured"] = False
            self.summary["startup_report"]["permitted_output"] = (
                "operator-confirmed single-motor bench pulse only"
            )
            self.summary["startup_report"]["physical_output_possible"] = True
            (self.output / "startup.json").write_text(
                json.dumps(self.summary["startup_report"], indent=2)
            )
        self.supervisor.update(replace(self.health, operator=False), time.monotonic())
        if pulse_requested:
            self.health = replace(self.health, operator=True)
            self.supervisor.update(self.health, time.monotonic())
        self.summary["bench_status"] = asdict(await self.client.command(Op.GET_STATUS))
        if pulse_requested:
            if not self.supervisor.bench_allowed(self.health):
                raise PermissionError("authoritative supervisor refuses bench pulse")
            try:
                enabled = await self.client.command(Op.ENABLE_BENCH_OUTPUT)
                if enabled.op != Op.ACK or enabled.flags & 8:
                    raise PermissionError("bench enable refused")
                if physical:
                    self.summary["physical_output"] = True
                    self.summary["physical_output_scope"] = (
                        "command path requested; vibration unverified"
                    )
                result = await self.client.command(
                    Op.PLAY_PATTERN,
                    source_ms=self.now_ms(),
                    pattern=1,
                    mask=1 << (self.bench_pulse or 0),
                    duration_ms=60,
                    bench=True,
                    intensity=51,
                )
                self.summary["bench_pulse_ack"] = asdict(result)
                if not physical:
                    self.summary["bench_virtual_pulse_ack"] = asdict(result)
                if result.op != Op.ACK:
                    raise PermissionError("bench pulse refused")
                self.log.submit(
                    {
                        "schema": "echotouch.runtime.bench.v2",
                        "mode": self.config.mode,
                        "physical_command_requested": physical,
                        "physical_vibration_observed": False,
                        "ack": asdict(result),
                        "motor": self.bench_pulse or 0,
                        "duration_ms": 60,
                    }
                )
                await asyncio.sleep(0.07)
            finally:
                await self._stop_output()
                self.health = replace(self.health, operator=False)
                self.supervisor.update(self.health, time.monotonic())

    def schedule_urgent_stop(self):
        if self.closed or (self.urgent_stop_task and not self.urgent_stop_task.done()):
            return
        self.urgent_stop_task = asyncio.create_task(
            self._stop_output(), name="echotouch-urgent-stop"
        )

    async def close_integration(self):
        if self.supervisor_task:
            self.supervisor_task.cancel()
            try:
                await self.supervisor_task
            except asyncio.CancelledError:
                pass
        if self.health_monitor:
            self.summary["system_health"] = await self.health_monitor.close()
        if self.delivery_worker:
            await self.delivery_worker.close()
        if self.urgent_stop_task:
            try:
                await asyncio.wait_for(self.urgent_stop_task, 0.2)
            except (Exception, asyncio.CancelledError):
                self.errors.append("urgent_stop_unconfirmed")
        if self.config.schema == 2:
            self.summary["supervisor_ticks"] = self.supervisor_ticks
            self.summary["transport_queue"] = {
                "capacity": self.config.integration.transport_capacity,
                "high_water": self.delivery_worker.high_water if self.delivery_worker else 0,
                "pending": self.delivery_worker.queue.qsize() if self.delivery_worker else 0,
            }
            self.summary["delivery_latency"] = latency_summary(self.delivery_marks)
            self.summary["abstract_decision_sha256"] = self.abstract_digest.hexdigest()
