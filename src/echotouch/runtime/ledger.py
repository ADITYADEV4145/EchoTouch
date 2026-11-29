"""Observable causal IDs and timestamp scope; never infer exposure or motor onset."""

import math

from echotouch.runtime.contracts import Stage


def ledger(owner, frame, observation, row, hazard, deliveries, marks, queue_ns, reasons):
    root = f"{owner.run_id}:frame:{owner.frame_number}:{frame.epoch}:{frame.frame_id}"
    perception = row.get("perception", {}) if row else {}
    candidates = [
        {"track_id": c.track_id, "sensor_confidence": c.confidence} for c in frame.candidates
    ]
    # RGBScene exposes object identities even when no metric Candidate can be emitted.
    objects = perception.get("tracks", [])
    decisions = hazard.get("decisions", hazard.get("hazards", []))
    nodes = []
    parent = None
    for stage in (
        Stage.FRAME,
        Stage.OBSERVATION,
        Stage.PERCEPTION,
        Stage.SCENE,
        Stage.EVIDENCE,
        Stage.INTENT,
    ):
        identity = root + ":" + stage.value
        nodes.append({"id": identity, "parent": parent, "stage": stage.value})
        parent = identity
    t0 = (
        int(observation.rgb.host_s * 1e9)
        if observation and observation.rgb and owner.config.input.kind == "live"
        else None
    )
    source_clock = (
        "host_receive_not_exposure"
        if owner.config.input.kind == "live"
        else "event_clock_separate_from_host"
    )
    return {
        "schema": "echotouch.runtime.causal.v2",
        "frame_correlation_id": root,
        "frame_id": frame.frame_id,
        "epoch": frame.epoch,
        "sensor_id": frame.source,
        "capture_adapter": observation.input_kind if observation else "synthetic_evidence",
        "reported_sensor_clock": observation.rgb.clock_domain
        if observation and observation.rgb
        else None,
        "reported_sensor_timestamp_s": observation.rgb.device_s
        if observation and observation.rgb
        else None,
        "confidence_scope": "raw detector/association scores; not calibrated probabilities",
        "sensor_config_sha256": owner.references.get(owner.config.input.camera_config),
        "event_timestamp_s": frame.timestamp_s,
        "observation_age_s": queue_ns / 1e9,
        "perception_status": perception.get("status", "bypassed_synthetic_evidence"),
        "tracks": candidates,
        "rgb_objects": objects,
        "depth_status": {
            "available": bool(observation and observation.depth)
            or frame.geometry == "synthetic_metric",
            "geometry": frame.geometry,
            "calibration_id": frame.calibration_id,
            "physical_qualified": False,
        },
        "hazard_evidence": decisions,
        "decision_id": root + ":decision",
        "scheduler_outcome": hazard.get("status"),
        "suppression_reasons": {
            "runtime": reasons,
            "abstentions": hazard.get("abstention_reasons", []),
            "input_refusals": hazard.get("input_refusals", []),
            "delivery_decisions": hazard.get("delivery", []),
        },
        "commands": [
            {"command_id": d["command_id"], "intent_id": d["intent_id"], "status": d["state"]}
            for d in deliveries
        ],
        "nodes": nodes,
        "timestamps_ns": {"T0": t0, **marks, "T8": None},
        "T0_scope": source_clock,
        "T8_scope": "unmeasured_physical_vibration",
        "clock_domain": "host_monotonic_ns",
        "physical_output": False,
    }


def latency_summary(trace):
    """Exact observed endpoints only. Sparse samples do not support tail claims."""
    import numpy as np

    fields = {
        "camera_to_processing": ("T0", "T1"),
        "inference": ("T1", "T2"),
        "host_receive_to_inference_complete": ("T0", "T2"),
        "tracking": ("T2", "T3"),
        "decision": ("T3", "T4"),
        "scheduler_delay": ("T4", "T5"),
        "transport_queue": ("T5", "T6"),
        "ack": ("T6", "T7"),
        "host_receive_to_ack": ("T0", "T7"),
        "physical_actuation": ("T6", "T8"),
    }
    out = {}
    for name, (a, b) in fields.items():
        values = [
            (r[b] - r[a]) / 1e6
            for r in trace
            if r.get(a) is not None
            and r.get(b) is not None
            and all(math.isfinite(r[k]) for k in (a, b))
            and r[b] >= r[a]
        ]
        out[name] = {
            "n": len(values),
            "p50_ms": float(np.percentile(values, 50)) if values else None,
            "p95_ms": float(np.percentile(values, 95)) if len(values) >= 20 else None,
            "p99_ms": float(np.percentile(values, 99)) if len(values) >= 100 else None,
        }
    return out
