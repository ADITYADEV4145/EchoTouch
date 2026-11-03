"""Frozen synthetic comparisons, sweeps and ablations with replay provenance."""

import csv
import gzip
import hashlib
import json
import platform
from collections import Counter
from contextlib import contextmanager
from dataclasses import asdict, replace
from pathlib import Path
from time import perf_counter_ns

import numpy as np

from echotouch.research.calibration import ReliabilityCalibrator
from echotouch.research.metrics import evaluate, matches
from echotouch.research.scenarios import FAMILIES, generate
from echotouch.research.scheduling import EventScheduler, SchedulerConfig


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def load_study(path: Path) -> dict:
    config = json.loads(path.read_text())
    if config["schema_version"] != 1 or config["generator_version"] != "planar-tracks-v1":
        raise ValueError("unsupported study version")
    sets = [set(config[f"{split}_seeds"]) for split in ("development", "validation", "heldout")]
    if any(not s for s in sets) or any(sets[i] & sets[j] for i in range(3) for j in range(i)):
        raise ValueError("split seeds must be nonempty and disjoint")
    for split in ("development", "validation", "heldout"):
        values = config[f"{split}_seeds"]
        if len(values) != len(set(values)) or any(type(v) is not int or v < 0 for v in values):
            raise ValueError("seeds must be unique nonnegative integers")
    expected = {
        "duration_s": 8.0,
        "dt_s": 0.2,
        "body_radius_m": 0.6,
        "label_horizon_s": 3.0,
        "label_sampling_s": 0.02,
        "near_corridor_forward_m": 1.0,
        "warning_deadline_after_onset_s": 0.8,
        "redundancy_window_s": 1.0,
        "observation_correctness_tolerance_m": 0.25,
    }
    if config["protocol"] != expected:
        raise ValueError("protocol constants require a versioned generator/metric change")
    SchedulerConfig(**config["scheduler"])
    return config


def variants(base: SchedulerConfig) -> dict[str, tuple[str, SchedulerConfig, bool]]:
    result = {
        "A": ("A", base, False),
        "B": ("B", base, False),
        "C_stage1": ("C", replace(base, stage=1), False),
        "C_stage2": ("C", replace(base, stage=2), False),
        "C_raw": ("C", base, False),
        "C": ("C", base, True),
    }
    for feature in (
        "confidence",
        "motion",
        "context",
        "cooldown",
        "persistence",
        "class",
        "direction",
        "distance",
        "depth_uncertainty",
        "density",
    ):
        result[f"C_no_{feature}"] = ("C", replace(base, disabled=(feature,)), True)
    for threshold in (1.5, 2.5, 3.0):
        result[f"A_distance_{threshold}"] = ("A", replace(base, threshold_m=threshold), False)
    for refresh in (0.2, 1.2):
        result[f"B_refresh_{refresh}"] = ("B", replace(base, refresh_s=refresh), False)
    return result


