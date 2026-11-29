"""Development-fitted frequency estimates of a named synthetic correctness target."""

from echotouch.research.calibration import ReliabilityCalibrator
from phase18.analysis import probability_diagnostics


def diagnostics(sequences):
    train = [
        sample
        for s in sequences.values()
        if s.split == "development"
        for sample in s.calibration_labels
    ]
    if not train:
        raise ValueError("development labels required; no heldout fitting")
    model = ReliabilityCalibrator.fit(train, split="development", bins=5)
    results = {}
    selective = []
    held = [s for s in sequences.values() if s.split == "heldout"]
    for family in ["all", *sorted({s.family for s in held})]:
        rows = [
            r for s in held if family == "all" or s.family == family for r in s.calibration_labels
        ]
        predicted = []
        for q, y in rows:
            index = min(int(q * len(model.counts)), len(model.counts) - 1)
            if model.counts[index] > 0:
                predicted.append((model.predict(q), y))
        results[family] = {
            **probability_diagnostics(predicted, kind="estimated_measurement_correctness"),
            "total": len(rows),
            "coverage": len(predicted) / len(rows) if rows else None,
        }
        for cutoff in (0, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95):
            chosen = [y for q, y in rows if q >= cutoff]
            selective.append(
                {
                    "family": family,
                    "raw_confidence_threshold": cutoff,
                    "accepted": len(chosen),
                    "total": len(rows),
                    "coverage": len(chosen) / len(rows) if rows else None,
                    "error_rate": sum(not y for y in chosen) / len(chosen) if chosen else None,
                    "scope": "selective synthetic measurement correctness, not hazard safety",
                }
            )
    return {
        "fitted_split": "development",
        "target": "synthetic position error<=0.25m; spurious=false",
        "counts": model.counts,
        "successes": model.successes,
        "heldout": results,
        "unseen_bin_policy": "abstain; no raw-confidence probability fallback",
        "hazard_probability_calibrated": False,
    }, selective
