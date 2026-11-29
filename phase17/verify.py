"""Deterministic analytic controls; invented fixture values are not physical data."""

import argparse
import json
from pathlib import Path

from echotouch.runtime.contracts import Mode
from echotouch.runtime.reliability import HealthProfile, apply_health, assess
from echotouch.runtime.safety import Health, State, Supervisor
from phase12.common import environment, save
from phase17.analysis import endurance, mechanical, power, wireless


def verify(output):
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    env = environment(
        output / "source",
        {"phase": 17, "type": "analytic_controls"},
        dataset="hand-authored fixtures, no physical measurements",
        seed=0,
    )
    inputs = {
        "mechanical": {
            "components": [
                {
                    "id": "cane",
                    "mass_kg": 1.0,
                    "x_m": 0.0,
                    "baseline": True,
                    "evidence": "synthetic_scale",
                },
                {
                    "id": "attachment",
                    "mass_kg": 0.2,
                    "x_m": 0.5,
                    "baseline": False,
                    "evidence": "synthetic_scale",
                },
            ]
        },
        "power": [
            {"t_s": i, "watts": 12.0, "domain": "synthetic_input", "evidence": "synthetic_meter"}
            for i in range(3)
        ],
        "wireless": [
            {"kind": "send", "session": "synthetic", "sequence": 1, "t_s": 1.0, "expiry_s": 2.0},
            {"kind": "ack", "session": "synthetic", "sequence": 1, "t_s": 1.1},
            {"kind": "ack", "session": "synthetic", "sequence": 1, "t_s": 1.2},
            {"kind": "send", "session": "synthetic", "sequence": 2, "t_s": 2.0, "expiry_s": 3.0},
        ],
        "short_endurance": [{"monotonic_s": i, "assessment": {"status": "PASS"}} for i in range(3)],
        "health": {
            "thermal": {"thermal_zone0:fixture": 80.0},
            "power": {},
            "memory_available_mb": 20.0,
        },
    }
    results = {
        "mechanical": mechanical(inputs["mechanical"]),
        "power": power(inputs["power"]),
        "wireless": wireless(inputs["wireless"]),
        "short_endurance": endurance(inputs["short_endurance"], 60),
        "missing_mechanical": mechanical({"components": []}),
    }
    a = assess(inputs["health"], HealthProfile(thermal_limits_c={"thermal_zone0:fixture": 70.0}))
    s = Supervisor(Mode.SIMULATION, integration=True)
    s.update(apply_health(Health(operator=True), a), 0)
    results["thermal_fault"] = {"assessment": a, "state": s.state}
    assert results["mechanical"]["added_mass_kg"] == 0.2
    assert abs(results["power"]["energy_wh"] - 24 / 3600) < 1e-12
    assert results["wireless"]["ack_fraction"] == 0.5
    assert results["short_endurance"]["status"] == "FAIL"
    assert results["missing_mechanical"]["status"] == "BLOCKED"
    assert s.state == State.FAULT
    save(output / "inputs.json", inputs)
    save(output / "controls.json", results)
    report = {
        "schema": 1,
        "status": "PASS",
        "controls": 6,
        "source_sha256": env["source_sha256"],
        "scope": "analytic software correctness; all input numbers synthetic",
        "physical_trials": 0,
        "physical_validation": "BLOCKED",
        "expected_failures_retained": ["short_endurance:FAIL", "missing_mechanical:BLOCKED"],
    }
    save(output / "summary.json", report)
    print(json.dumps(report, sort_keys=True))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    verify(p.parse_args().output)


if __name__ == "__main__":
    main()
