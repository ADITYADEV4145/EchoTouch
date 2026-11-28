"""Verify private RGB traces without exporting pixels, boxes or semantic labels."""

import argparse
import json
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runs", type=Path, nargs="+", required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    report = {}
    for root in a.runs:
        count = hazards = 0
        for line in (root / "trace.jsonl").open():
            r = json.loads(line)
            h = r["hazard_intelligence"]
            if (
                h["schema"] != "echotouch.hazard.v1"
                or h["geometry"] != "unavailable"
                or h["status"] != "abstained"
                or h["intents"]
                or h["physical_output"]
                or h["calibrated_risk_probability"] is not None
                or r["physical_output"]
                or r["scene"]["objects"]
                or r["distance_decisions"] != "abstained"
                or any(d["state"] == "virtual_accepted" for d in h["delivery"])
                or any(x.get("metric_track") is not None for x in h["hazards"])
            ):
                raise ValueError("unsupported RGB hazard decision")
            count += 1
            hazards += len(h["hazards"])
        expected = json.loads((root / "summary.json").read_text())["frames"]
        if not count or count != expected:
            raise ValueError("incomplete RGB trace")
        report[root.name] = {
            "frames_checked": count,
            "hazard_records": hazards,
            "unsupported_spatial_intents": 0,
            "physical_output": False,
            "status": "PASS",
            "real_hazard_accuracy": "NOT MEASURED",
        }
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open("x") as stream:
        json.dump(report, stream, indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
