"""Optional diagnostics feed the existing supervisor, never a second authority."""

import asyncio
import time
from dataclasses import asdict, replace

from echotouch.runtime.reliability import HealthProfile, LinuxHealth, apply_health, assess


class HealthMonitor:
    def __init__(self, owner, profile):
        self.owner = owner
        self.profile = HealthProfile.load(profile)
        self.reader = LinuxHealth()
        self.latest = None
        self.samples = 0
        self.task = None

    async def sample(self):
        row = await asyncio.to_thread(self.reader.sample)
        row["assessment"] = assess(row, self.profile)
        self.latest = row
        self.samples += 1
        owner = self.owner
        owner.health = apply_health(owner.health, row["assessment"])
        if not owner.health.operator:
            owner.latched_operator = False
        row["runtime_health"] = asdict(owner.health)
        row["runtime_frames"] = owner.counts.get("frames", 0)
        row["controller_link_state"] = owner.client.host.state if owner.client else None
        row["mount_status"] = "UNVERIFIED; no physical mount sensor"
        owner.supervisor.update(owner.health, time.monotonic())
        if (
            row["assessment"]["critical"]
            or row["assessment"]["missing"]
            or row["assessment"]["resource_failures"]
        ):
            await owner._stop_output()
        if not owner.log.submit(row):
            owner.fault("health_trace_failed", time.monotonic(), critical=True)
            await owner._stop_output()
        return row

    def merge(self, health):
        if self.latest is None:
            return replace(health, resources=False, operator=False)
        return apply_health(health, self.latest["assessment"])

    async def run(self):
        try:
            while not self.owner.stop.is_set():
                await asyncio.sleep(self.profile.interval_s)
                await self.sample()
        except asyncio.CancelledError:
            raise
        except Exception:
            self.owner.fault("health_monitor_failed", time.monotonic(), critical=True)
            await self.owner._stop_output()

    async def close(self):
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        return {
            "samples": self.samples,
            "latest": self.latest,
            "scope": "host telemetry, physical calibration/limits remain unqualified",
        }
