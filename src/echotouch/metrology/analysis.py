"""Independent-reference session analysis; unavailable observations remain in denominator."""

from collections import defaultdict

import numpy as np

from echotouch.metrology.profile import nonnegative

CONDITIONS = (
    "static_camera",
    "stationary_cane",
    "slow_motion",
    "normal_sweep",
    "rapid_turn",
    "tilt",
    "vibration",
    "occlusion",
    "loose_mount",
    "height_change",
)


def range_report(rows, *, origin, seed=1401, bootstrap_samples=2000, independence_design=None):
    if origin not in ("physical", "analytic") or not 100 <= bootstrap_samples <= 10000:
        raise ValueError("explicit study origin and bounded bootstrap required")
    sessions, splits, seen = defaultdict(list), {}, set()
    for row in rows:
        key = (row["session_id"], row["observation_id"])
        sid = row["session_id"]
        split = row["split"]
        if (
            key in seen
            or not sid
            or not row["recording_id"]
            or split not in ("development", "held_out")
            or (sid in splits and splits[sid] != split)
            or row["origin"] != origin
            or row["condition"] not in CONDITIONS
            or row["quantity"] not in ("axial_surface_m", "radial_surface_m")
            or row["reference_quantity"] != row["quantity"]
            or row["reference_kind"]
            != ("independent_physical" if origin == "physical" else "analytic_geometry")
            or not row["reference_method"]
            or not row["reference_evidence_sha256"]
            or not nonnegative(row["reference_m"])
            or row["reference_m"] <= 0
            or not nonnegative(row["reference_error_m"])
            or not nonnegative(row["invalid_fraction"])
            or row["invalid_fraction"] > 1
            or any(not row[k] for k in ("material", "environment", "mount_id", "calibration_id"))
            or any(not nonnegative(row[k]) for k in ("angle_deg", "warmup_s"))
        ):
            raise ValueError(
                "invalid independent-reference observation, duplicate or session leakage"
            )
        h = row["reference_evidence_sha256"]
        if len(h) != 64 or any(c not in "0123456789abcdef" for c in h):
            raise ValueError("reference evidence hash required")
        if row["measured_m"] is None:
            if not row["failure_reason"]:
                raise ValueError("unavailable observation requires reason")
        elif not nonnegative(row["measured_m"]) or row["measured_m"] <= 0 or row["failure_reason"]:
            raise ValueError("invalid measured distance")
        seen.add(key)
        splits[sid] = split
        sessions[sid].append(row)
    # Same recording cannot cross development and evaluation even with new session labels.
    recording_splits = defaultdict(set)
    for row in rows:
        recording_splits[row["recording_id"]].add(row["split"])
    if any(len(v) > 1 for v in recording_splits.values()):
        raise ValueError("recording leakage")
    summaries = []
    for sid, group in sorted(sessions.items()):
        groups = defaultdict(list)
        for r in group:
            # Repeatability requires a repeated fixed reference/condition, never pooled ranges.
            k = (
                r["condition"],
                r["quantity"],
                r["reference_m"],
                r["material"],
                r["angle_deg"],
                r["environment"],
                r["mount_id"],
                r["calibration_id"],
            )
            groups[k].append(r)
        for key, block in sorted(groups.items()):
            available = [r for r in block if r["measured_m"] is not None]
            error = np.array([r["measured_m"] - r["reference_m"] for r in available])
            summaries.append(
                {
                    "session_id": sid,
                    "split": splits[sid],
                    "condition": key[0],
                    "quantity": key[1],
                    "reference_m": key[2],
                    "material": key[3],
                    "angle_deg": key[4],
                    "environment": key[5],
                    "mount_id": key[6],
                    "calibration_id": key[7],
                    "observations": len(block),
                    "available": len(available),
                    "failure_fraction": 1 - len(available) / len(block),
                    "invalid_fraction_mean": float(np.mean([r["invalid_fraction"] for r in block])),
                    "bias_m": float(error.mean()) if len(error) else None,
                    "mae_m": float(abs(error).mean()) if len(error) else None,
                    "max_absolute_error_m": float(abs(error).max()) if len(error) else None,
                    "relative_mae": float(abs(error).mean() / key[2]) if len(error) else None,
                    "repeatability_sd_m": float(error.std(ddof=1)) if len(error) >= 2 else None,
                    "reference_error_max_m": max(r["reference_error_m"] for r in block),
                }
            )
    # Estimate equal-session held-out MAE among available observations. Failure rate separate.
    session_mae = []
    for group in sessions.values():
        errors = [
            abs(r["measured_m"] - r["reference_m"])
            for r in group
            if r["measured_m"] is not None and r["split"] == "held_out"
        ]
        if errors:
            session_mae.append(float(np.mean(errors)))
    ci = None
    if origin == "physical" and len(session_mae) >= 5 and independence_design:
        rng = np.random.default_rng(seed)
        draws = rng.choice(session_mae, (bootstrap_samples, len(session_mae)), replace=True).mean(1)
        ci = list(map(float, np.quantile(draws, [0.025, 0.975])))
    return {
        "schema": 1,
        "origin": origin,
        "hardware_qualified": False,
        "observations": len(rows),
        "sessions": len(sessions),
        "groups": summaries,
        "held_out_sessions_with_available_measurements": len(session_mae),
        "equal_session_mae_m": float(np.mean(session_mae)) if session_mae else None,
        "session_bootstrap_95pct_ci_m": ci,
        "bootstrap_seed": seed,
        "independence_design": independence_design,
        "ci_scope": "Available-measurement MAE; independent sessions required; not a bound",
        "failure_fraction": sum(r["measured_m"] is None for r in rows) / len(rows)
        if rows
        else None,
        "status": "REPORT_ONLY" if rows else "BLOCKED_NO_OBSERVATIONS",
    }


def drift_report(baseline, repeat, *, maximum_change, quantity, evidence):
    a, b = np.asarray(baseline, float), np.asarray(repeat, float)
    if (
        a.ndim != 1
        or a.shape != b.shape
        or len(a) < 3
        or not np.isfinite(a).all()
        or not np.isfinite(b).all()
        or not nonnegative(maximum_change)
        or not evidence
        or quantity not in ("held_out_alignment_px", "independent_range_error_m", "mount_angle_deg")
    ):
        raise ValueError("matched independent drift observations required")
    change = float(np.max(abs(b - a)))
    return {
        "quantity": quantity,
        "maximum_observed_change": change,
        "threshold": maximum_change,
        "within_screening_limit": change <= maximum_change,
        "evidence": evidence,
        "hardware_qualified": False,
        "action": "retain_candidate" if change <= maximum_change else "invalidate_candidate",
    }
