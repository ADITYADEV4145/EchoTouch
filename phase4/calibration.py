"""Development-only calibration candidates; validation selects, heldout only reports.

Labels remain synthetic observation correctness within .25m, never hazard probability.
No conditional method can establish missing-depth correctness without observations.
"""

import argparse
import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from echotouch.research.calibration import ReliabilityCalibrator
from echotouch.research.metrics import evaluate
from echotouch.research.scenarios import FAMILIES, generate
from phase3.experiments import write_csv
from phase4.regression import replay


@dataclass(frozen=True)
class NoAmplification:
    model: ReliabilityCalibrator

    def predict(self, confidence):
        return min(confidence, self.model.predict(confidence))


def run(config_path, output):
    config = json.loads(config_path.read_text())
    output.mkdir(parents=True, exist_ok=False)
    from phase4.provenance import snapshot

    snapshot(output)
    sequences = [
        generate(f, s, split)
        for split in ("development", "validation", "heldout")
        for s in config[f"{split}_seeds"]
        for f in FAMILIES
    ]
    development = [
        s
        for s in sequences
        if s.split == "development" and s.family not in config["withheld_calibration_families"]
    ]
    global_model = ReliabilityCalibrator.fit(
        [p for s in development for p in s.calibration_labels], split="development"
    )
    contexts = {s.snapshots[0].context for s in development}
    context_models = {
        c: ReliabilityCalibrator.fit(
            [p for s in development if s.snapshots[0].context == c for p in s.calibration_labels],
            split="development",
        )
        for c in contexts
    }
    metrics, calibration = [], []
    for seq in sequences:
        context = seq.snapshots[0].context
        models = {
            "raw": None,
            "global": global_model,
            "capped": NoAmplification(global_model),
            "context": context_models.get(context),
        }
        for name, model in models.items():
            for budget in config["patterns_per_eight_second_sequence"]:
                cues, _ = replay(seq, budget, 3, model)
                metrics.append(
                    {
                        "sequence": seq.sequence_id,
                        "split": seq.split,
                        "family": seq.family,
                        "system": name,
                        "budget": budget,
                        **asdict(evaluate(tuple(cues), seq.hazards, 8)),
                    }
                )
            tracks = [t for s in seq.snapshots for t in s.tracks]
            assert len(tracks) == len(seq.calibration_labels)
            for track, (q, label) in zip(tracks, seq.calibration_labels, strict=True):
                assert track.confidence == q
                calibration.append(
                    {
                        "sequence": seq.sequence_id,
                        "split": seq.split,
                        "family": seq.family,
                        "context": context,
                        "system": name,
                        "motion_reliable": track.motion_reliable,
                        "high_depth_std": track.depth_std_m > 0.35,
                        "raw": q,
                        "predicted": q if model is None else model.predict(q),
                        "correct": int(label),
                    }
                )
    write_csv(output / "metrics.csv", metrics)
    write_csv(output / "calibration.csv", calibration)
    family = []
    for split in ("development", "validation", "heldout"):
        for f in FAMILIES:
            for name in ("raw", "global", "capped", "context"):
                chosen = [
                    r
                    for r in calibration
                    if r["split"] == split and r["family"] == f and r["system"] == name
                ]
                family.append(
                    {
                        "split": split,
                        "family": f,
                        "system": name,
                        "n": len(chosen),
                        "brier": float(
                            np.mean([(r["predicted"] - r["correct"]) ** 2 for r in chosen])
                        ),
                    }
                )
    write_csv(output / "calibration_by_family.csv", family)
    validation = {}
    for name in ("raw", "global", "capped", "context"):
        rows = [r for r in metrics if r["split"] == "validation" and r["system"] == name]
        validation[name] = {
            k: sum(r[k] for r in rows) for k in ("deadline_misses", "missed", "false_cues")
        }
    selected = min(
        validation,
        key=lambda n: (
            tuple(validation[n][k] for k in ("deadline_misses", "missed", "false_cues")) + (n,)
        ),
    )
    report = {
        "models": {
            "global": asdict(global_model),
            "context": {k: asdict(v) for k, v in context_models.items()},
        },
        "validation": validation,
        "validation_selected_candidate": selected,
        "fit_families_excluded": config["withheld_calibration_families"],
        "deployment_enabled": False,
        "runs": len(metrics),
        "config_sha256": hashlib.sha256(config_path.read_bytes()).hexdigest(),
        "failure_domains": {
            "missing_depth": "no observation => no correctness label; not estimated",
            "invalid_motion": "position correctness label does not validate velocity",
            "occlusion_and_intermittency": (
                "only surviving observations have labels; selection bias"
            ),
            "camera_motion": "held-out family; synthetic position drift only",
            "sparse": "oracle context; no learned context-classification accuracy",
            "shift": "no calibrated distribution-shift detector; fallback not activated",
        },
    }
    (output / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=Path("configs/phase3_experiment_v1.json"))
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    run(a.config, a.output)
