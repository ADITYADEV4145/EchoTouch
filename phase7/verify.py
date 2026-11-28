"""Inspect private RGB traces and export aggregate integrity/stability checks only."""

import argparse
import json
from collections import Counter
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(root):
    identities = Counter()
    states = Counter()
    events = Counter()
    previous = -1
    count = 0
    visible = confirmed = motion = 0
    max_age = 0
    for line in (root / "trace.jsonl").open():
        row = json.loads(line)
        p = row["perception"]
        require(p["schema"] == "echotouch.rgb.v1", "RGB observation schema")
        require(p["frame_id"] > previous, "RGB frame ordering")
        previous = p["frame_id"]
        require(
            not p["depth_available"]
            and not p["metric_geometry_available"]
            and not p["physical_hazard_output"]
            and not row["physical_output"],
            "physical/metric gate",
        )
        require(
            not row["scene"]["objects"]
            and row["distance_decisions"] == "abstained"
            and row["guidance"]["state"] == "unavailable",
            "distance-dependent abstention",
        )
        require(len(p["tracks"]) <= 128 and len(p["detections"]) <= 128, "observation capacity")
        states[p["status"]] += 1
        events.update(e["kind"] for e in p["events"])
        for t in p["tracks"]:
            require(
                all(t[k] is None for k in ("distance_m", "velocity_m_s", "ttc_s")),
                "unsupported metrics",
            )
            require(len(t["trajectory"]) <= 32, "bounded track history")
            visible += t["visible"]
            confirmed += t["confirmed"]
            motion += t["relative_image_velocity_px_s"] is not None
            if t["visible"]:
                identities[t["track_id"]] += 1
        if "input_to_observation_ns" in row["timing_ns"]:
            max_age = max(max_age, row["timing_ns"]["input_to_observation_ns"] / 1e9)
        count += 1
    require(count > 0, "no perception rows")
    return dict(
        frames=count,
        perception_states=dict(states),
        track_ids=len(identities),
        repeatedly_visible_ids=sum(n >= 2 for n in identities.values()),
        max_visible_observations_per_id=max(identities.values(), default=0),
        visible_track_observations=visible,
        confirmed_observations=confirmed,
        relative_motion_observations=motion,
        events=dict(events),
        max_exported_frame_age_s=max_age,
        safety_contract="PASS",
        tracking_accuracy="NOT MEASURED: no independent IDs",
        limits="IDs are local to a scene epoch; repeat observations are not independent subjects",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = {root.name: verify(root) for root in args.runs}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
