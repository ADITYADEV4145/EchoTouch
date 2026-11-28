"""Bounded RGB transport, recoverable acquisition states and honest host diagnostics."""

import math
import os
import resource
import threading
import time
from collections import Counter, deque
from dataclasses import replace
from enum import StrEnum
from pathlib import Path

import numpy as np

from echotouch.sensors.orbbec import Observation, Sample
from echotouch.sensors.transport import LatestObservations
from echotouch.sensors.uvc import DeviceIdentityError


class CaptureState(StrEnum):
    DISCONNECTED = "DISCONNECTED"
    CONNECTING = "CONNECTING"
    STREAMING = "STREAMING"
    DEGRADED = "DEGRADED"
    RECOVERING = "RECOVERING"
    UNAVAILABLE = "UNAVAILABLE"
    STOPPED = "STOPPED"


def distribution(values):
    if not values:
        return {"n": 0, "median": None, "p95": None, "p99": None, "max": None}
    a = np.asarray(values)
    return {
        "n": len(a),
        "median": float(np.median(a)),
        "p95": float(np.percentile(a, 95)),
        "p99": float(np.percentile(a, 99)),
        "max": float(np.max(a)),
    }


def process_usage(pid):
    """Read only our process/owned worker. Never report peak RSS as current RSS."""
    try:
        status = Path(f"/proc/{pid}/status").read_text()
        rss = next(int(v.split()[1]) * 1024 for v in status.splitlines() if v.startswith("VmRSS:"))
        fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        cpu_s = (int(fields[11]) + int(fields[12])) / os.sysconf("SC_CLK_TCK")
        peak = next(int(v.split()[1]) * 1024 for v in status.splitlines() if v.startswith("VmHWM:"))
        return {"pid": pid, "current_rss_bytes": rss, "peak_rss_bytes": peak, "cpu_time_s": cpu_s}
    except (OSError, StopIteration, ValueError):
        return {"pid": pid, "current_rss_bytes": None, "cpu_time_s": None}


