"""Traceable measurement arithmetic and descriptive reliability analysis."""

import math

from echotouch.runtime.reliability import numeric


def mechanical(data):
    rows = data.get("components", [])
    result = {
        "status": "BLOCKED",
        "mechanical_safety_validated": False,
        "added_mass_kg": None,
        "center_of_mass_x_m": None,
        "scope": "measured one-dimensional balance arithmetic only",
    }
    if (
        not rows
        or len({r.get("id") for r in rows}) != len(rows)
        or not any(r.get("baseline") is True for r in rows)
        or any(
            not r.get("evidence")
            or not numeric(r.get("mass_kg"))
            or r["mass_kg"] <= 0
            or not numeric(r.get("x_m"))
            or type(r.get("baseline")) is not bool
            for r in rows
        )
    ):
        return result
    total = sum(r["mass_kg"] for r in rows)
    baseline = [r for r in rows if r["baseline"]]
    original = sum(r["mass_kg"] * r["x_m"] for r in baseline) / sum(r["mass_kg"] for r in baseline)
    com = sum(r["mass_kg"] * r["x_m"] for r in rows) / total
    result.update(
        status="PASS",
        total_mass_kg=total,
        added_mass_kg=sum(r["mass_kg"] for r in rows if not r["baseline"]),
        center_of_mass_x_m=com,
        original_center_of_mass_x_m=original,
        shift_m=com - original,
        added_static_moment_nm=sum(
            r["mass_kg"] * 9.80665 * r["x_m"] for r in rows if not r["baseline"]
        ),
    )
    return result


def power(rows, max_gap_s=2):
    result = {
        "status": "BLOCKED",
        "energy_wh": None,
        "runtime_hours": None,
        "scope": "one same-domain meter trace; no battery/runtime extrapolation",
    }
    if not numeric(max_gap_s) or max_gap_s <= 0:
        raise ValueError("positive maximum gap")
    if len(rows) < 2:
        return result
    if (
        len({r.get("domain") for r in rows}) != 1
        or not rows[0].get("domain")
        or any(
            not r.get("evidence")
            or not numeric(r.get("t_s"))
            or not numeric(r.get("watts"))
            or r["watts"] < 0
            for r in rows
        )
    ):
        return {**result, "status": "FAIL"}
    gaps = [b["t_s"] - a["t_s"] for a, b in zip(rows, rows[1:], strict=False)]
    if min(gaps) <= 0:
        return {**result, "status": "FAIL"}
    if max(gaps) > max_gap_s:
        return result
    energy = (
        sum(
            (a["watts"] + b["watts"]) / 2 * dt
            for a, b, dt in zip(rows, rows[1:], gaps, strict=False)
        )
        / 3600
    )
    return {
        **result,
        "status": "PASS",
        "energy_wh": energy,
        "duration_s": sum(gaps),
        "peak_sampled_watts": max(r["watts"] for r in rows),
        "peak_transient_captured": False,
    }


def percentile(values, q, minimum):
    if len(values) < minimum:
        return None
    v = sorted(values)
    x = (len(v) - 1) * q
    lo = math.floor(x)
    hi = math.ceil(x)
    return v[lo] + (v[hi] - v[lo]) * (x - lo)


def wireless(rows):
    sends = {}
    acks = {}
    duplicates = 0
    unknown = 0
    expired = 0
    previous = {}
    failure = []
    for r in rows:
        if (
            r.get("kind") not in ("send", "ack")
            or not isinstance(r.get("session"), str)
            or type(r.get("sequence")) is not int
            or not 0 <= r["sequence"] <= 65535
            or not numeric(r.get("t_s"))
        ):
            failure.append("invalid_event")
            continue
        session = r["session"]
        key = (session, r["sequence"])
        t = r["t_s"]
        if session in previous and t < previous[session]:
            failure.append("clock_disorder")
        previous[session] = t
        if r["kind"] == "send":
            if key in sends:
                failure.append("sequence_reuse_without_new_session")
            elif not numeric(r.get("expiry_s")) or r["expiry_s"] < t:
                failure.append("invalid_expiry")
            else:
                sends[key] = r
        elif key not in sends:
            unknown += 1
        elif key in acks:
            duplicates += 1
        elif t >= sends[key]["expiry_s"]:
            expired += 1
        else:
            acks[key] = t
    times = [(t - sends[k]["t_s"]) * 1000 for k, t in acks.items() if t >= sends[k]["t_s"]]
    return {
        "status": "FAIL" if failure else "PASS" if sends else "BLOCKED",
        "sent": len(sends),
        "acknowledged": len(acks),
        "duplicate_acks": duplicates,
        "unknown_acks": unknown,
        "expired_acks": expired,
        "failures": sorted(set(failure)),
        "ack_fraction": len(acks) / len(sends) if sends else None,
        "p50_ack_ms": percentile(times, 0.5, 1),
        "p95_ack_ms": percentile(times, 0.95, 20),
        "p99_ack_ms": percentile(times, 0.99, 100),
        "physical_delivery_verified": False,
        "scope": "host single clock per session; ACK is not motor onset; no BLE qualification",
    }


def endurance(rows, duration_s, max_gap_s=3):
    if not numeric(max_gap_s) or max_gap_s <= 0:
        raise ValueError("positive sample gap required")
    if not numeric(duration_s) or duration_s <= 0:
        raise ValueError("positive duration required")
    failures = []
    times = [r["monotonic_s"] for r in rows if numeric(r.get("monotonic_s"))]
    duration = times[-1] - times[0] if len(times) > 1 else 0
    if len(times) != len(rows) or any(b <= a for a, b in zip(times, times[1:], strict=False)):
        failures.append("clock_disorder")
    if any(b - a > max_gap_s for a, b in zip(times, times[1:], strict=False)):
        failures.append("telemetry_gap")
    if duration < duration_s:
        failures.append("duration_incomplete")
    if any(r.get("assessment", {}).get("status") == "FAIL" for r in rows):
        failures.append("health_violation")
    blocked = not rows or any(r.get("assessment", {}).get("status") != "PASS" for r in rows)
    rss = [r.get("process_rss_mb") for r in rows if numeric(r.get("process_rss_mb"))]
    return {
        "status": "FAIL" if failures else "BLOCKED" if blocked else "PASS",
        "failures": failures,
        "observed_duration_s": duration,
        "requested_duration_s": duration_s,
        "samples": len(rows),
        "independent_sessions": 1,
        "physical_validation": False,
        "rss_change_mb": rss[-1] - rss[0] if len(rss) > 1 else None,
        "scope": "one diagnostic session; RSS change alone is not proof of a leak",
        "battery_runtime_h": None,
        "mount_validated": False,
    }
