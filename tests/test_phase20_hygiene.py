"""Audit evidence refuses unavailable metrics and uninstrumented success."""

from phase20.endurance import assess
from phase20.sanitizers import classify


def test_sanitizer_negative_control_requires_actual_diagnostic():
    assert not classify(0, "", negative=True)
    assert not classify(1, "unrelated crash", negative=True)
    assert classify(1, "ERROR: AddressSanitizer: heap-buffer-overflow", negative=True)
    assert classify(0, "PASS", negative=False)
    assert not classify(0, "runtime error: overflow", negative=False)


def test_endurance_cannot_promote_missing_measurements_or_short_run():
    rows = [{"rss_bytes": None, "fds": 4, "success": True}] * 5
    assert assess(rows, 300)["status"] == "INCOMPLETE"
    rows = [{"rss_bytes": 1000000, "fds": 4, "success": True}] * 5
    assert assess(rows, 1)["status"] == "INCOMPLETE"
    assert assess(rows, 300)["status"] == "PASS"
    assert assess([dict(r, success=False) for r in rows], 300)["status"] == "FAIL"
    rows[-1] = dict(rows[-1], fds=30)
    assert assess(rows, 300)["status"] == "FAIL"


def test_service_rejects_changed_safety_directive(tmp_path):
    from pathlib import Path

    import pytest

    from phase20.service import inspect

    original = Path("deployment/phase16/echotouch-diagnostic.service")
    altered = tmp_path / "changed.service"
    altered.write_text(original.read_text().replace("Restart=no", "Restart=always"))
    with pytest.raises(ValueError):
        inspect(altered)


def test_register_covers_all_subsystems_without_promoting_hardware():
    from phase20.audit import build

    rows = build()
    assert len(rows) == 29 and {r["priority"] for r in rows} == set("ABCDEFG")
    assert next(r for r in rows if r["id"] == "depth_stream")["physical_status"] == "FAIL"
    assert all(r["hardware_dependencies"] and r["remaining_work"] for r in rows)
