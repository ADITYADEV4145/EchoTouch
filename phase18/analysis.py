"""Explicit denominators and paired simulator-block inference, never frame-wise subjects."""

import math
from dataclasses import replace

import numpy as np

from echotouch.research.metrics import evaluate


def episode_rates(counts, minutes):
    if type(minutes) not in (int, float) or not math.isfinite(minutes) or minutes <= 0:
        raise ValueError("positive observed minutes required")
    n, m, late, c, f = (counts[k] for k in ("hazards", "missed", "late", "cues", "false_cues"))
    if any(type(v) is not int or v < 0 for v in (n, m, late, c, f)) or m + late > n or f > c:
        raise ValueError("invalid episode/cue partition")
    return {
        "hazards": n,
        "missed_rate": m / n if n else None,
        "late_rate": late / n if n else None,
        "timely_rate": (n - m - late) / n if n else None,
        "failure_rate": (m + late) / n if n else None,
        "false_cues_per_min": f / minutes,
        "alerts_per_min": c / minutes,
        "alert_precision": (c - f) / c if c else None,
        "repeated_alerts": counts.get("redundant_cues", 0),
        "observation_minutes": minutes,
    }


def paired_blocks(rows, first, second, metric, *, seed, replicates):
    blocks = sorted({r["seed"] for r in rows})
    a = {}
    b = {}
    for r in rows:
        if r["method"] in (first, second):
            target = a if r["method"] == first else b
            if r["seed"] in target:
                raise ValueError("aggregate each seed/method once")
            target[r["seed"]] = r[metric]
    if set(a) != set(blocks) or set(b) != set(blocks) or not blocks:
        raise ValueError("matched complete block pairs required")
    used = [s for s in blocks if a[s] is not None and b[s] is not None]
    if any(not math.isfinite(a[s]) or not math.isfinite(b[s]) for s in used):
        raise ValueError("finite paired metrics required")
    delta = np.array([a[s] - b[s] for s in used])
    interval = None
    if len(used) >= 2:
        if type(replicates) is not int or not 100 <= replicates <= 10000:
            raise ValueError("bounded bootstrap")
        rng = np.random.default_rng(seed)
        draw = rng.integers(0, len(used), size=(replicates, len(used)))
        interval = np.percentile(delta[draw].mean(axis=1), [2.5, 97.5]).tolist()
    return {
        "blocks": len(used),
        "excluded_zero_denominator_blocks": len(blocks) - len(used),
        "mean_difference": float(delta.mean()) if len(used) else None,
        "interval_95": interval,
        "first": first,
        "second": second,
        "metric": metric,
        "scope": "paired seed-block percentile interval, conditional reused templates; no p-value",
    }


def probability_diagnostics(rows, *, kind, bins=5):
    if kind != "estimated_measurement_correctness":
        raise ValueError("heuristics are not probabilities")
    if type(bins) is not int or not 1 <= bins <= 20:
        raise ValueError("bounded bins")
    if any(
        type(p) not in (int, float)
        or not math.isfinite(p)
        or not 0 <= p <= 1
        or type(y) is not bool
        for p, y in rows
    ):
        raise ValueError("declared probability and binary truth required")
    n = len(rows)
    table = []
    ece = 0
    for i in range(bins):
        group = [(p, y) for p, y in rows if min(int(p * bins), bins - 1) == i]
        mean = sum(p for p, y in group) / len(group) if group else None
        observed = sum(y for p, y in group) / len(group) if group else None
        table.append({"bin": i, "n": len(group), "predicted": mean, "observed": observed})
        if group:
            ece += len(group) / n * abs(mean - observed)
    return {
        "n": n,
        "brier": sum((p - y) ** 2 for p, y in rows) / n if n else None,
        "ece": ece if n else None,
        "bins": table,
        "target": "synthetic metric observation within0.25m; spurious=false",
    }


def deadline_sensitivity(cues, hazards, duration_s):
    result = {}
    for deadline in (0.4, 0.8, 1.2):
        labels = tuple(replace(h, deadline_s=min(h.end_s, h.start_s + deadline)) for h in hazards)
        m = evaluate(cues, labels, duration_s)
        result[str(deadline)] = {
            "hazards": m.hazards,
            "missed": m.missed,
            "late": m.deadline_misses - m.missed,
            "timely": m.hazards - m.deadline_misses,
        }
    return result
