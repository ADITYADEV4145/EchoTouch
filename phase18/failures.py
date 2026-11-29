"""Evidence-linked cause candidates; not independently verified causal explanations."""

from echotouch.research.events import Cue
from echotouch.research.metrics import matches

TAXONOMY = (
    "PERCEPTION_FAILURE",
    "DEPTH_FAILURE",
    "TRACKING_FAILURE",
    "TEMPORAL_REASONING_FAILURE",
    "SCHEDULING_FAILURE",
    "TRANSPORT_FAILURE",
    "ACTUATION_FAILURE",
    "ANNOTATION_AMBIGUITY",
)


def case(sequence, hazard, rows):
    cues = [Cue(**c) for r in rows for c in r["accepted"]]
    first = min((c.timestamp_s for c in cues if matches(c, hazard)), default=None)
    if first is not None and first <= hazard.deadline_s + 1e-9:
        return None
    window = [
        r
        for r in rows
        if hazard.start_s <= sequence.snapshots[r["frame"]].timestamp_s < hazard.end_s
    ]
    evidence = []
    categories = set()
    has_actor = False
    eligible = False
    for r in window:
        snapshot = sequence.snapshots[r["frame"]]
        track = next((t for t in snapshot.tracks if t.track_id == hazard.track_id), None)
        has_actor |= track is not None
        detail = r.get("detail", {})
        item = next(
            (h for h in detail.get("hazards", []) if hazard.track_id in h.get("track_ids", [])),
            None,
        )
        reasons = item.get("missing_evidence", []) if item else []
        if "insufficient_temporal_support" in reasons:
            categories.add("TEMPORAL_REASONING_FAILURE")
        if item and item.get("inconsistencies"):
            categories.add("TRACKING_FAILURE")
        if sequence.family == "poor_depth" and "uncertainty_gate" in reasons:
            categories.add("DEPTH_FAILURE")
        if item and not reasons:
            eligible = True
        evidence.append(
            {
                "frame": r["frame"],
                "timestamp_s": snapshot.timestamp_s,
                "sensor_available": snapshot.sensor_ok,
                "actor_observed": track is not None,
                "tracking": "oracle_identity; not real tracker validation",
                "depth_std_m": track.depth_std_m if track else None,
                "risk": item.get("risk") if item else None,
                "eligibility_reasons": reasons,
                "scheduler_state": item.get("alert_state") if item else None,
                "decisions": detail.get("decisions", detail.get("legacy", {}).get("decisions", [])),
                "intents": detail.get("intents", []),
                "virtual_delivery": detail.get("delivery", detail.get("transport", [])),
                "accepted": r["accepted"],
                "physical_actuation": None,
            }
        )
    if not has_actor:
        categories.add("PERCEPTION_FAILURE")
    if eligible or not categories:
        categories.add("SCHEDULING_FAILURE")
    # Generic source loss cannot distinguish acquisition, depth or annotation effects.
    if any(e["sensor_available"] is not True for e in evidence):
        categories.add("ANNOTATION_AMBIGUITY")
    return {
        "sequence": sequence.sequence_id,
        "family": sequence.family,
        "seed": sequence.seed,
        "split": sequence.split,
        "method": rows[0]["method"],
        "hazard_id": hazard.hazard_id,
        "hazard_type": "latent_future_envelope_or_near_corridor",
        "frame_range": [window[0]["frame"], window[-1]["frame"]] if window else None,
        "onset_s": hazard.start_s,
        "resolution_s": hazard.end_s,
        "deadline_s": hazard.deadline_s,
        "first_alert_s": first,
        "outcome": "missed" if first is None else "late",
        "cause_candidates": sorted(categories),
        "cause_status": "INFERRED_REQUIRES_INDEPENDENT_REVIEW",
        "unobserved_stages": [
            "real_perception",
            "real_tracking",
            "wireless_transport",
            "physical_actuation",
        ],
        "evidence": evidence,
    }
