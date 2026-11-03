"""Software interfaces only: no camera, board, vendor library or motor required."""

import json
import struct
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from echotouch import run as entrypoint
from echotouch.live import Dashboard
from echotouch.sensors.orbbec import NativeRGB, Observation, Sample
from echotouch.sensors.recording import ObservationRecorder
from echotouch.uno import PROTOCOL, AdbJSONTransport, UnoClient


def test_duplex_stdio_service_and_exact_adb_invocation(tmp_path):
    # Shim only replaces the executable; the production JSONL service is unchanged.
    shim = tmp_path / "adb-shim"
    service = Path("deployment/phase5/uno_service.py").resolve()
    shim.write_text(
        f"#!{sys.executable}\nimport os, sys\n"
        "assert sys.argv[1:6] == ['-s', 'fixture', 'shell', '-T', 'python3']\n"
        f"os.execv(sys.executable, [sys.executable, '-u', {str(service)!r}])\n"
    )
    shim.chmod(0o700)
    remote = "/tmp/echotouch-phase5-" + "a" * 32 + "/uno_service.py"
    link = AdbJSONTransport(shim, "fixture", remote)
    try:
        ack = link.exchange({"protocol": PROTOCOL, "version": 1, "op": "hello", "nonce": "b" * 32})
        assert ack["result"] == "hello" and ack["physical_ready"] is False
        # A local Linux/macOS process cannot impersonate a verified UNO identity.
        with pytest.raises(ConnectionError, match="identity"):
            UnoClient(link).connect()
    finally:
        link.close()
    assert link.process.poll() is not None


def test_native_rgb_framing_channel_order_and_contract(tmp_path):
    helper = tmp_path / "rgb-helper"
    metadata = {
        "width": 1,
        "height": 1,
        "bytes": 4,
        "sequence": 0,
        "host_s": 1.0,
        "presentation_s": 0.5,
        "device": "Astra Pro HD Camera",
        "layout": "BGRA8",
    }
    payload = json.dumps(metadata).encode()
    blob = struct.pack(">I", len(payload)) + payload + bytes([10, 20, 30, 255])
    helper.write_text(f"#!{sys.executable}\nimport os\nos.write(1, {blob!r})\n")
    helper.chmod(0o700)
    rgb = NativeRGB(helper)
    try:
        rgb.start()
        frame = rgb.read()
        assert frame.image.tolist() == [[[30, 20, 10]]]
        assert frame.clock_domain == "avfoundation_presentation"
        with pytest.raises(ConnectionError):
            rgb.read()
    finally:
        rgb.close()
    assert rgb.process is None and rgb.diagnostics is None


def test_complete_raw_replay_entrypoint_and_physical_gate(tmp_path, monkeypatch):
    # Socket binding is independently checked by the HTTP smoke test; do not need
    # socket privileges for this full acquisition/replay/trace lifecycle regression.
    monkeypatch.setattr(Dashboard, "serve", lambda self, port: port)
    source = tmp_path / "source"
    recorder = ObservationRecorder(source, {"kind": "synthetic regression fixture"})
    rgb = Sample(np.zeros((48, 64, 3), np.uint8), 1.0, 0, None)
    recorder.append(Observation(rgb, None, 1, "rgb_only_depth_unavailable", "unavailable", 0))
    args = SimpleNamespace(
        mode="offline-virtual",
        output=tmp_path / "run",
        port=0,
        duration=5,
        observation_recording=source,
    )
    summary = entrypoint.run(args, detector_enabled=False)
    assert summary["frames"] == 1 and summary["errors"] == []
    assert summary["depth_frames"] == 0 and summary["physical_output"] is False
    row = json.loads((args.output / "trace.jsonl").read_text())
    assert row["scene"]["objects"] == []
    assert all(k in row["systems"] for k in "ABC")
    assert (args.output / "source_manifest.json").exists()
    physical = SimpleNamespace(mode="live-physical", output=tmp_path / "physical")
    with pytest.raises(RuntimeError, match="Physical mode disabled"):
        entrypoint.run(physical, detector_enabled=False)
    assert not physical.output.exists()


def test_dashboard_recording_validation_and_missing_depth(tmp_path):
    board = Dashboard(tmp_path, {})
    with pytest.raises(ValueError):
        board.set_recording(1)
    assert board.snapshot()["has_depth"] is False
    board.set_recording(True)
    board.set_recording(False)
    board.set_recording(True)
    assert (tmp_path / "recording-0001").exists()
    assert (tmp_path / "recording-0002").exists()
    board.close()
