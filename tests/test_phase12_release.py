"""Release contracts and deterministic randomized invariants, never hardware validation."""

import asyncio
import copy
import stat
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from echotouch.jsonio import read_json
from echotouch.research.intelligence import Policy
from echotouch.rgbd.contracts import Capabilities, DepthFrame, Encoding, Origin
from echotouch.runtime.config import InputConfig, RuntimeConfig, TransportConfig
from echotouch.runtime.contracts import Mode
from echotouch.runtime.coordinator import Coordinator
from echotouch.runtime.inputs import metric_inputs
from echotouch.vision.backend import ModelConfig
from phase12.annotations import reviewed, split_check, validate
from phase12.audit import normalize
from phase12.common import save, sha
from phase12.deploy import safe_config
from phase12.evaluate import check_config


def annotation():
    return {
        "schema": 1,
        "recording_id": "synthetic-contract-example",
        "recording_sha256": "a" * 64,
        "session_id": "analytic-session",
        "split": "development",
        "annotator": "test-annotator",
        "label_origin": "manual_independent",
        "provenance": "Test data only, not actual human labels",
        "frame_times_s": [0, 0.1, 0.2],
        "duration_s": 0.3,
        "coverage": "complete",
        "labels": [
            {
                "label_id": "h1",
                "object_id": "obj1",
                "category": "obstacle",
                "first_frame": 0,
                "last_frame": 2,
                "onset_s": 0,
                "resolution_s": 0.3,
                "hazard": True,
                "observable_s": 0,
                "deadline_s": 0.2,
                "sector": 1,
                "occlusion": "none",
                "camera_motion": "unknown",
                "sensor_quality": "good",
                "provenance": "analytic test references",
            }
        ],
    }


def test_annotations_reviews_disagreement_and_tampering(tmp_path):
    path = tmp_path / "labels.json"
    save(path, annotation())
    with pytest.raises(ValueError, match="two independent"):
        reviewed(path, [], for_evaluation=True)
    reviews = []
    for i in range(2):
        p = tmp_path / f"review{i}.json"
        save(
            p,
            {
                "schema": 1,
                "annotation_sha256": sha(path),
                "reviewer": f"test-reviewer-{i}",
                "decision": "accept",
                "rationale": "Analytic test of review machinery only",
            },
        )
        reviews.append(p)
    assert len(reviewed(path, reviews, for_evaluation=True)[1]) == 1
    data = read_json(reviews[1])
    data["decision"] = "disagree"
    save(reviews[1], data)
    with pytest.raises(ValueError, match="unresolved disagreement"):
        reviewed(path, reviews, for_evaluation=True)
    data = annotation()
    data["labels"][0]["category"] = "edited"
    save(path, data)
    with pytest.raises(ValueError, match="hash-bound"):
        reviewed(path, reviews, for_evaluation=True)


@pytest.mark.parametrize(
    "field,value",
    [
        ("label_origin", "model_prediction"),
        ("frame_times_s", [0, 0.1, 0.1]),
        ("coverage", "assumed_complete"),
        ("recording_sha256", "unknown"),
    ],
)
def test_invalid_annotation_metadata(field, value):
    d = annotation()
    d[field] = value
    with pytest.raises(ValueError):
        validate(d)


def test_independent_distance_provenance_and_group_leakage():
    d = annotation()
    d["labels"][0]["distance_m"] = 1.0
    with pytest.raises(ValueError, match="independent reference"):
        validate(d)
    d = annotation()
    other = copy.deepcopy(d)
    other["split"] = "heldout"
    with pytest.raises(ValueError, match="split leakage"):
        split_check([d, other])
    other["session_id"] = "new-session"
    other["recording_sha256"] = "b" * 64
    split_check([d, other])


@pytest.mark.parametrize("factory", [Policy.load, ModelConfig.load, read_json])
def test_strict_configuration_duplicate_nonfinite_and_size(tmp_path, factory):
    path = tmp_path / "config.json"
    for text in ('{"schema":1,"schema":1}', '{"schema":NaN}', " " * 1048577):
        path.write_text(text)
        with pytest.raises(ValueError):
            factory(path)


def test_replay_event_limit_before_decode(tmp_path):
    path = tmp_path / "input.jsonl"
    path.write_text('{"padding":"' + "a" * 262145 + '"}\n')
    c = RuntimeConfig(mode=Mode.REPLAY, input=InputConfig(kind="evidence_replay", path=str(path)))
    with pytest.raises(ValueError, match="event too large"):
        list(metric_inputs(c))


