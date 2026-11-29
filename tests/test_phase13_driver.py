"""Diagnostic control-path tests using an explicitly synthetic OpenNI API fixture."""

import json
import os
import struct
import subprocess
import sys
import time

import pytest

from phase13.inventory import elf_inventory, usb_descriptors
from phase13.probe import supervise


@pytest.fixture(scope="module")
def diagnostic_binary(tmp_path_factory):
    path = tmp_path_factory.mktemp("phase13") / "fixture-probe"
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-O1",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-DECHOTOUCH_PROBE_FIXTURE",
            "-I",
            "tests/fixtures/phase13",
            "deployment/phase13/astra_probe.cpp",
            "-o",
            str(path),
        ],
        check=True,
    )
    return path


def run_case(binary, output, scenario="", **changes):
    env = os.environ.copy()
    env["ET13_FIXTURE"] = scenario
    options = dict(seconds=1, total_timeout_s=4, idle_timeout_s=2, origin="synthetic", env=env)
    options.update(changes)
    return supervise([str(binary), "", "16", "16", "30", "4", "1"], output, **options)


@pytest.mark.parametrize(
    "scenario,format,scale", [("", 100, 0.001), ("100um", 101, 0.0001), ("padded", 100, 0.001)]
)
def test_native_cpp_real_stage_logic_and_units_fixture(
    diagnostic_binary, tmp_path, scenario, format, scale
):
    r = run_case(diagnostic_binary, tmp_path / "run", scenario)
    assert r["status"] == "PASS" and r["origin"] == "synthetic" and r["valid_raw_frames"] == 4
    assert r["reached_stages"][-1] == "VALID_DEPTH_FRAME_RECEIVED"
    assert r["stage_status"]["DEPTH_VALIDATED"] == "NOT TESTED"
    assert not r["hardware_qualified"] and not r["physical_guidance"] and not r["units_verified"]
    frames = [e for e in r["events"] if e["stage"] == "VALID_DEPTH_FRAME_RECEIVED"]
    assert all(
        e["pixel_format"] == format and e["scale_m"] == scale and e["median_axial_m"] == 1
        for e in frames
    )
    assert r["cleanup_completed"]


@pytest.mark.parametrize(
    "scenario,last",
    [
        ("init_fail", None),
        ("no_device", None),
        ("wrong_sensor", None),
        ("ambiguous_device", None),
        ("open_fail", "DEVICE_ENUMERATED"),
        ("create_fail", "DEVICE_OPENED"),
        ("unsupported_format", "DEPTH_STREAM_CREATED"),
        ("start_fail", "DEPTH_STREAM_CREATED"),
    ],
)
def test_earlier_stage_never_promoted_on_failure(diagnostic_binary, tmp_path, scenario, last):
    r = run_case(diagnostic_binary, tmp_path / "run", scenario)
    assert r["status"] == "FAIL" and r["valid_raw_frames"] == 0
    assert (r["reached_stages"][-1] if r["reached_stages"] else None) == last
    assert "VALID_DEPTH_FRAME_RECEIVED" not in r["reached_stages"]
    assert r["cleanup_completed"] and r["errors"]


@pytest.mark.parametrize(
    "scenario",
    ["bad_stride", "bad_bounds", "null_data", "invalid_frame", "all_invalid", "frame_timeout"],
)
def test_raw_frame_invalidity_does_not_fabricate_range(diagnostic_binary, tmp_path, scenario):
    r = run_case(diagnostic_binary, tmp_path / "run", scenario)
    assert r["valid_raw_frames"] == 0 and r["status"] == "FAIL"
    assert r["invalid_or_timeout_frames"] == 4
    assert r["reached_stages"][-1] == "DEPTH_STREAM_STARTED"


@pytest.mark.parametrize("scenario", ["init_hang", "open_hang", "read_hang", "cleanup_hang"])
def test_hung_native_operation_is_bounded(diagnostic_binary, tmp_path, scenario):
    start = time.monotonic()
    r = run_case(
        diagnostic_binary, tmp_path / "run", scenario, idle_timeout_s=0.2, total_timeout_s=1
    )
    assert time.monotonic() - start < 3
    assert r["status"] == "FAIL" and not r["cleanup_completed"]
    assert any(e["stage"] == "TIMEOUT" for e in r["errors"])


def test_disconnect_and_stale_frames_counted(diagnostic_binary, tmp_path):
    r = run_case(diagnostic_binary, tmp_path / "disconnect", "disconnect")
    assert r["status"] == "FAIL" and r["valid_raw_frames"] == 2 and r["cleanup_completed"]
    assert any(e.get("operation") == "read_frame" for e in r["errors"])
    stale = run_case(diagnostic_binary, tmp_path / "stale", "stale")
    assert stale["valid_raw_frames"] == 1 and stale["invalid_or_timeout_frames"] == 3
    assert stale["status"] == "FAIL" and stale["raw_capture_status"] == "PASS"
    assert not stale["depth_validated"]


def test_synthetic_helper_cannot_be_labeled_live(diagnostic_binary, tmp_path):
    env = os.environ.copy()
    r = supervise(
        [str(diagnostic_binary), "", "16", "16", "30", "1", "1"], tmp_path / "run", env=env
    )
    assert r["status"] == "FAIL" and not r["reached_stages"]
    assert any("origin mismatch" in e.get("detail", "") for e in r["errors"])


