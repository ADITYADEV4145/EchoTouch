"""Bounded delivery isolation, owned by the existing Coordinator."""

import asyncio
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class DeliveryJob:
    frame: object
    intent: object
    injected: frozenset
    entry: dict
    source_ms: int
    enqueued_ns: int


class DeliveryWorker:
    def __init__(self, owner):
        self.owner = owner
        self.queue = asyncio.Queue(owner.config.integration.transport_capacity)
        self.task = None
        self.closed = False
        self.high_water = 0

    def start(self):
        self.task = asyncio.create_task(self.run(), name="echotouch-delivery")

    def submit(self, frame, intent, injected, entry, source_ms):
        if self.closed or self.task is None or self.task.done():
            raise ConnectionError("delivery worker unavailable")
        job = DeliveryJob(frame, intent, frozenset(injected), entry, source_ms, time.monotonic_ns())
        self.queue.put_nowait(job)
        self.high_water = max(self.high_water, self.queue.qsize())
        return job

    async def run(self):
        while True:
            job = await self.queue.get()
            try:
                await self.owner.deliver_job(job)
            finally:
                self.queue.task_done()

    async def drain(self):
        await asyncio.wait_for(
            self.queue.join(), self.owner.config.integration.transport_timeout_s + 0.15
        )

    async def close(self):
        self.closed = True
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        while not self.queue.empty():
            job = self.queue.get_nowait()
            job.entry["state"] = "cancelled_at_shutdown"
            self.queue.task_done()
