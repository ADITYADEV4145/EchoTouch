import hashlib
import json
from pathlib import Path

import pytest

from deployment.bench import new_ledger, validate
from deployment.telemetry import summarize

SUITE = json.loads((Path(__file__).parents[1] / "bench_suite.json").read_text())


def test_new_suite_cannot_claim_hardware_execution(tmp_path):
    ledger = new_ledger(SUITE)
    report = validate(SUITE, ledger, tmp_path)
    assert report["counts"] == {"not_run": 11, "blocked": 0, "pass": 0, "fail": 0}
    assert not report["physical_tests_performed"]


def physical_fixture(tmp_path):
    """Synthetic validator fixture only; never exported as a real hardware report."""
    ledger = new_ledger(SUITE)
    for key in (
        "run_id",
        "operator",
        "device_id",
        "hardware_revision",
        "os_image",
        "runtime_versions",
        "instrument_calibration",
    ):
        ledger[key] = "synthetic unit-test fixture"
    ledger["physical_tests_performed"] = True
    test = ledger["tests"][0]
    test.update(status="pass", evidence_kind="physical", criteria_review_id="fixture-only")
    test["measurements"] = {key: 1 for key in SUITE["tests"][0]["required_measurements"]}
    test["approved_criteria"] = {key: {"op": "eq", "limit": 1} for key in test["measurements"]}
    data = b"synthetic validator bytes, not an actual instrument capture"
    (tmp_path / "fixture.txt").write_bytes(data)
    test["artifacts"] = [{"path": "fixture.txt", "sha256": hashlib.sha256(data).hexdigest()}]
    return ledger, test


def test_validator_checks_hashes_criteria_and_complete_metrics(tmp_path):
    ledger, row = physical_fixture(tmp_path)
    assert validate(SUITE, ledger, tmp_path)["counts"]["pass"] == 1
    row["measurements"]["attempts"] = 2
    with pytest.raises(ValueError, match="contradicts"):
        validate(SUITE, ledger, tmp_path)


@pytest.mark.parametrize(
    "mutation", ["simulation", "hash", "traversal", "metadata", "nan", "missing"]
)
def test_invalid_physical_claims_rejected(tmp_path, mutation):
    ledger, row = physical_fixture(tmp_path)
    if mutation == "simulation":
        row["evidence_kind"] = "simulation"
    elif mutation == "hash":
        row["artifacts"][0]["sha256"] = "0" * 64
    elif mutation == "traversal":
        row["artifacts"][0]["path"] = "../outside.txt"
    elif mutation == "metadata":
        ledger["device_id"] = None
    elif mutation == "nan":
        row["measurements"]["attempts"] = float("nan")
    else:
        del row["measurements"]["attempts"]
    with pytest.raises(ValueError):
        validate(SUITE, ledger, tmp_path)


def test_failed_physical_run_can_retain_incomplete_measurements(tmp_path):
    ledger, row = physical_fixture(tmp_path)
    row.update(status="fail", failure_reason="injected fixture crash before final sample")
    row["measurements"] = {}
    assert validate(SUITE, ledger, tmp_path)["counts"]["fail"] == 1


def test_sampled_power_integration_uses_time_not_frame_average():
    report = summarize(
        "power",
        [
            {"t_s": 0, "voltage_v": 2, "current_a": 1},
            {"t_s": 2, "voltage_v": 2, "current_a": 3},
            {"t_s": 3, "voltage_v": 2, "current_a": 1},
        ],
    )
    assert report["mean_power_w"] == 4
    assert report["energy_wh"] == pytest.approx(12 / 3600)
    assert report["peak_power_w"] == 6


def test_latency_misses_remain_separate_from_conditional_latency():
    report = summarize(
        "latency",
        [
            {"event_id": "a", "capture_ms": 0, "onset_ms": 10},
            {"event_id": "b", "capture_ms": 100, "onset_ms": ""},
            {"event_id": "c", "capture_ms": 200, "onset_ms": 230},
        ],
    )
    assert report["missed_events"] == 1
    assert report["latency_mean_ms"] == 20
    assert report["latency_p95_ms"] == 29
    assert (
        summarize("latency", [{"event_id": "a", "capture_ms": 0, "onset_ms": ""}])["latency_p95_ms"]
        is None
    )


@pytest.mark.parametrize("times", [[0], [0, 0], [1, 0], [-1, 2]])
def test_bad_telemetry_time_rejected(times):
    with pytest.raises(ValueError):
        summarize("power", [{"t_s": t, "voltage_v": 5, "current_a": 1} for t in times])


def test_thermal_summary_is_sample_maximum():
    rows = [
        {"t_s": t, "ambient_c": 20, "board_c": 40 + t, "case_c": 25 + t, "battery_c": 22 + t}
        for t in (0, 10)
    ]
    result = summarize("thermal", rows)
    assert result["board_max_c"] == 50 and result["duration_s"] == 10
