import json
import threading
import time
from dataclasses import replace

import numpy as np
import pytest

from echotouch.live import LivePipeline
from echotouch.sensors.orbbec import Observation, Sample
from echotouch.sensors.recording import ObservationRecorder, replay
from echotouch.sensors.stream import CaptureState, RGBStream
from echotouch.sensors.transport import LatestObservations
from echotouch.sensors.uvc import DeviceIdentityError


class Fake:
    def __init__(self, fail_at=None, defect=None):
        self.fail_at, self.defect = fail_at, defect
        self.count = 0
        self.closed = threading.Event()
        self.metadata = {"fps": 30.0, "requested": {"fps": 30}, "test_fixture": True}
        self.last_read_s = 0.002

    def start(self):
        pass

    def read(self):
        if self.closed.wait(0.002):
            raise ConnectionError("closed")
        if self.fail_at == self.count:
            raise ConnectionError("injected disconnect")
        stamp = time.monotonic()
        result = Sample(
            np.zeros((4, 6, 3), np.uint8),
            stamp,
            self.count,
            None,
            clock_domain="host_receive_monotonic",
        )
        if self.defect == "duplicate" and self.count == 1:
            result = replace(result, sequence=0)
        if self.defect == "stale":
            result = replace(result, host_s=stamp - 1)
        if self.defect == "regress" and self.count == 1:
            result = replace(result, host_s=stamp - 0.01)
        self.count += 1
        return result

    def close(self):
        self.closed.set()


def wait_until(fn, seconds=2):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if fn():
            return
        time.sleep(0.002)
    raise AssertionError("condition not reached")


def test_recovery_states_and_global_ids():
    first, second = Fake(fail_at=4), Fake()
    sessions = iter([first, second])
    stream = RGBStream(lambda: next(sessions), reconnect_attempts=1, backoff_s=0.01)
    stream.start()
    wait_until(lambda: stream.counters["recoveries"] == 1)
    observation, _ = stream.read(0.1)
    assert observation.epoch == 2 and observation.rgb.sequence >= 4
    assert observation.depth is None and observation.pairing == "unavailable"
    assert observation.input_kind == "live_rgb"
    assert stream.snapshot()["fault"] is None
    assert "injected disconnect" in stream.snapshot()["last_fault"]
    states = [v["state"] for v in stream.snapshot()["transitions"]]
    assert all(s in states for s in ["CONNECTING", "STREAMING", "DEGRADED", "RECOVERING"])
    stream.close()
    assert first.closed.is_set() and second.closed.is_set() and not stream.thread.is_alive()
    assert stream.state == CaptureState.STOPPED


def test_absent_bounded_retry_and_fatal_identity():
    calls = []

    def absent():
        calls.append(1)
        raise FileNotFoundError("absent")

    stream = RGBStream(absent, reconnect_attempts=2, backoff_s=0.01)
    stream.start()
    wait_until(lambda: stream.queue.closed)
    assert stream.state == CaptureState.UNAVAILABLE and len(calls) == 3
    assert not stream.available()
    stream.close()
    assert stream.terminal_state == CaptureState.UNAVAILABLE

    def wrong():
        raise DeviceIdentityError("wrong PID")

    stream = RGBStream(wrong, reconnect_attempts=3, backoff_s=0.01)
    stream.start()
    wait_until(lambda: stream.queue.closed)
    assert stream.counters["failures"] == 1 and not stream.counters["reconnect_attempts"]
    stream.close()


@pytest.mark.parametrize(
    "defect,counter",
    [("duplicate", "duplicate_packets"), ("stale", "stale_frames"), ("regress", "invalid_frames")],
)
def test_bad_packets_abstain_and_are_counted(defect, counter):
    source = Fake(defect=defect)
    stream = RGBStream(lambda: source, reconnect_attempts=0)
    stream.start()
    wait_until(lambda: stream.queue.closed)
    assert stream.counters[counter] >= 1
    assert not stream.available()
    with pytest.raises(StopIteration):
        stream.read()
    stream.close()


def test_slow_consumer_bounded_queue_and_diagnostics():
    source = Fake()
    stream = RGBStream(lambda: source, capacity=2)
    stream.start()
    wait_until(lambda: stream.counters["valid_frames"] > 30)
    observation, _ = stream.read(0.1)
    assert observation.dropped > 20
    report = stream.snapshot()
    assert report["queue"]["depth"] <= 2 and report["queue"]["high_water"] == 2
    assert report["capture_fps"] > 0 and report["frame_intervals_s"]["n"] > 0
    assert report["exposure_to_host_latency_s"] is None
    assert report["hardware_dropped_frames"] is None
    json.dumps(report, allow_nan=False)
    stream.close()


def test_stale_consumer_and_cancellable_backoff():
    source = Fake(fail_at=2)
    stream = RGBStream(lambda: source, backoff_s=2)
    stream.start()
    wait_until(lambda: stream.state == CaptureState.RECOVERING)
    start = time.monotonic()
    stream.close()
    assert time.monotonic() - start < 0.5
    queue = LatestObservations(1)
    queue.close()
    assert queue.latest(0.1) is None and not queue.put(1)


