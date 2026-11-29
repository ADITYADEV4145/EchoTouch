"""Matched-input synthetic release study including the legacy Phase5 C path."""

import argparse
import csv
import gzip
import hashlib
import json
import time
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import numpy as np

from echotouch.jsonio import read_json
from echotouch.research.events import Cue, Snapshot, Track
from echotouch.research.intelligence import METHODS, EvidenceFrame, HazardEngine, Policy
from echotouch.research.metrics import evaluate, matches
from echotouch.research.scenarios import FAMILIES, Hazard, Sequence, generate
from echotouch.research.scheduling import EventScheduler
from echotouch.tactile import Preferences, VirtualWrist, dispatch
from phase12.common import environment, save, sha

LEGACY = "phase5_C_matched_budget"


def write_csv(path, rows):
    with Path(path).open("x", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=sorted({key for row in rows for key in row}), lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


def check_config(c):
    if c["schema"] != 1 or not c["methods"] or len(set(c["methods"])) != len(c["methods"]):
        raise ValueError("unique methods/schema required")
    if any(m not in (*METHODS, LEGACY) for m in c["methods"]):
        raise ValueError("unknown method")
    groups = []
    for split in ("development", "validation", "heldout"):
        seeds = c[split + "_seeds"]
        if (
            not seeds
            or len(seeds) != len(set(seeds))
            or any(type(s) is not int or not 0 <= s < 2**32 for s in seeds)
        ):
            raise ValueError("invalid seed group")
        groups.append(set(seeds))
    if any(groups[i] & groups[j] for i in range(3) for j in range(i)):
        raise ValueError("seed split leakage")
    if type(c["bootstrap_replicates"]) is not int or not 100 <= c["bootstrap_replicates"] <= 10000:
        raise ValueError("bounded bootstrap required")


def decode_sequence(data):
    data = dict(data)
    data["snapshots"] = tuple(
        Snapshot(**{**s, "tracks": tuple(Track(**t) for t in s["tracks"])})
        for s in data["snapshots"]
    )
    data["hazards"] = tuple(Hazard(**h) for h in data["hazards"])
    return Sequence(**data)


def load_replay(path):
    result = {}
    with gzip.open(path, "rt") as stream:
        for _ in range(1001):
            line = stream.readline(1048577)
            if not line:
                break
            if len(line) > 1048576 or len(result) >= 1000:
                raise ValueError("bounded scenario archive exceeded")
            from echotouch.jsonio import loads

            data = loads(line)
            sequence = decode_sequence(data)
            if sequence.sequence_id in result:
                raise ValueError("duplicate replay sequence")
            result[sequence.sequence_id] = sequence
    return result


def run(c, output, replay=None, *, detailed=False):
    check_config(c)
    policy = Policy.load(c["reference"])
    if c["notification_budget"] != policy.notification_budget:
        raise ValueError("unmatched virtual budgets")
    env = environment(
        output,
        c,
        dataset={
            "id": "planar-tracks-v1",
            "origin": "synthetic",
            "families": FAMILIES,
            "new_sessions": False,
        },
        seed={s: c[s + "_seeds"] for s in ("development", "validation", "heldout")},
        calibration="analytic generator only",
    )
    save(output / "policy.json", asdict(policy))
    rows = []
    events = []
    inputs = []
    logical = hashlib.sha256()
    archived = load_replay(replay) if replay else None
    expected = {
        f"{split}-{family}-{seed}"
        for split in ("development", "validation", "heldout")
        for seed in c[split + "_seeds"]
        for family in FAMILIES
    }
    if archived is not None and set(archived) != expected:
        raise ValueError("replay archive does not match pinned sequence/split manifest")
    with (
        gzip.open(output / "trace.jsonl.gz", "wt") as trace_file,
        gzip.open(output / "sequences.jsonl.gz", "wt") as sequence_file,
    ):
        for split in ("development", "validation", "heldout"):
            for seed in c[split + "_seeds"]:
                for family in FAMILIES:
                    seq = (
                        archived[f"{split}-{family}-{seed}"]
                        if archived is not None
                        else generate(family, seed, split)
                    )
                    if (seq.family, seq.seed, seq.split, seq.duration_s) != (
                        family,
                        seed,
                        split,
                        8.0,
                    ):
                        raise ValueError("replay metadata mismatch")
                    # Evaluate serialized primitives, not NumPy scalars on generation and
                    # Python scalars on replay. No rounding/quantization of observations.
                    seq = decode_sequence(json.loads(json.dumps(asdict(seq), allow_nan=False)))
                    sequence_file.write(
                        json.dumps(asdict(seq), sort_keys=True, allow_nan=False) + "\n"
                    )
                    encoded = json.dumps(
                        [asdict(s) for s in seq.snapshots], sort_keys=True, allow_nan=False
                    )
                    input_sha = hashlib.sha256(encoded.encode()).hexdigest()
                    label_sha = hashlib.sha256(
                        json.dumps([asdict(h) for h in seq.hazards], sort_keys=True).encode()
                    ).hexdigest()
                    inputs.append(
                        {
                            "sequence": seq.sequence_id,
                            "input_sha256": input_sha,
                            "label_sha256": label_sha,
                            "split": split,
                            "seed": seed,
                        }
                    )
                    for method in c["methods"]:
                        legacy = method == LEGACY
                        engine = None if legacy else HazardEngine(policy, method)
                        prefs = Preferences(notifications_per_minute=policy.notification_budget)
                        scheduler = EventScheduler("C", prefs.scheduler()) if legacy else None
                        wrist = VirtualWrist(prefs) if legacy else None
                        cues = []
                        times = []
                        counters = Counter()
                        for index, snapshot in enumerate(seq.snapshots):
                            now = snapshot.timestamp_s
                            start = time.perf_counter_ns()
                            if legacy:
                                step = scheduler.step(snapshot)
                                transport = dispatch(
                                    wrist,
                                    step.cues,
                                    now,
                                    health_unknown=step.health == "sensor_unknown",
                                )
                                accepted = [
                                    Cue(**r["cue"])
                                    for r in transport
                                    if r["reason"] == "emitted" and "cue" in r
                                ]
                                unavailable = step.health == "sensor_unknown"
                                pending = (
                                    len(scheduler.pending)
                                    if hasattr(scheduler, "pending")
                                    else None
                                )
                                reasons = [r["reason"] for r in transport]
                            else:
                                trace = engine.step(EvidenceFrame.synthetic(snapshot, str(index)))
                                accepted = [
                                    Cue(**r["cue"])
                                    for r in trace["delivery"]
                                    if r["state"] == "virtual_accepted"
                                ]
                                unavailable = not trace["availability"]["sensor"]
                                pending = trace["queue"].get("pending", 0)
                                reasons = trace["abstention_reasons"]
                                if any(
                                    v > policy.duty_limit_s + 1e-9
                                    for v in trace["duty"]["reserved_per_motor_s"]
                                ):
                                    raise RuntimeError("gated duty invariant violated")
                            elapsed = time.perf_counter_ns() - start
                            times.append(elapsed)
                            cues.extend(accepted)
                            truth_active = any(h.start_s <= now < h.end_s for h in seq.hazards)
                            counters["truth_negative_ticks"] += not truth_active
                            counters["suppressed_truth_negative_ticks"] += (
                                not truth_active and not accepted
                            )
                            counters["unavailable_ticks"] += snapshot.sensor_ok is False
                            counters["unavailability_detected_ticks"] += (
                                snapshot.sensor_ok is False and unavailable
                            )
                            counters["accepted_during_unavailability"] += (
                                snapshot.sensor_ok is False and bool(accepted)
                            )
                            record = {
                                "sequence": seq.sequence_id,
                                "method": method,
                                "input_sha256": input_sha,
                                "frame": index,
                                "origin": "synthetic",
                                "accepted": [asdict(a) for a in accepted],
                                "unavailable": unavailable,
                                "reasons": reasons,
                                "pending": pending,
                            }
                            payload = json.dumps(record, sort_keys=True, allow_nan=False)
                            logical.update((payload + "\n").encode())
                            trace_file.write(
                                json.dumps(
                                    {
                                        **record,
                                        "host_processing_ns": elapsed,
                                        **(
                                            {
                                                "detail": trace
                                                if not legacy
                                                else {
                                                    "legacy": asdict(step),
                                                    "transport": transport,
                                                }
                                            }
                                            if detailed
                                            else {}
                                        ),
                                    },
                                    sort_keys=True,
                                )
                                + "\n"
                            )
                        metric = asdict(evaluate(tuple(cues), seq.hazards, seq.duration_s))
                        rows.append(
                            {
                                "sequence": seq.sequence_id,
                                "family": family,
                                "seed": seed,
                                "split": split,
                                "method": method,
                                "input_sha256": input_sha,
                                **metric,
                                "late": metric["deadline_misses"] - metric["missed"],
                                **dict(counters),
                                **{
                                    f"processing_p{p}_ms": float(np.percentile(times, p)) / 1e6
                                    for p in (50, 90, 95, 99)
                                },
                                "controller_ack_latency_ms": None,
                                "physical_actuation_latency_ms": None,
                            }
                        )
                        for h in seq.hazards:
                            first = min(
                                (a.timestamp_s for a in cues if matches(a, h)), default=None
                            )
                            events.append(
                                {
                                    "sequence": seq.sequence_id,
                                    "split": split,
                                    "method": method,
                                    "hazard_id": h.hazard_id,
                                    "onset_s": h.start_s,
                                    "deadline_s": h.deadline_s,
                                    "first_alert_s": first,
                                    "outcome": "missed"
                                    if first is None
                                    else ("late" if first > h.deadline_s + 1e-9 else "timely"),
                                }
                            )
    write_csv(output / "metrics.csv", rows)
    write_csv(output / "events.csv", events)
    save(output / "inputs.json", inputs)
    held = [r for r in rows if r["split"] == "heldout"]
    summary = {}
    for method in c["methods"]:
        chosen = [r for r in held if r["method"] == method]
        summary[method] = {
            k: sum(r.get(k, 0) for r in chosen)
            for k in (
                "hazards",
                "missed",
                "late",
                "deadline_misses",
                "cues",
                "false_cues",
                "redundant_cues",
                "truth_negative_ticks",
                "suppressed_truth_negative_ticks",
                "unavailable_ticks",
                "unavailability_detected_ticks",
                "accepted_during_unavailability",
            )
        }
        summary[method]["observation_minutes"] = len(chosen) * 8 / 60
        summary[method]["alerts_per_min"] = summary[method]["cues"] / (len(chosen) * 8 / 60)
    seeds = c["heldout_seeds"]
    rng = np.random.default_rng(c["bootstrap_seed"])
    draws = rng.integers(0, len(seeds), size=(c["bootstrap_replicates"], len(seeds)))
    contrasts = {}
    for method in c["methods"]:
        if method == "risk_gated":
            continue
        delta = np.array(
            [
                sum(
                    r["deadline_misses"]
                    for r in held
                    if r["seed"] == seed and r["method"] == "risk_gated"
                )
                - sum(
                    r["deadline_misses"]
                    for r in held
                    if r["seed"] == seed and r["method"] == method
                )
                for seed in seeds
            ]
        )
        contrasts[method] = {
            "gated_minus_comparator_failures": int(delta.sum()),
            "seed_block_bootstrap_95_total_interval": np.percentile(
                delta[draws].sum(axis=1), [2.5, 97.5]
            ).tolist(),
        }
    report = {
        "schema": 1,
        "runs": len(rows),
        "sequences": len(inputs),
        "heldout": summary,
        "contrasts": contrasts,
        "logical_sha256": logical.hexdigest(),
        "source_sha256": env["source_sha256"],
        "policy_sha256": sha(c["reference"]),
        "physical_output": False,
        "statistical_unit": f"{len(seeds)} blocks; reused templates; exploratory, not recordings",
        "legacy_limit": "Legacy C, matched budget; gates differ; not isolated scoring",
    }
    save(output / "summary.json", report)
    print(json.dumps(report, sort_keys=True))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=Path("configs/phase12/experiment.json"))
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--replay", type=Path)
    a = p.parse_args()
    run(read_json(a.config), a.output, a.replay)


if __name__ == "__main__":
    main()
