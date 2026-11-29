"""Evidence-bound release audit; this tool cannot grant physical/institutional approval."""

import argparse
import csv
import json
from pathlib import Path

from echotouch.jsonio import read_json
from echotouch.runtime.config import reference_sha
from phase19.bench import STATUSES

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = frozenset(
    (
        "camera_identity",
        "depth_stream",
        "calibration",
        "rgbd_alignment",
        "clock_sync",
        "perception",
        "tracking",
        "hazard_scoring",
        "scheduling",
        "controller_firmware",
        "motor_behavior",
        "ble_link",
        "emergency_disable",
        "watchdogs",
        "power_integrity",
        "thermal_reliability",
        "cane_mount",
        "event_tracing",
        "fault_recovery",
        "diagnostic_startup",
        "operator_enable",
        "stop_all",
        "guidance_unavailable",
        "reboot_off",
        "critical_fault_off",
        "accessible_controls",
        "source_reproducibility",
        "institutional_review",
        "participant_readiness",
    )
)


def review_gates(rows):
    by_id = {r["id"]: r for r in rows}
    if set(by_id) != REQUIRED:
        raise ValueError("every required capability must remain in audit")
    specs = [
        (
            "G1",
            "Individual subsystem verification",
            (
                "depth_stream",
                "calibration",
                "rgbd_alignment",
                "clock_sync",
                "controller_firmware",
                "motor_behavior",
            ),
        ),
        (
            "G2",
            "Integrated bench reliability",
            ("ble_link", "power_integrity", "thermal_reliability", "cane_mount", "fault_recovery"),
        ),
        (
            "G3",
            "Safety and fault validation",
            ("emergency_disable", "watchdogs", "stop_all", "critical_fault_off", "reboot_off"),
        ),
        ("G4", "Research protocol and institutional clearance", ("institutional_review",)),
        (
            "G5",
            "Supervised participant evaluation readiness",
            ("participant_readiness", "accessible_controls"),
        ),
    ]
    return [
        {
            "gate": key,
            "name": title,
            "decision": "NO-GO",
            "status": "FAIL" if any(by_id[k]["status"] == "FAIL" for k in needed) else "BLOCKED",
            "required_capabilities": list(needed),
            "reason": (
                "No qualified physical/participant release implementation "
                "or accepted institutional authorization; software PASS/edited JSON cannot unlock"
            ),
            "formal_approval": False,
        }
        for key, title, needed in specs
    ]


def audit(path=ROOT / "configs/phase19/capabilities.json"):
    reference_sha(path)
    rows = read_json(path)
    if (
        not isinstance(rows, list)
        or len(rows) != len(REQUIRED)
        or {r.get("id") for r in rows} != REQUIRED
    ):
        raise ValueError("complete unique capability matrix required")
    bound = []
    for original in rows:
        row = dict(original)
        needed = {
            "id",
            "requirement",
            "implementation_status",
            "implementation",
            "automated_test_status",
            "automated_tests",
            "hardware_status",
            "hardware_evidence",
            "measured_performance",
            "known_failure_modes",
            "residual_risk",
            "status",
            "next_action",
            "evidence_refs",
            "evidence_scope",
        }
        if set(row) != needed or any(
            row[k] not in STATUSES
            for k in ("implementation_status", "automated_test_status", "hardware_status", "status")
        ):
            raise ValueError("exact matrix fields and allowed statuses required")
        if not isinstance(row["evidence_refs"], list) or not row["evidence_refs"]:
            raise ValueError("evidence references required")
        row["evidence_sha256"] = {}
        for ref in row["evidence_refs"]:
            p = (ROOT / ref).resolve()
            if not p.is_relative_to(ROOT) or not p.is_file():
                raise ValueError("missing/outside evidence reference")
            row["evidence_sha256"][ref] = reference_sha(p, 67108864)
        bound.append(row)
    return {
        "schema": 1,
        "capabilities": bound,
        "review_gates": review_gates(bound),
        "software_demonstration": "GO: scoped offline/native, no physical/human output",
        "live_diagnostic": "Config supported; fresh exact-device validation NOT TESTED",
        "physical_guidance_available": False,
        "supervised_research_available": False,
        "formal_safety_certification": False,
        "institutional_approval": False,
        "institution": "TBD",
        "research_office": "TBD",
        "principal_investigator": "TBD",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--matrix", type=Path, default=ROOT / "configs/phase19/capabilities.json")
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        raise FileExistsError(a.output)
    report = audit(a.matrix)
    a.output.mkdir(parents=True, mode=0o700)
    (a.output / "evidence.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    rows = report["capabilities"]
    with (a.output / "evidence.csv").open("x", newline="") as stream:
        w = csv.DictWriter(stream, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(
            {
                k: json.dumps(v, sort_keys=True) if isinstance(v, (dict, list)) else v
                for k, v in r.items()
            }
            for r in rows
        )
    (a.output / "GO_NO_GO.md").write_text(
        "# Research release review\n\nSoftware-only demonstration: scoped GO.\n\n"
        + "\n".join(
            f"- {g['gate']} {g['name']}: **{g['decision']} ({g['status']})**"
            for g in report["review_gates"]
        )
        + "\n\nNot formal safety certification or institutional approval. "
        "Physical/user trials not performed.\n"
    )
    print(
        json.dumps(
            {"requirements": len(rows), "physical_guidance": False, "supervised_research": False}
        )
    )


if __name__ == "__main__":
    main()
