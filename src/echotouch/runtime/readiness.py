"""Mode contracts and evidence-limited startup gates, never a guidance certificate."""

import hashlib
import importlib.util
from dataclasses import asdict
from pathlib import Path

from echotouch.metrology.profile import Profile, validate_bundle
from echotouch.rgbd.calibration import Calibration
from echotouch.runtime.contracts import Mode
from echotouch.vision.backend import ModelConfig

CONTRACTS = {
    Mode.SIMULATION: ("synthetic generator", "virtual native controller only"),
    Mode.REPLAY: ("pinned recording", "virtual synthetic evidence only"),
    Mode.LIVE_RGB_DIAGNOSTIC: ("exact RGB device and pinned model", "no haptic output"),
    Mode.LIVE_RGBD_DIAGNOSTIC: (
        "exact RGB/depth devices, units, clocks, profile",
        "diagnostics only",
    ),
    Mode.HAPTIC_BENCH_TEST: (
        "v4 native or exact physical controller",
        "native virtual pulse; physical read-only",
    ),
    Mode.INTEGRATED_BENCH_TEST: (
        "explicit source/model and v4 controller",
        "native virtual synthetic evidence; physical read-only",
    ),
    Mode.VALIDATED_GUIDANCE: ("all independent physical acceptance", "UNAVAILABLE"),
}


def startup_report(config, *, caps=None, status=None, camera=None):
    def gate(name, state, evidence):
        return {"gate": name, "status": state, "evidence": evidence}

    required, permitted = CONTRACTS.get(config.mode, ("legacy schema1", "preserved legacy rules"))
    rows = [gate("config", "PASS", config.checksum())]
    for name in (
        "numpy",
        *(("onnxruntime", "cv2") if config.input.kind in ("live", "rgb_recording") else ()),
    ):
        rows.append(
            gate(
                "dependency:" + name, "PASS" if importlib.util.find_spec(name) else "BLOCKED", name
            )
        )
    if config.input.model_config:
        model = ModelConfig.load(config.input.model_config)
        try:
            with Path(model.path).open("rb") as stream:
                checksum = hashlib.file_digest(stream, "sha256").hexdigest()
            rows.append(
                gate(
                    "model_checksum", "PASS" if checksum == model.sha256 else "FAIL", model.model_id
                )
            )
        except OSError:
            rows.append(gate("model_checksum", "BLOCKED", "Pinned model unavailable"))
    else:
        rows.append(gate("model_checksum", "NOT APPLICABLE", "No model requested"))
    rows.append(
        gate(
            "camera_identity",
            "NOT TESTED" if config.input.kind == "live" else "PASS",
            "Actual source adapter enforces identity at acquisition"
            if config.input.kind == "live"
            else "explicit offline source",
        )
    )
    calibration = None
    if config.integration.geometry:
        calibration = Calibration.load(config.integration.geometry)
    profile = None
    if config.integration.profile:
        profile = Profile.load(config.integration.profile)
        bundle = validate_bundle(profile, calibration, config.integration.evidence_paths)
        rows.append(
            gate(
                "profile_companions",
                "PASS" if not bundle["companion_reasons"] else "BLOCKED",
                bundle["companion_reasons"],
            )
        )
    else:
        rows.append(gate("profile_companions", "BLOCKED", "No metrology profile"))
    rows.extend(
        [
            gate(
                "power_thermal_warnings",
                "NOT TESTED" if config.integration.health_profile else "NOT SUPPORTED",
                "Optional Linux telemetry; sensor mappings/thresholds require physical review"
                if config.integration.health_profile
                else "No reviewed power/thermal warning mapping installed",
            ),
            gate("live_depth", "BLOCKED", "Astra0403 open failure; no live depth authority"),
            gate(
                "physical_calibration",
                "BLOCKED",
                "Phase14 physical measurements absent; JSON cannot qualify",
            ),
            gate(
                "physical_watchdog",
                "NOT TESTED",
                "Compile/self-report is not independent cutoff proof",
            ),
            gate("physical_guidance", "BLOCKED", "No implemented qualified guidance path"),
        ]
    )
    if config.transport.kind != "none":
        good = caps is not None and caps.duration_ms == 1500
        rows.append(
            gate(
                "controller_v4",
                "PASS" if good else "NOT TESTED",
                "Native dry-run or physical self-reported handshake, not actuation evidence"
                if caps
                else "handshake pending",
            )
        )
        rows.append(
            gate(
                "emergency_clear",
                "PASS" if status and not status.flags & 16 else "BLOCKED",
                "actual status required",
            )
        )
        rows.append(
            gate(
                "controller_fault_clear",
                "PASS" if status and not status.flags & 8 else "BLOCKED",
                "actual status required",
            )
        )
    return {
        "schema": 2,
        "mode": config.mode,
        "required_hardware": required,
        "permitted_output": permitted,
        "gates": rows,
        "physical_output": False,
        "guidance_available": False,
        "profile_id": profile.profile_id if profile else None,
        "mode_transition_policy": "immutable within a session; restart/re-handshake required",
        "controller_snapshot": asdict(status) if status else None,
    }
