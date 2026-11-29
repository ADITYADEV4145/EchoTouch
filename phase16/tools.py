"""Validate/readiness/fault export. Launch remains echotouch.run --runtime-config."""

import argparse
import hashlib
import json
import platform
import shutil
from collections import Counter, deque
from pathlib import Path

from echotouch.jsonio import loads
from echotouch.runtime.config import RuntimeConfig
from echotouch.runtime.contracts import Mode
from echotouch.runtime.ledger import latency_summary
from echotouch.runtime.readiness import startup_report
from phase12.common import save, sha


def readiness(config, *, inspect_usb=False):
    report = startup_report(config)
    report["target_os_architecture"] = {
        "os": platform.system(),
        "machine": platform.machine(),
        "status": "PASS"
        if platform.system() == "Linux" and platform.machine() in ("arm64", "aarch64")
        else "NOT TESTED",
        "scope": "architecture does not identify VENTUNO Q",
    }
    if inspect_usb:
        from echotouch.sensors.uvc import ASTRA_RGB, verify_identity

        try:
            identity = verify_identity(ASTRA_RGB)
            # Keep unique hardware/path fields in private local report, not public repository.
            report["usb_rgb_identity"] = identity
        except (OSError, ValueError) as exc:
            report["usb_rgb_identity"] = {
                "status": "BLOCKED",
                "error": type(exc).__name__ + ":" + str(exc),
            }
    software_ok = all(
        g["status"] == "PASS"
        for g in report["gates"]
        if g["gate"] == "config"
        or g["gate"].startswith("dependency:")
        or (g["gate"] == "model_checksum" and config.input.model_config)
    )
    if config.transport.kind == "native":
        software_ok = software_ok and shutil.which("c++") is not None
    report["required_software_available"] = software_ok
    report["live_hardware_ready"] = False
    report["safe_diagnostic_startable"] = software_ok and config.mode != Mode.LIVE_RGBD_DIAGNOSTIC
    report["scope"] = (
        "Static preflight only. Actual camera/model/controller require startup evidence."
    )
    return report


def fault_export(trace):
    if trace.stat().st_size > 268435456:
        raise ValueError("trace byte limit")
    states = Counter()
    failures = []
    samples = deque(maxlen=4096)
    frames = 0
    commands = 0
    with trace.open("rb") as stream:
        for _i in range(50000):
            line = stream.readline(524289)
            if not line:
                break
            if len(line) > 524288:
                raise ValueError("trace record limit")
            row = loads(line)
            if row.get("schema") == "echotouch.runtime.trace.v1":
                frames += 1
                states[row["safety_state"]] += 1
                if row.get("causal"):
                    samples.append(row["causal"]["timestamps_ns"])
                if row["reasons"] or row["injected_faults"]:
                    if len(failures) < 1000:
                        failures.append(
                            {
                                k: row.get(k)
                                for k in (
                                    "correlation_id",
                                    "safety_state",
                                    "reasons",
                                    "injected_faults",
                                )
                            }
                        )
            elif row.get("schema") == "echotouch.runtime.delivery.v2":
                commands += 1
                if row["entry"].get("timestamps_ns"):
                    samples.append(row["entry"]["timestamps_ns"])
                if (
                    row["entry"]["state"] in ("delivery_failed", "native_refused")
                    and len(failures) < 1000
                ):
                    failures.append(
                        {k: row.get(k) for k in ("frame_correlation_id", "command_id", "entry")}
                    )
        else:
            if stream.read(1):
                raise ValueError("trace row limit")
    return {
        "schema": 1,
        "trace_sha256": sha(trace),
        "frames": frames,
        "delivery_events": commands,
        "states": dict(states),
        "failures": failures,
        "failure_export_limit": 1000,
        "latency_window": len(samples),
        "latency": latency_summary(samples),
        "physical_actuation_latency_ms": None,
        "physical_guidance": False,
    }


def feedback_signature(directory):
    digest = hashlib.sha256()
    trace = Path(directory) / "trace.jsonl"
    if trace.stat().st_size > 268435456:
        raise ValueError("trace byte limit")
    with trace.open("rb") as stream:
        for _i in range(50000):
            line = stream.readline(524289)
            if not line:
                break
            if len(line) > 524288:
                raise ValueError("trace event limit")
            row = loads(line)
            entry = row.get("entry", {})
            if row.get("schema") == "echotouch.runtime.delivery.v2" and entry.get("intent_id"):
                logical = {k: entry.get(k) for k in ("intent_id", "state", "feedback")}
                digest.update(json.dumps(logical, sort_keys=True).encode())
        else:
            if stream.read(1):
                raise ValueError("trace row limit")
    return digest.hexdigest()


def compare(first, second):
    a, b = (json.loads((Path(p) / "summary.json").read_text()) for p in (first, second))
    checks = {
        "abstract_decisions_identical": a["abstract_decision_sha256"]
        == b["abstract_decision_sha256"],
        "frozen_inputs_identical": a["inputs_sha256"] == b["inputs_sha256"],
        "effective_policy_identical": a["effective_risk_policy"] == b["effective_risk_policy"]
        and a["config"]["scheduler_method"] == b["config"]["scheduler_method"],
        "operator_activation_equivalent": a["operator_activation_requested"]
        == b["operator_activation_requested"],
        "delivery_feedback_equivalent": feedback_signature(first) == feedback_signature(second),
    }
    return {
        "status": "PASS" if all(checks.values()) else "FAIL",
        **checks,
        "first": a["abstract_decision_sha256"],
        "second": b["abstract_decision_sha256"],
        "physical_timing_deterministic": False,
        "scope": "Equivalent inputs/policy/operator/feedback; clocks and physical timings excluded",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("validate", "readiness", "fault-export", "compare"))
    p.add_argument("--config", type=Path, default=Path("configs/phase16/live_rgb.json"))
    p.add_argument("--trace", type=Path)
    p.add_argument("--first", type=Path)
    p.add_argument("--second", type=Path)
    p.add_argument("--inspect-usb", action="store_true")
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        raise FileExistsError(a.output)
    if a.command in ("validate", "readiness"):
        try:
            c = RuntimeConfig.load(a.config)
            report = readiness(c, inspect_usb=a.inspect_usb)
        except (ValueError, TypeError, PermissionError, OSError) as exc:
            report = {
                "schema": 2,
                "status": "FAIL",
                "error": type(exc).__name__,
                "reason": str(exc),
                "physical_output": False,
                "guidance_available": False,
            }
    elif a.command == "fault-export":
        if not a.trace:
            p.error("--trace required")
        report = fault_export(a.trace)
    else:
        if not a.first or not a.second:
            p.error("--first/--second required")
        report = compare(a.first, a.second)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    save(a.output, report)
    print(json.dumps(report, sort_keys=True))
    if report.get("status") == "FAIL":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
