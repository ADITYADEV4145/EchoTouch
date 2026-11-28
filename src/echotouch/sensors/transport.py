"""Bounded latest-first transport shared by camera capture and the live runtime."""

import threading
from collections import deque


class LatestObservations:
    def __init__(self, capacity=2):
        if type(capacity) is not int or not 1 <= capacity <= 16:
            raise ValueError("queue capacity must be 1..16")
        self.queue = deque(maxlen=capacity)
        self.lock = threading.Condition()
        self.seen = self.dropped = self.coalesced = self.high_water = 0
        self.closed = False

    def put(self, item):
        with self.lock:
            if self.closed:
                return False
            self.seen += 1
            if len(self.queue) == self.queue.maxlen:
                self.dropped += 1
            self.queue.append(item)
            self.high_water = max(self.high_water, len(self.queue))
            self.lock.notify_all()
            return True

    def latest(self, timeout_s=0):
        with self.lock:
            if not self.queue and not self.closed and timeout_s:
                self.lock.wait_for(lambda: self.queue or self.closed, timeout_s)
            if not self.queue:
                return None
            skipped = len(self.queue) - 1
            self.dropped += skipped
            self.coalesced += skipped
            item = self.queue.pop()
            self.queue.clear()
            return item

    def discard(self):
        with self.lock:
            self.dropped += len(self.queue)
            self.queue.clear()

    def close(self):
        with self.lock:
            self.closed = True
            self.lock.notify_all()

    def snapshot(self):
        with self.lock:
            return dict(
                capacity=self.queue.maxlen,
                depth=len(self.queue),
                seen=self.seen,
                dropped=self.dropped,
                coalesced=self.coalesced,
                high_water=self.high_water,
            )