def test_stage_and_frame_metadata_forgeries_refused(tmp_path):
    messages = [
        {"schema": 1, "stage": "PROBE_STARTED", "origin": "synthetic", "host_s": 1},
        {"schema": 1, "stage": "DEPTH_VALIDATED", "host_s": 1},
    ]
    script = tmp_path / "forged.py"
    script.write_text(
        "print("
        + repr("ET13 " + json.dumps(messages[0]))
        + ",flush=True)\n"
        + "print("
        + repr("ET13 " + json.dumps(messages[1]))
        + ",flush=True)\n"
    )
    r = supervise([sys.executable, str(script)], tmp_path / "forged", origin="synthetic")
    assert r["status"] == "FAIL" and not r["depth_validated"] and not r["reached_stages"]


def descriptors(out_in_alt1=False):
    device = struct.pack(
        "<BBHBBBBHHHBBBB", 18, 1, 0x200, 0, 0, 0, 64, 0x2BC5, 0x403, 0x100, 0, 0, 0, 1
    )
    interface = bytes([9, 4, 0, 0, 2, 0xFF, 0, 0, 0])

    def endpoint(address):
        return bytes([7, 5, address, 2, 0, 2, 0])

    payload = interface + endpoint(0x81) + endpoint(0x82)
    if out_in_alt1:
        payload += bytes([9, 4, 0, 1, 1, 0xFF, 0, 0, 0]) + endpoint(0x01)
    config = struct.pack("<BBHBBBBB", 9, 2, 9 + len(payload), 1, 1, 0, 0x80, 250)
    return device + config + payload


def test_full_alternate_descriptors_not_confused_with_active_only():
    a = usb_descriptors(descriptors())
    assert not a["bulk_out_01_in_any_captured_alternate"]
    assert a["endpoint_zero"].startswith("implicit control")
    b = usb_descriptors(descriptors(True))
    assert b["bulk_out_01_in_any_captured_alternate"]
    assert b["configurations"][0]["interfaces"][1]["alternate"] == 1
    with pytest.raises(ValueError):
        usb_descriptors(descriptors()[:-1])
    broken = bytearray(descriptors())
    broken[18] = 0
    with pytest.raises(ValueError):
        usb_descriptors(bytes(broken))


def test_static_elf_architecture_and_bounds_without_loader(tmp_path):
    data = bytearray(64)
    data[:6] = b"\x7fELF\x02\x01"
    struct.pack_into("<HH", data, 16, 3, 183)
    struct.pack_into("<Q", data, 32, 64)
    struct.pack_into("<HH", data, 54, 56, 0)
    p = tmp_path / "synthetic.so"
    p.write_bytes(data)
    assert elf_inventory(p)["architecture"] == "aarch64"
    data[18:20] = struct.pack("<H", 62)
    p.write_bytes(data)
    assert elf_inventory(p)["architecture"] == "x86_64"
    struct.pack_into("<H", data, 56, 10)
    p.write_bytes(data)
    with pytest.raises(ValueError):
        elf_inventory(p)


def test_cannot_launch_reports_failure_without_advancing_state(tmp_path):
    r = supervise(["/no/such/diagnostic"], tmp_path / "missing", origin="synthetic")
    assert r["status"] == "FAIL" and r["errors"][0]["stage"] == "LAUNCH_FAILED"
    assert not r["reached_stages"] and not r["hardware_qualified"]


def test_invalid_frame_summary_never_credits_valid_depth(tmp_path):
    stages = [
        {"schema": 1, "host_s": 1, "stage": "PROBE_STARTED", "origin": "synthetic"},
        {"schema": 1, "host_s": 1, "stage": "DEVICE_ENUMERATED", "vid": 0x2BC5, "pid": 0x0403},
    ]
    stages += [
        {"schema": 1, "host_s": 1, "stage": s}
        for s in ("DEVICE_OPENED", "DEPTH_STREAM_CREATED", "DEPTH_STREAM_STARTED")
    ]
    stages.append(
        {
            "schema": 1,
            "host_s": 1,
            "stage": "VALID_DEPTH_FRAME_RECEIVED",
            "width": 16,
            "height": 16,
            "stride_bytes": 32,
            "pixel_format": 100,
            "scale_m": 0.001,
            "sequence": 1,
            "sensor_us": 1,
            "valid_pixels": 256,
            "invalid_pixels": -1,
            "minimum_axial_m": 1,
            "median_axial_m": 1,
            "maximum_axial_m": 1,
            "units_verified": False,
            "alignment_verified": False,
        }
    )
    path = tmp_path / "malformed.py"
    path.write_text(
        "\n".join("print(" + repr("ET13 " + json.dumps(v)) + ",flush=True)" for v in stages)
    )
    r = supervise([sys.executable, str(path)], tmp_path / "run", origin="synthetic")
    assert r["status"] == "FAIL" and r["valid_raw_frames"] == 0
    assert r["reached_stages"][-1] == "DEPTH_STREAM_STARTED"
    assert r["stage_status"]["VALID_DEPTH_FRAME_RECEIVED"] == "NOT TESTED"