def test_deployment_cannot_activate_or_use_replay():
    with pytest.raises(PermissionError):
        safe_config(RuntimeConfig())
    c = RuntimeConfig.load("configs/phase12/live_rgb_diagnostic.json")
    safe_config(c)
    with pytest.raises(PermissionError):
        safe_config(replace(c, dashboard=True))
    assert "--activate" not in Path("phase12/service_entry.py").read_text()


def test_seed_split_contract_and_historical_failed_gate():
    c = read_json("configs/phase12/experiment.json")
    check_config(c)
    c["heldout_seeds"] = [c["development_seeds"][0]]
    with pytest.raises(ValueError, match="split leakage"):
        check_config(c)
    assert normalize("FAIL") == "FAIL" and normalize("PASS SOFTWARE") == "PASS"
    assert normalize("UNAVAILABLE") == "BLOCKED"
    with pytest.raises(ValueError):
        normalize("probably works")


def test_randomized_depth_units_invalid_support_and_owned_buffers():
    rng = np.random.default_rng(12077)
    for enc, scale in (
        (Encoding.MM, 0.001),
        (Encoding.UM100, 0.0001),
        (Encoding.DOCUMENTED, 0.0002),
    ):
        cap = Capabilities(
            "analytic", Origin.SYNTHETIC, 8, 8, enc, scale, "test unit definition", "test", None
        )
        for n in range(25):
            a = rng.integers(0, 65536, (8, 8), dtype=np.uint16)
            f = DepthFrame(str(n), cap, 1, a, 16, n, n, (0, 65535))
            expected = a.astype(np.float32) * scale
            valid = (a != 0) & (a != 65535) & (expected >= 0.1) & (expected <= 10)
            assert np.array_equal(np.isfinite(f.meters()), valid)
            assert np.allclose(f.meters()[valid], expected[valid])
            a[:] = 0
            assert np.array_equal(np.isfinite(f.meters()), valid)


def test_repeat_restart_closes_native_resources_private_outputs(tmp_path):
    c = RuntimeConfig(transport=TransportConfig(kind="native"), max_frames=4)
    for n in range(3):
        out = tmp_path / f"restart-{n}"
        instance = Coordinator(c, out, activate=True)
        result = asyncio.run(instance.execute())
        assert result["success"] and instance.closed and not result["physical_output"]
        assert stat.S_IMODE(out.stat().st_mode) == 0o700
        assert result["log"]["complete"]


def test_deterministic_packet_corruption_never_parses_as_valid_command():
    import random

    from echotouch.wearable.protocol import Op, Packet

    rng = random.Random(12077)
    for sequence in range(300):
        packet = Packet(
            Op.DEVICE_STATUS, device=1, boot=1, session=2, sequence=sequence, device_ms=sequence
        )
        encoded = packet.pack()
        assert Packet.unpack(encoded) == packet
        broken = bytearray(encoded)
        bit = rng.randrange(320)
        broken[bit // 8] ^= 1 << (bit % 8)
        with pytest.raises(ValueError):
            Packet.unpack(bytes(broken))


def test_pinned_synthetic_archive_replay_matches_actual_outputs(tmp_path, monkeypatch):
    from phase12 import evaluate as study

    monkeypatch.setattr(study, "FAMILIES", ("stationary", "sensor_failure"))
    c = read_json("configs/phase12/experiment.json")
    for split in ("development", "validation", "heldout"):
        c[split + "_seeds"] = c[split + "_seeds"][:1]
    c["methods"] = ["threshold", "phase5_C_matched_budget", "risk_gated"]
    first = tmp_path / "generated"
    second = tmp_path / "replayed"
    study.run(c, first)
    study.run(c, second, first / "sequences.jsonl.gz")
    a, b = read_json(first / "summary.json"), read_json(second / "summary.json")
    assert a["logical_sha256"] == b["logical_sha256"]
    assert a["heldout"] == b["heldout"] and a["runs"] == 18
    assert all(
        r["unavailable_ticks"] > 0 and r["accepted_during_unavailability"] == 0
        for r in a["heldout"].values()
    )
    assert (first / "events.csv").read_bytes() == (second / "events.csv").read_bytes()


def test_boolean_schema_and_model_threshold_are_not_numeric_configuration():
    with pytest.raises(ValueError):
        Policy(schema=True)
    with pytest.raises(ValueError):
        ModelConfig(threshold=True)


def test_capacity_compute_performance_smoke_budget(tmp_path):
    from phase12.profile import profile

    r = profile(tmp_path / "performance")
    assert r["performance_smoke_status"] == "PASS"
    assert r["stages_ms"]["hazard_scheduler_virtual"]["p99"] <= 250
    assert r["max_synthetic_pending"] <= 128
    assert r["actual_depth_latency_ms"] is None and r["physical_actuation_latency_ms"] is None