class RGBStream:
    managed = True

    def __init__(
        self,
        factory,
        *,
        capacity=2,
        max_age_s=0.25,
        reconnect_attempts=5,
        backoff_s=0.5,
        duration_s=60,
        clock=time.monotonic,
    ):
        if (
            not math.isfinite(max_age_s)
            or not 0.01 <= max_age_s <= 1
            or type(reconnect_attempts) is not int
            or not 0 <= reconnect_attempts <= 10
            or not math.isfinite(backoff_s)
            or not 0.01 <= backoff_s <= 10
            or not math.isfinite(duration_s)
            or not 0 < duration_s <= 3600
        ):
            raise ValueError("invalid stream age/retry/backoff/duration limits")
        self.factory, self.clock = factory, clock
        self.queue = LatestObservations(capacity)
        self.max_age, self.retries, self.backoff, self.duration = (
            max_age_s,
            reconnect_attempts,
            backoff_s,
            duration_s,
        )
        self.stop = threading.Event()
        self.lock = threading.RLock()
        self.state = CaptureState.DISCONNECTED
        self.transitions = deque(
            [{"state": "DISCONNECTED", "host_s": self.clock(), "reason": None}], maxlen=128
        )
        self.intervals, self.read_times, self.ages, self.recovery_times = (
            deque(maxlen=4096) for _ in range(4)
        )
        self.counters = Counter(
            {
                k: 0
                for k in (
                    "received_packets",
                    "valid_frames",
                    "processed_frames",
                    "duplicate_packets",
                    "stale_frames",
                    "invalid_frames",
                    "source_sequence_gaps",
                    "failures",
                    "timeouts",
                    "reconnect_attempts",
                    "recoveries",
                    "post_processing_stale",
                )
            }
        )
        self.failure_reasons = Counter()
        self.last_fault = None
        self.last_host = None
        self.first_host = None
        self.epoch = self.frame_id = 0
        self.started = None
        self.backend = self.thread = None
        self.metadata = {}
        self.cpu_start = time.process_time()
        self.terminal_state = None

    def _state(self, value, reason=None):
        with self.lock:
            if self.state != value:
                self.state = value
                self.transitions.append(
                    {"state": value.value, "host_s": self.clock(), "reason": reason}
                )

    def start(self):
        if self.started is not None:
            raise RuntimeError("create a new stream after stop; sessions are not reusable")
        self.started = self.clock()
        self.cpu_start = time.process_time()
        self.thread = threading.Thread(target=self._acquire, name="echotouch-capture", daemon=True)
        self.thread.start()

    def _acquire(self):
        recovery_start = None
        try:
            for attempt in range(self.retries + 1):
                if self.stop.is_set() or self.clock() - self.started >= self.duration:
                    break
                if attempt:
                    self._state(CaptureState.RECOVERING, self.last_fault)
                    if self.stop.wait(min(self.backoff * 2 ** (attempt - 1), 5)):
                        break
                    with self.lock:
                        self.counters["reconnect_attempts"] += 1
                previous = None
                try:
                    self._state(CaptureState.CONNECTING)
                    self.backend = self.factory()
                    self.backend.start()
                    with self.lock:
                        self.metadata = dict(getattr(self.backend, "metadata", {}))
                        self.epoch += 1
                    while not self.stop.is_set() and self.clock() - self.started < self.duration:
                        read_start = self.clock()
                        sample = self.backend.read()
                        now = self.clock()
                        source_sample = sample
                        with self.lock:
                            self.counters["received_packets"] += 1
                        if not isinstance(sample, Sample) or sample.units_m is not None:
                            raise ValueError(
                                "RGB stream requires validated RGB Sample, never depth"
                            )
                        if previous is not None:
                            if (
                                sample.sequence == previous.sequence
                                or sample.host_s == previous.host_s
                            ):
                                with self.lock:
                                    self.counters["duplicate_packets"] += 1
                                raise ValueError("duplicate sample ID/timestamp")
                            if (
                                sample.sequence < previous.sequence
                                or sample.host_s < previous.host_s
                            ):
                                raise ValueError("capture timestamps/IDs regressed")
                        if not 0 <= now - sample.host_s < self.max_age:
                            with self.lock:
                                self.counters["stale_frames"] += 1
                            raise ValueError("stale/future capture timestamp")
                        with self.lock:
                            if previous is not None:
                                self.counters["source_sequence_gaps"] += (
                                    sample.sequence - previous.sequence - 1
                                )
                                self.intervals.append(sample.host_s - previous.host_s)
                                if sample.host_s - previous.host_s >= self.max_age:
                                    self.epoch += 1
                            self.first_host = (
                                sample.host_s if self.first_host is None else self.first_host
                            )
                            self.last_host = sample.host_s
                            self.read_times.append(
                                getattr(self.backend, "last_read_s", now - read_start)
                            )
                            self.ages.append(now - sample.host_s)
                            if recovery_start is not None:
                                self.recovery_times.append(now - recovery_start)
                                self.counters["recoveries"] += 1
                                recovery_start = None
                            sample = replace(sample, sequence=self.frame_id)
                            self.frame_id += 1
                            self.counters["valid_frames"] += 1
                            self._state(CaptureState.STREAMING)
                            observation = Observation(
                                sample,
                                None,
                                self.epoch,
                                "rgb_only_depth_unavailable",
                                "unavailable",
                                self.queue.dropped,
                                "live_rgb",
                            )
                            self.queue.put((observation, int((now - read_start) * 1e9)))
                        previous = source_sample
                    break
                except Exception as exc:
                    if self.stop.is_set():
                        break
                    with self.lock:
                        reason = f"{type(exc).__name__}: {exc}"
                        self.last_fault = reason
                        self.counters["failures"] += 1
                        self.failure_reasons[type(exc).__name__] += 1
                        if isinstance(exc, ValueError) and not isinstance(exc, DeviceIdentityError):
                            self.counters["invalid_frames"] += 1
                        if isinstance(exc, TimeoutError):
                            self.counters["timeouts"] += 1
                        self._state(CaptureState.DEGRADED, reason)
                        self.queue.discard()
                        recovery_start = self.clock() if recovery_start is None else recovery_start
                    if isinstance(exc, DeviceIdentityError) or attempt == self.retries:
                        self.terminal_state = CaptureState.UNAVAILABLE
                        self._state(CaptureState.UNAVAILABLE, reason)
                        break
                finally:
                    if self.backend is not None:
                        self.backend.close()
                        self.backend = None
        finally:
            self.queue.close()
            if self.state != CaptureState.UNAVAILABLE:
                self.terminal_state = CaptureState.STOPPED
                self._state(CaptureState.STOPPED, "cancelled_or_duration_complete")

    def available(self):
        with self.lock:
            return (
                self.state == CaptureState.STREAMING
                and self.last_host is not None
                and 0 <= self.clock() - self.last_host < self.max_age
            )

    def read(self, timeout_s=0.05):
        deadline = self.clock() + timeout_s
        while True:
            item = self.queue.latest(max(0, deadline - self.clock()))
            if item is None:
                if self.queue.closed:
                    raise StopIteration
                if self.last_host is not None and not self.available():
                    self._state(CaptureState.DEGRADED, "source_freshness_deadline")
                raise TimeoutError("waiting for fresh RGB frame")
            obs, read_ns = item
            if not self.available() or not 0 <= self.clock() - obs.rgb.host_s < self.max_age:
                with self.lock:
                    self.counters["stale_frames"] += 1
                if self.queue.closed:
                    raise StopIteration
                if self.clock() >= deadline:
                    raise TimeoutError("no fresh queued RGB frame before deadline")
                continue
            with self.lock:
                self.counters["processed_frames"] += 1
            return replace(obs, dropped=self.queue.dropped), read_ns

    def snapshot(self):
        with self.lock:
            age = self.clock() - self.last_host if self.last_host is not None else None
            duration = max(
                self.clock() - (self.started if self.started is not None else self.clock()), 1e-9
            )
            nominal = self.metadata.get("fps")
            elapsed = self.last_host - self.first_host if self.first_host is not None else 0
            proc = getattr(self.backend, "process", None)
            report = {
                "schema": 1,
                "requested_config": getattr(self, "requested_config", None),
                "policy": {
                    "max_age_s": self.max_age,
                    "reconnect_attempts": self.retries,
                    "backoff_s": self.backoff,
                    "duration_s": self.duration,
                },
                "input_kind": "live_rgb",
                "state": self.state.value,
                "terminal_state": self.terminal_state,
                "available": self.available(),
                "fault": self.last_fault
                if self.state
                in (CaptureState.DEGRADED, CaptureState.RECOVERING, CaptureState.UNAVAILABLE)
                else None,
                "last_fault": self.last_fault,
                "metadata": self.metadata,
                "requested_fps": self.metadata.get("requested", {}).get("fps"),
                "negotiated_fps": nominal,
                "window_capture_fps": len(self.intervals) / sum(self.intervals)
                if self.intervals and sum(self.intervals) > 0
                else None,
                "capture_fps": (self.counters["valid_frames"] - 1) / elapsed
                if elapsed > 0
                else None,
                "frame_age_s": age,
                "counters": dict(self.counters),
                "failure_reasons": dict(self.failure_reasons),
                "queue": self.queue.snapshot(),
                "frame_intervals_s": distribution(self.intervals),
                "read_call_wall_s": distribution(self.read_times),
                "host_to_queue_age_s": distribution(self.ages),
                "reconnection_duration_s": distribution(self.recovery_times),
                "parent_cpu_percent": 100 * (time.process_time() - self.cpu_start) / duration,
                "parent": process_usage(os.getpid()),
                "capture_worker": process_usage(proc.pid) if proc else None,
                "parent_peak_rss_raw": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                "rss_raw_units": "bytes macOS; KiB Linux",
                "transitions": list(self.transitions),
                "diagnostic_window": 4096,
                "hardware_dropped_frames": None,
                "hardware_duplicate_frames": None,
                "exposure_to_host_latency_s": None,
                "depth_available": False,
                "physical_output": False,
            }
            return report

    def close(self):
        self.stop.set()
        self.queue.close()
        backend = self.backend
        if backend is not None:
            backend.close()
        if self.thread is not None and self.thread is not threading.current_thread():
            self.thread.join(timeout=12)
            if self.thread.is_alive():
                raise RuntimeError("capture worker did not stop; output remains inhibited")
        self._state(CaptureState.STOPPED, "closed")
