"""Rebuild the source-bound subsystem register without upgrading physical evidence."""

import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path

from phase19.assurance import audit

GROUPS = {
    "A": {"camera_identity", "depth_stream"},
    "B": {"calibration", "rgbd_alignment", "clock_sync"},
    "C": {
        "controller_firmware",
        "motor_behavior",
        "ble_link",
        "emergency_disable",
        "watchdogs",
        "accessible_controls",
        "stop_all",
        "reboot_off",
        "critical_fault_off",
    },
    "D": {
        "event_tracing",
        "fault_recovery",
        "diagnostic_startup",
        "operator_enable",
        "guidance_unavailable",
    },
    "E": {"power_integrity", "thermal_reliability", "cane_mount"},
    "F": {"perception", "tracking", "hazard_scoring", "scheduling", "source_reproducibility"},
    "G": {"institutional_review", "participant_readiness"},
}
DEPENDENCIES = {
    "A": "Exact Astra0403/0501 and VENTUNO identity; supported legacy ARM64 SDK pairing",
    "B": "Genuine depth, surveyed targets, independent clock/reference, stable measured mount",
    "C": (
        "Confirmed XIAO Sense, four DRV2605L, TCA9548A, four motors, safe "
        "supply/cutoff, instruments"
    ),
    "D": "Qualified sensor+calibration and separately qualified controller/radio/cutoff",
    "E": "Measured cane assembly, protected supply, meters/probes, fixture and reviewed limits",
    "F": "Independently annotated licensed held-out real recordings; hardware timing if claimed",
    "G": (
        "Named PI/institution/office, written determination, accepted "
        "bench safety, accessibility input"
    ),
}
IMPLEMENTATIONS = {
    "camera_identity": "Exact-identity Astra UVC adapter and read-only sysfs/ELF inventory",
    "depth_stream": "Isolated OpenNI adapter/probe; known failing profile is retry-gated",
    "calibration": "Versioned metrology fitting/validation and explicit pending physical profile",
    "rgbd_alignment": (
        "One-use synchronizer, transform/mask/support checks; physical profile absent"
    ),
    "clock_sync": "Named clock/offset/drift contracts and external-event analysis",
    "perception": "Pinned YOLOX Nano ONNX isolated CPU inference; no QNN provider evidence",
    "tracking": (
        "Conservative class/IoU bounded RGB tracks, image-motion diagnostics; no metric RGB TTC"
    ),
    "hazard_scoring": "Interpretable HazardEngine with source/metric/motion uncertainty gates",
    "scheduling": "A/B/C plus fixed/context/gated controls, bounded queues/budgets/history",
    "controller_firmware": (
        "v4 portable controller and compile-gated XIAO sketch; legacy v2/v3 preserved"
    ),
    "motor_behavior": "Four independent requested RTP timelines and injected nonphysical HAL",
    "ble_link": "Serial/native/PTY and optional secured BLE framing; real radio unqualified",
    "emergency_disable": (
        "Debounced events and persistent latch; independent physical cutoff unresolved"
    ),
    "watchdogs": (
        "Source/loop/command expiry and intended MCU timer/watchdog; no electrical stop proof"
    ),
    "power_integrity": (
        "Budget/measurement protocol, optional profile-bound Linux monitor; no qualified battery"
    ),
    "thermal_reliability": (
        "Read-only labeled Linux thermal monitoring; no target enclosure acceptance data"
    ),
    "cane_mount": (
        "Interface/strain/optical/balance plan; camera at handle, processor separately carried"
    ),
    "event_tracing": "Bounded causal ledger T1–T7; physical T8 null",
    "fault_recovery": "Central health supervisor, operator revocation, bounded source recovery",
    "diagnostic_startup": "Release diagnostic default and transport-none service wrapper/template",
    "operator_enable": (
        "Explicit native enable; guarded lower-level physical bench path remains unqualified"
    ),
    "stop_all": (
        "Priority STOP/DISABLE and finally cleanup, tested native; operating transport required"
    ),
    "guidance_unavailable": (
        "No executable validated/public/participant guidance; RGB distances null"
    ),
    "reboot_off": (
        "Startup-off native core and intended consumed one-boot token; flash atomicity untested"
    ),
    "critical_fault_off": (
        "Central critical fault latch and output revocation; physical output unknown"
    ),
    "accessible_controls": (
        "Two-button mappings, candidate patterns and accessible draft instructions"
    ),
    "source_reproducibility": (
        "Frozen inputs/source/config/lock/metrics, manifests and scoped release bundle"
    ),
    "institutional_review": "Draft questions/consent/data plan; PI/institution/office=TBD",
    "participant_readiness": (
        "Stationary draft and future mobility proposal; no approved participant mode"
    ),
}


def build():
    rows = []
    for r in audit()["capabilities"]:
        group = next(g for g, ids in GROUPS.items() if r["id"] in ids)
        rows.append(
            {
                "id": r["id"],
                "priority": group,
                "requirement": r["requirement"],
                "current_implementation": IMPLEMENTATIONS[r["id"]],
                "verified_functionality": r["measured_performance"],
                "hardware_dependencies": DEPENDENCIES[group],
                "automated_evidence": "Phase20 full suite and scoped reruns: TEST_RESULTS.md; "
                "component historical receipt: " + "; ".join(r["evidence_refs"]),
                "physical_test_evidence": r["hardware_evidence"],
                "physical_status": r["hardware_status"],
                "known_bugs_or_unverified_risks": r["known_failure_modes"]
                + " (risk unless a specific failure is measured; see MASTER_STATUS.md)",
                "reproducibility_status": "Hash-bound handoffs; frozen replay "
                "verified locally; target/physical acceptance not reproducible from unit fixtures",
                "remaining_work": r["next_action"],
                "closure_test": "Measured lab record and independent acceptance review per "
                "PHYSICAL_INTEGRATION.md; software-only evidence cannot close physical requirement",
            }
        )
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=False)
    rows = build()
    with (a.output / "requirements.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (a.output / "requirements.json").write_text(json.dumps(rows, indent=2) + "\n")
    reports = sorted(
        {
            p
            for p in Path("docs").rglob("*.md")
            if "phase20" not in p.parts
            and any(k in p.name for k in ("REPORT", "HANDOFF", "ACCEPTANCE"))
        }
    )
    manifests = [
        {
            "path": str(p),
            "bytes": p.stat().st_size,
            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
        }
        for p in reports
    ]
    (a.output / "handoffs.json").write_text(json.dumps(manifests, indent=2) + "\n")
    history = subprocess.check_output(["git", "log", "-25", "--format=%h %s"], text=True)
    (a.output / "history.txt").write_text(history)
    print(json.dumps({"subsystems": len(rows), "handoffs_and_acceptance": len(reports)}))


if __name__ == "__main__":
    main()
