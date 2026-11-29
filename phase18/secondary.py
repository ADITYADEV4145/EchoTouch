"""Predeclared availability/recovery endpoints from retained traces; physical stages stay null."""

import argparse
import csv
import itertools
from pathlib import Path

from phase12.evaluate import load_replay, write_csv
from phase18.summarize import trace_rows


def unavailable_states(rows, legacy=False):
    """Legacy health is an edge notification; reconstruct its documented initial healthy latch."""
    unavailable = False
    result = []
    for row in rows:
        if legacy:
            event = row["detail"]["legacy"]["health"]
            if event not in (None, "sensor_unknown", "sensor_recovered"):
                raise ValueError("unknown legacy health transition")
            if event is not None:
                unavailable = event == "sensor_unknown"
            result.append(unavailable)
        else:
            result.append(row["unavailable"])
    return result


def secondary(study, output):
    output.mkdir(parents=True, exist_ok=False)
    with (study / "metrics.csv").open() as stream:
        metrics = list(csv.DictReader(stream))
    rows = []
    for method in sorted({r["method"] for r in metrics}):
        chosen = [r for r in metrics if r["method"] == method and r["split"] == "heldout"]
        fields = {
            k: sum(int(r.get(k) or 0) for r in chosen)
            for k in (
                "unavailable_ticks",
                "unavailability_detected_ticks",
                "accepted_during_unavailability",
            )
        }
        rows.append(
            {
                "method": method,
                **fields,
                "raw_event_or_state_detected_ticks": fields["unavailability_detected_ticks"],
                "state_semantics": "legacy edge events reconstructed; other methods direct state",
                "sensor_unavailability_recall": fields["unavailability_detected_ticks"]
                / fields["unavailable_ticks"]
                if fields["unavailable_ticks"]
                else None,
                "guidance_unavailability_validated": False,
                "scope": (
                    "dependent logical sensor-health ticks, "
                    "not physical disconnect or guidance validation"
                ),
            }
        )
    lookup = {row["method"]: row for row in rows}
    corrected = {method: 0 for method in lookup}
    sequences = load_replay(study / "sequences.jsonl.gz")
    recovery = []
    for (identity, method), group in itertools.groupby(
        trace_rows(study / "trace.jsonl.gz"), key=lambda r: (r["sequence"], r["method"])
    ):
        group = list(group)
        seq = sequences[identity]
        if seq.split != "heldout":
            continue
        states = unavailable_states(group, legacy=method == "phase5_C_matched_budget")
        for row, state in zip(group, states, strict=True):
            row["unavailable_state"] = state
            corrected[method] += int(seq.snapshots[row["frame"]].sensor_ok is False and state)
        onset = None
        for snapshot in seq.snapshots:
            if snapshot.sensor_ok is False and onset is None:
                onset = snapshot.timestamp_s
            elif snapshot.sensor_ok is True and onset is not None:
                down = [
                    r
                    for r in group
                    if onset <= seq.snapshots[r["frame"]].timestamp_s < snapshot.timestamp_s
                    and r["unavailable_state"]
                ]
                up = [
                    r
                    for r in group
                    if seq.snapshots[r["frame"]].timestamp_s >= snapshot.timestamp_s
                    and not r["unavailable_state"]
                ]
                recovery.append(
                    {
                        "sequence": identity,
                        "seed": seq.seed,
                        "method": method,
                        "outage_onset_s": onset,
                        "source_recovery_s": snapshot.timestamp_s,
                        "input_outage_duration_s": snapshot.timestamp_s - onset,
                        "unavailability_detection_s": seq.snapshots[down[0]["frame"]].timestamp_s
                        - onset
                        if down
                        else None,
                        "availability_recovery_delay_s": seq.snapshots[up[0]["frame"]].timestamp_s
                        - snapshot.timestamp_s
                        if up
                        else None,
                        "scope": (
                            "logical source-health recovery; "
                            "not safe navigation or successful hazard alert"
                        ),
                    }
                )
                onset = None
    for method, row in lookup.items():
        row["unavailability_detected_ticks"] = corrected[method]
        row["sensor_unavailability_recall"] = (
            corrected[method] / row["unavailable_ticks"] if row["unavailable_ticks"] else None
        )
    write_csv(output / "availability.csv", rows)
    write_csv(output / "sensor_recovery.csv", recovery)
    write_csv(
        output / "hardware_status.csv",
        [
            {
                "metric": m,
                "value": None,
                "status": "NOT MEASURED",
                "scope": (
                    "Phase18 scheduler study has no physical transport/actuation/capture evidence"
                ),
            }
            for m in (
                "camera_to_decision_ms",
                "decision_to_controller_ms",
                "physical_actuation_ms",
                "end_to_end_ms",
                "physical_packet_delivery",
                "physical_watchdog_expiry",
                "physical_reconnect_s",
            )
        ],
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--study", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    secondary(a.study, a.output)


if __name__ == "__main__":
    main()
