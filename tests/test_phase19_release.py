"""Release assurance controls, not physical certification or participant evidence."""

import copy
from dataclasses import replace

import pytest

from echotouch.runtime.config import RuntimeConfig, TransportConfig
from echotouch.runtime.contracts import Mode
from echotouch.runtime.safety import Health, State, Supervisor
from phase19.assurance import audit, review_gates
from phase19.bench import validate_record
from phase19.release import ReleaseMode, check_launch


def config(mode=Mode.SIMULATION, transport="none"):
    return RuntimeConfig(
        schema=2, mode=mode, transport=TransportConfig(kind=transport), max_frames=40
    )


def test_default_release_is_diagnostic_and_explicit_enable_required():
    c = config()
    r = check_launch(ReleaseMode.RESEARCH_SIMULATION, c)
    assert r["activate"] is False and r["physical_output"] is False
    assert (
        check_launch(
            ReleaseMode.RESEARCH_SIMULATION,
            replace(c, transport=TransportConfig(kind="native")),
            operator_enable=True,
        )["activate"]
        is True
    )


def test_mode_mismatch_and_physical_link_are_refused():
    with pytest.raises(PermissionError):
        check_launch(ReleaseMode.BENCH_HAPTIC, config())
    c = RuntimeConfig(
        schema=2,
        mode=Mode.HAPTIC_BENCH_TEST,
        transport=TransportConfig(kind="serial", port="/dev/not-opened", device=1),
    )
    with pytest.raises(PermissionError):
        check_launch(ReleaseMode.BENCH_HAPTIC, c)


def test_pulse_requires_bench_native_and_operator():
    c = config(Mode.HAPTIC_BENCH_TEST, "native")
    with pytest.raises(PermissionError):
        check_launch(ReleaseMode.BENCH_HAPTIC, c, pulse=0)
    r = check_launch(ReleaseMode.BENCH_HAPTIC, c, pulse=0, operator_enable=True)
    assert r["bench_pulse"] == 0 and not r["activate"] and not r["physical_output"]
    with pytest.raises(PermissionError):
        check_launch(ReleaseMode.RESEARCH_SIMULATION, config(), pulse=0, operator_enable=True)


def test_supervised_and_public_guidance_cannot_be_selected():
    with pytest.raises(PermissionError):
        check_launch(ReleaseMode.SUPERVISED_RESEARCH, config(), operator_enable=True)
    with pytest.raises(ValueError):
        ReleaseMode("PUBLIC_GUIDANCE")
    with pytest.raises(PermissionError):
        RuntimeConfig(schema=2, mode="VALIDATED_GUIDANCE")


def test_real_input_cannot_be_presented_as_simulation_or_enable_live():
    c = RuntimeConfig.load("configs/phase16/live_rgb.json")
    with pytest.raises(PermissionError):
        check_launch(ReleaseMode.RESEARCH_SIMULATION, c)
    with pytest.raises(PermissionError):
        check_launch(ReleaseMode.LIVE_DIAGNOSTIC, c, operator_enable=True)
    assert check_launch(ReleaseMode.LIVE_DIAGNOSTIC, c)["activate"] is False


def test_gate_report_cannot_promote_software_or_edited_passes_to_participants():
    r = audit()
    assert len(r["capabilities"]) >= 21
    assert all(g["decision"] == "NO-GO" for g in review_gates(r["capabilities"]))
    fabricated = copy.deepcopy(r["capabilities"])
    for row in fabricated:
        row.update(
            status="PASS",
            implementation_status="PASS",
            automated_test_status="PASS",
            hardware_status="PASS",
        )
    assert all(g["decision"] == "NO-GO" for g in review_gates(fabricated))


def test_audit_missing_or_changed_reference_refuses_pass(tmp_path):
    import json

    p = tmp_path / "caps.json"
    original = audit()["capabilities"]
    original[0]["evidence_refs"] = ["not-a-real-evidence-file.json"]
    p.write_text(json.dumps(original))
    with pytest.raises(ValueError):
        audit(p)


@pytest.mark.parametrize("critical", ("emergency", "power_warning", "thermal_warning"))
@pytest.mark.parametrize(
    "state",
    (
        State.STARTING,
        State.DIAGNOSTIC,
        State.READY_FOR_VALIDATION,
        State.READY_FOR_BENCH,
        State.BENCH_ACTIVE,
        State.GUIDANCE_UNAVAILABLE,
        State.DEGRADED,
        State.FAULT,
    ),
)
def test_critical_faults_latch_from_every_reachable_state(state, critical):
    s = Supervisor(Mode.SIMULATION, integration=True)
    if state == State.BENCH_ACTIVE:
        s.transition(State.READY_FOR_BENCH, 0)
    s.transition(state, 0)
    h = replace(Health(operator=True), **{critical: True})
    assert s.update(h, 1) == State.FAULT
    assert not s.virtual_allowed(h) and not s.bench_allowed(h)
    assert s.update(Health(), 2) == State.FAULT


@pytest.mark.parametrize(
    "field",
    (
        "camera",
        "fresh",
        "inference",
        "resources",
        "controller",
        "ack",
        "tracks",
        "firmware_watchdog",
        "depth",
        "calibration",
    ),
)
def test_loss_of_required_health_removes_virtual_permission(field):
    h = Health(depth=True, calibration=True, controller=True, firmware_watchdog=True, operator=True)
    s = Supervisor(Mode.SIMULATION, integration=True)
    s.update(h, 0)
    assert s.virtual_allowed(h)
    h = replace(h, **{field: False})
    s.update(h, 1)
    assert not s.virtual_allowed(h)