@contextmanager
def jsonl_gzip(path: Path):
    with (
        path.open("wb") as raw,
        gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as stream,
    ):
        yield lambda value: stream.write(canonical(value) + b"\n")


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run_study(config_path: Path, output: Path) -> dict:
    config = load_study(config_path)
    output.mkdir(parents=True, exist_ok=True)
    base = SchedulerConfig(**config["scheduler"])
    systems = variants(base)
    corpus = [
        generate(family, seed, split)
        for split in ("development", "validation", "heldout")
        for family in FAMILIES
        for seed in config[f"{split}_seeds"]
    ]
    labels = [
        label for seq in corpus if seq.split == "development" for label in seq.calibration_labels
    ]
    calibrator = ReliabilityCalibrator.fit(labels, split="development")
    calibration_ns = []
    for q, _ in labels[:2000]:
        start = perf_counter_ns()
        calibrator.predict(q)
        calibration_ns.append(perf_counter_ns() - start)
    (output / "calibrator.json").write_bytes(canonical(asdict(calibrator)) + b"\n")
    (output / "effective_configs.json").write_bytes(
        canonical(
            {
                name: {"algorithm": algo, "scheduler": asdict(cfg), "calibrated": calibrated}
                for name, (algo, cfg, calibrated) in systems.items()
            }
        )
        + b"\n"
    )
    rows, errors, calibration_rows, false_errors = [], [], [], []
    with (
        jsonl_gzip(output / "inputs.jsonl.gz") as write_input,
        jsonl_gzip(output / "decisions.jsonl.gz") as write_decision,
        jsonl_gzip(output / "annotations.jsonl.gz") as write_annotation,
    ):
        for sequence in corpus:
            payload = [asdict(snapshot) for snapshot in sequence.snapshots]
            input_hash = digest(payload)
            write_input(
                {
                    "schema_version": 1,
                    "sequence_id": sequence.sequence_id,
                    "split": sequence.split,
                    "family": sequence.family,
                    "seed": sequence.seed,
                    "input_sha256": input_hash,
                    "snapshots": payload,
                }
            )
            write_annotation(
                {
                    "sequence_id": sequence.sequence_id,
                    "hazards": [asdict(h) for h in sequence.hazards],
                    "observation_correctness": sequence.calibration_labels,
                }
            )
            samples = sequence.calibration_labels
            calibration_rows.append(
                {
                    "sequence_id": sequence.sequence_id,
                    "split": sequence.split,
                    "family": sequence.family,
                    "n_observations": len(samples),
                    "raw_brier": np.mean([(q - int(y)) ** 2 for q, y in samples])
                    if samples
                    else None,
                    "calibrated_brier": np.mean(
                        [(calibrator.predict(q) - int(y)) ** 2 for q, y in samples]
                    )
                    if samples
                    else None,
                }
            )
            for name, (algorithm, cfg, calibrated) in systems.items():
                scheduler = EventScheduler(algorithm, cfg, calibrator if calibrated else None)
                cues, steps, elapsed = [], [], []
                for snapshot in sequence.snapshots:
                    start = perf_counter_ns()
                    result = scheduler.step(snapshot)
                    elapsed.append(perf_counter_ns() - start)
                    cues.extend(result.cues)
                    steps.append({"timestamp_s": snapshot.timestamp_s, **asdict(result)})
                measured = asdict(evaluate(tuple(cues), sequence.hazards, sequence.duration_s))
                row = {
                    "sequence_id": sequence.sequence_id,
                    "split": sequence.split,
                    "family": sequence.family,
                    "seed": sequence.seed,
                    "system": name,
                    "input_sha256": input_hash,
                    "config_sha256": digest(asdict(cfg)),
                    **measured,
                    "health_events": sum(s["health"] is not None for s in steps),
                    "step_median_us": float(np.median(elapsed) / 1000),
                    "step_p95_us": float(np.percentile(elapsed, 95) / 1000),
                }
                rows.append(row)
                write_decision(
                    {
                        "sequence_id": sequence.sequence_id,
                        "system": name,
                        "input_sha256": input_hash,
                        "step_ns": elapsed,
                        "steps": steps,
                    }
                )
                for cue in cues:
                    if not any(matches(cue, h) for h in sequence.hazards):
                        wrong_direction = any(
                            h.track_id in cue.track_ids and h.start_s <= cue.timestamp_s < h.end_s
                            for h in sequence.hazards
                        )
                        false_errors.append(
                            {
                                "sequence_id": sequence.sequence_id,
                                "split": sequence.split,
                                "family": sequence.family,
                                "system": name,
                                "timestamp_s": cue.timestamp_s,
                                "sector": cue.sector,
                                "track_ids": "|".join(cue.track_ids),
                                "error": "wrong_direction"
                                if wrong_direction
                                else "no_active_hazard",
                            }
                        )
                for hazard in sequence.hazards:
                    matching = [c.timestamp_s for c in cues if matches(c, hazard)]
                    first = min(matching) if matching else None
                    if first is None or first > hazard.deadline_s + 1e-9:
                        window = [
                            s
                            for s in steps
                            if hazard.start_s <= s["timestamp_s"] <= hazard.deadline_s
                        ]
                        reasons = Counter(
                            d["reason"]
                            for s in window
                            for d in s["decisions"]
                            if d["track_id"] == hazard.track_id
                        )
                        errors.append(
                            {
                                "sequence_id": sequence.sequence_id,
                                "split": sequence.split,
                                "family": sequence.family,
                                "system": name,
                                "hazard_id": hazard.hazard_id,
                                "onset_s": hazard.start_s,
                                "deadline_s": hazard.deadline_s,
                                "first_cue_s": first,
                                "error": "missed" if first is None else "late",
                                "decision_reasons_before_deadline": json.dumps(
                                    dict(sorted(reasons.items()))
                                ),
                                "sensor_failed_frames_before_deadline": sum(
                                    not s.sensor_ok
                                    for s in sequence.snapshots
                                    if hazard.start_s <= s.timestamp_s <= hazard.deadline_s
                                ),
                            }
                        )
    write_csv(output / "metrics.csv", rows)
    write_csv(output / "hazard_errors.csv", errors)
    write_csv(output / "false_cue_errors.csv", false_errors)
    write_csv(output / "calibration.csv", calibration_rows)
    # Timing observations are descriptive. No kernel/BLAS thread or real-time claim.
    root = Path(__file__).resolve().parents[3]
    source = hashlib.sha256()
    for path in sorted([*root.glob("src/**/*.py"), *root.glob("scripts/*.py")]):
        source.update(str(path.relative_to(root)).encode())
        source.update(path.read_bytes())
    provenance = {
        "schema_version": 1,
        "evidence": "synthetic only; zero real recordings",
        "study_config": config,
        "study_config_sha256": digest(config),
        "source_sha256": source.hexdigest(),
        "lock_sha256": hashlib.sha256((root / "uv.lock").read_bytes()).hexdigest(),
        "environment": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "platform": platform.platform(),
        },
        "sequences": len(corpus),
        "runs": len(rows),
        "variants": len(systems),
        "calibration_training_split": "development",
        "calibration_labels": len(labels),
        "calibration_model_bytes_json": len(canonical(asdict(calibrator))),
        "calibration_predict_median_ns": float(np.median(calibration_ns)),
        "calibration_predict_p95_ns": float(np.percentile(calibration_ns, 95)),
        "calibration_fit_scope": (
            "synthetic observation position error <=0.25m; false detections incorrect"
        ),
        "artifacts": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (
                output / name
                for name in (
                    "inputs.jsonl.gz",
                    "annotations.jsonl.gz",
                    "decisions.jsonl.gz",
                    "metrics.csv",
                    "hazard_errors.csv",
                    "calibration.csv",
                    "calibrator.json",
                    "effective_configs.json",
                    "false_cue_errors.csv",
                )
            )
        },
    }
    (output / "provenance.json").write_bytes(canonical(provenance) + b"\n")
    return provenance