@pytest.mark.parametrize("compression", ["compressed", "none"])
def test_recording_retention_order_timing_and_rgb_safety(tmp_path, compression):
    recorder = ObservationRecorder(
        tmp_path / "record",
        {"kind": "synthetic test fixture"},
        compression=compression,
        max_frames=2,
    )
    for seq in range(3):
        rgb = Sample(
            np.full((4, 6, 3), seq, np.uint8),
            1 + seq * 0.033,
            seq,
            None,
            clock_domain="host_receive_monotonic",
        )
        result = recorder.append(
            Observation(rgb, None, 1, "rgb_only_depth_unavailable", "unavailable", seq, "live_rgb")
        )
        assert result is (seq < 2)
    assert recorder.stopped_reason == "frame_limit"
    assert recorder.status()["bytes"] == sum(p.stat().st_size for p in recorder.root.iterdir())
    assert recorder.status()["bytes"] <= recorder.max_bytes
    rows = list(replay(recorder.root))
    assert len(rows) == 2 and rows[1].rgb.host_s == 1.033
    assert rows[1].dropped == 1 and rows[0].input_kind == "recorded_rgb"
    for row in rows:
        evaluated = LivePipeline().process(row)
        assert not evaluated["depth_available"] and evaluated["distance_decisions"] == "abstained"
        assert not evaluated["scene"]["objects"] and evaluated["guidance"]["state"] == "unavailable"
        assert not evaluated["physical_output"]
    tiny = ObservationRecorder(tmp_path / "tiny", {}, max_bytes=1024)
    large = replace(
        rows[0],
        rgb=replace(
            rows[0].rgb,
            image=np.random.default_rng(1).integers(0, 256, (64, 64, 3), dtype=np.uint8),
        ),
    )
    assert not tiny.append(large) and tiny.stopped_reason == "byte_limit"
    assert not list(tiny.root.glob("*.npz")) and not list(tiny.root.glob("*.pending"))


def test_queued_stale_frames_are_not_delivered():
    stream = RGBStream(Fake, max_age_s=0.02)
    stream.state = CaptureState.STREAMING
    stamp = time.monotonic() - 0.1
    stream.last_host = stamp
    stream.queue.put(
        (
            Observation(
                Sample(np.zeros((4, 6, 3), np.uint8), stamp, 0, None),
                None,
                1,
                "rgb_only_depth_unavailable",
                "unavailable",
                0,
            ),
            0,
        )
    )
    with pytest.raises(TimeoutError):
        stream.read(0.001)
    assert stream.counters["stale_frames"] == 1
    stream.close()


def test_rgb_run_never_arms_uno_and_headless_avoids_images(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from echotouch import run as entry
    from echotouch.live import Dashboard

    recorder = ObservationRecorder(tmp_path / "recording", {})
    recorder.append(
        Observation(
            Sample(np.zeros((4, 6, 3), np.uint8), 1.0, 0, None),
            None,
            1,
            "rgb_only_depth_unavailable",
            "unavailable",
            0,
        )
    )
    calls = []

    class Client:
        def __init__(self, *a):
            pass

        def connect(self):
            return {"physical_ready": False}

        def close(self):
            calls.append("stop")

        def tick(self):
            pass

        def command(self, *args):
            raise AssertionError("RGB-only may not arm or send patterns")

    monkeypatch.setattr(entry, "AdbJSONTransport", lambda *a: None)
    monkeypatch.setattr(entry, "UnoClient", Client)
    monkeypatch.setattr(
        Dashboard,
        "serve",
        lambda *a: (_ for _ in ()).throw(AssertionError("headless must not bind HTTP")),
    )
    args = SimpleNamespace(
        output=tmp_path / "run",
        duration=1,
        mode="offline-virtual",
        observation_recording=recorder.root,
        no_dashboard=True,
        adb="fake",
        uno_device="fake",
        uno_service="fake",
        port=0,
    )
    summary = entry.run(args, detector_enabled=False)
    assert summary["frames"] == 1 and summary["errors"] == [] and calls
    row = json.loads((args.output / "trace.jsonl").read_text())
    assert row["uno"]["status"] == "inhibited_rgb_only" and not row["physical_output"]


def test_live_runtime_honors_configured_source_age(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from echotouch import run as entry

    class Delayed(Fake):
        def read(self):
            value = super().read()
            return replace(value, host_s=value.host_s - 0.3)

    stream = RGBStream(Delayed, max_age_s=0.5, duration_s=0.1)
    monkeypatch.setattr(entry, "source", lambda args: stream)
    args = SimpleNamespace(
        output=tmp_path / "run", duration=0.1, mode="live-virtual", no_dashboard=True
    )
    result = entry.run(args, detector_enabled=False)
    assert result["frames"] > 0 and result["errors"] == []
