"""Bounded process-owned trace persistence; blocked filesystem I/O is terminable."""

import json
import multiprocessing as mp
import queue
import threading
import time
from collections import Counter


def writer(path, items, progress, max_bytes, delay):
    try:
        with open(path, "xb") as stream:
            progress[0] = 1
            while True:
                item = items.get()
                if item is None:
                    break
                data, submitted_ns = item
                residence = max(0, time.monotonic_ns() - submitted_ns)
                record = json.loads(data)
                record["logging_writer_residence_ns"] = residence
                record["logging_writer_host_ns"] = time.monotonic_ns()
                data = (json.dumps(record, separators=(",", ":")) + "\n").encode()
                if delay:
                    time.sleep(delay)  # test injection, never runtime config
                if progress[2] + len(data) > max_bytes:
                    raise OSError("trace size limit")
                stream.write(data)
                stream.flush()
                progress[1] += 1
                progress[2] += len(data)
    except Exception:
        progress[3] = 1
    finally:
        progress[0] = 2


class TraceLog:
    def __init__(self, path, config, *, test_delay=0):
        ctx = mp.get_context("spawn")
        self.items = ctx.Queue(config.capacity)
        self.progress = ctx.RawArray("q", 4)
        self.process = ctx.Process(
            target=writer, args=(str(path), self.items, self.progress, config.max_bytes, test_delay)
        )
        self.config = config
        self.counts = Counter()
        self.count_lock = threading.Lock()
        self.closed = False
        self.complete = False
        self.process.start()
        deadline = time.monotonic() + 5
        while not self.progress[0] and self.process.is_alive() and time.monotonic() < deadline:
            time.sleep(0.005)
        if self.progress[0] != 1:
            self.close()
            raise OSError("trace writer failed startup")

    def count(self, key):
        with self.count_lock:
            self.counts[key] += 1

    def submit(self, value):
        if self.closed:
            return False
        try:
            data = (json.dumps(value, allow_nan=False, separators=(",", ":")) + "\n").encode()
            if len(data) > self.config.max_event_bytes:
                self.count("event_too_large")
                return False
            if self.progress[3] or not self.process.is_alive():
                self.count("writer_failed")
                return False
            self.items.put_nowait((data, time.monotonic_ns()))
            self.count("submitted")
            return True
        except queue.Full:
            self.count("queue_full")
            return False
        except (ValueError, TypeError):
            self.count("serialization_failed")
            return False

    def snapshot(self):
        written = int(self.progress[1])
        with self.count_lock:
            counts = dict(self.counts)
        submitted = counts.get("submitted", 0)
        return {
            "capacity": self.config.capacity,
            "pending_upper_bound": max(0, submitted - written),
            "written": written,
            "bytes": int(self.progress[2]),
            "writer_failed": bool(self.progress[3]),
            "counts": counts,
            "complete": self.complete,
        }

    def close(self):
        if self.closed:
            return self.complete
        self.closed = True
        deadline = time.monotonic() + self.config.close_timeout_s
        sent = False
        while self.process.is_alive() and time.monotonic() < deadline:
            try:
                self.items.put_nowait(None)
                sent = True
                break
            except queue.Full:
                time.sleep(0.005)
        if sent:
            self.process.join(max(0, deadline - time.monotonic()))
        if self.process.is_alive():
            self.process.terminate()
            self.process.join(1)
            if self.process.is_alive():
                self.process.kill()
                self.process.join(1)
            self.count("writer_terminated")
        self.complete = (
            not self.progress[3] and self.progress[1] == self.counts["submitted"] and sent
        )
        self.items.cancel_join_thread()
        self.items.close()
        return self.complete