def test_shutdown_is_terminal_and_guidance_transition_always_denied():
    s = Supervisor(Mode.SIMULATION, integration=True)
    with pytest.raises(PermissionError):
        s.transition(State.GUIDANCE_ENABLED, 0)
    s.transition(State.SHUTDOWN, 1)
    assert s.update(Health(emergency=True), 2) == State.SHUTDOWN


def test_blank_and_claimed_physical_bench_records_do_not_become_evidence():
    r = validate_record(
        {
            "schema": 1,
            "test_id": "STATIC_TARGET",
            "status": "NOT TESTED",
            "scope": "physical",
            "session_id": None,
            "assembly_id": None,
            "operator": None,
            "criteria_sha256": None,
            "instrument_ids": [],
            "raw_evidence_sha256": [],
            "expected": None,
            "observed": None,
            "timing_ms": None,
            "notes": "Not performed",
        }
    )
    assert r["status"] == "NOT TESTED"
    with pytest.raises(ValueError):
        validate_record({**r, "status": "PASS"})


def test_unreviewed_record_cannot_assert_formal_clearance():
    with pytest.raises(ValueError):
        validate_record({"schema": 1, "test_id": "x", "status": "PASS", "irb_approved": True})


def test_executable_state_matrix_preserves_scope():
    from phase19.verify import supervisor_matrix

    rows = supervisor_matrix()
    assert len(rows) == 503 and all(
        r["status"] == "PASS" and r["output_permission"] is False for r in rows
    )
    assert all("supervisor only" in r["scope"] for r in rows)


def test_compiled_controller_release_checks_are_nonphysical(tmp_path):
    from echotouch.wristband.cli import build_native
    from phase19.verify import native_checks

    rows = native_checks(build_native(tmp_path / "native.so"))
    assert len(rows) == 6 and all(
        r["status"] == "PASS" and r["physical_output_measured"] is False for r in rows
    )


def test_default_inspection_opens_no_runtime(tmp_path, monkeypatch):
    import json
    import sys

    import phase19.release as module

    def forbidden(*args, **kwargs):
        raise AssertionError("inspection must not instantiate runtime")

    monkeypatch.setattr(module, "Coordinator", forbidden)
    monkeypatch.setattr(sys, "argv", ["release", "--output", str(tmp_path / "inspect")])
    module.main()
    result = json.loads((tmp_path / "inspect/release.json").read_text())
    assert result["activate"] is False and result["participant_evaluation_authorized"] is False


def test_release_native_end_to_end_requires_operator(tmp_path):
    import asyncio

    from phase19.release import execute_release

    c = RuntimeConfig.load("configs/phase16/simulation.json")
    first = asyncio.run(execute_release(ReleaseMode.RESEARCH_SIMULATION, c, tmp_path / "off"))
    second = asyncio.run(
        execute_release(ReleaseMode.RESEARCH_SIMULATION, c, tmp_path / "on", operator_enable=True)
    )
    assert first["success"] and second["success"]
    assert first["counts"].get("native_acknowledged", 0) == 0
    assert second["counts"]["native_acknowledged"] == 3 and not second["physical_output"]


def test_research_bundle_has_explicit_external_data_and_no_physical_claim(tmp_path):
    import zipfile

    from phase19.package import build, verify_bundle

    out = tmp_path / "package"
    manifest = build(out)
    assert len(manifest["external_synthetic_artifacts"]) == 5
    assert (
        not manifest["supervised_research_available"]
        and not manifest["physical_guidance_available"]
    )
    assert verify_bundle(out)["status"] == "PASS"
    with zipfile.ZipFile(out / "research-release.zip", "a") as archive:
        name = next(iter(manifest["included_files"]))
        with pytest.warns(UserWarning):
            archive.writestr("repository/" + name, "altered")
    with pytest.raises(ValueError):
        verify_bundle(out)


def test_complete_simulated_record_is_not_physical_proof():
    row = {
        "schema": 1,
        "test_id": "fixture",
        "status": "PASS",
        "scope": "simulation",
        "session_id": "fixture-session",
        "assembly_id": "virtual-only",
        "operator": "automated-fixture",
        "criteria_sha256": "0" * 64,
        "instrument_ids": ["virtual-clock"],
        "raw_evidence_sha256": ["1" * 64],
        "expected": "off after expiry",
        "observed": "virtual callback off",
        "timing_ms": 60.0,
        "notes": "test fixture only",
    }
    assert validate_record(row)["scope"] == "simulation"


def test_all_physical_templates_and_fmea_remain_unperformed():
    import json
    from pathlib import Path

    records = json.loads(Path("configs/phase19/bench_templates.json").read_text())
    assert len(records) == 17 and all(validate_record(r)["status"] == "NOT TESTED" for r in records)
    risks = json.loads(Path("configs/phase19/fmea.json").read_text())
    assert len(risks) == 18 and len({r["id"] for r in risks}) == 18
    assert all(
        r["status"] == "BLOCKED"
        and r["risk_priority_number"] is None
        and r["occurrence_probability"] is None
        for r in risks
    )


def test_accessible_draft_has_no_enrollment_or_tracking():
    from html.parser import HTMLParser
    from pathlib import Path

    class Elements(HTMLParser):
        tags = []

        def handle_starttag(self, tag, attrs):
            self.tags.append(tag)

    parser = Elements()
    text = Path("docs/phase19/study/participant_information.html").read_text()
    parser.feed(text)
    assert "main" in parser.tags and "h1" in parser.tags
    assert not {"form", "input", "script", "iframe"} & set(parser.tags)
    assert "No study is open" in text and "TBD" in text and '<html lang="en">' in text
