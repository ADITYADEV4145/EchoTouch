import csv
import json
from dataclasses import asdict
from pathlib import Path

import pytest

from echotouch.research.io import read_events
from echotouch.research.scenarios import generate
from echotouch.research.study import load_study, run_study

CONFIG = Path(__file__).resolve().parents[1] / "configs" / "research_engine.json"


def test_split_overlap_is_rejected(tmp_path):
    config = json.loads(CONFIG.read_text())
    config["heldout_seeds"] = config["development_seeds"]
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(config))
    with pytest.raises(ValueError, match="disjoint"):
        load_study(path)


def test_protocol_change_requires_new_version(tmp_path):
    config = json.loads(CONFIG.read_text())
    config["protocol"]["dt_s"] = 0.1
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(config))
    with pytest.raises(ValueError, match="protocol"):
        load_study(path)


def test_runtime_event_roundtrip_without_labels(tmp_path):
    snapshots = generate("crossing", 3, "validation").snapshots
    path = tmp_path / "events.jsonl"
    path.write_text("\n".join(json.dumps({"schema_version": 1, **asdict(s)}) for s in snapshots))
    assert tuple(read_events(path)) == snapshots


def test_replay_invalid_version_and_time(tmp_path):
    snapshot = generate("stationary", 1, "development").snapshots[0]
    path = tmp_path / "events.jsonl"
    row = {"schema_version": 1, **asdict(snapshot)}
    path.write_text(json.dumps(row) + "\n" + json.dumps(row))
    with pytest.raises(ValueError, match="increase"):
        tuple(read_events(path))
    row["schema_version"] = 2
    path.write_text(json.dumps(row))
    with pytest.raises(ValueError, match="schema"):
        tuple(read_events(path))


def test_small_study_reproduces_metrics_and_preserves_input_identity(tmp_path):
    config = json.loads(CONFIG.read_text())
    for split, seed in (("development", 0), ("validation", 100), ("heldout", 200)):
        config[f"{split}_seeds"] = [seed]
    path = tmp_path / "study.json"
    path.write_text(json.dumps(config))
    outputs = [tmp_path / "one", tmp_path / "two"]
    normalized = []
    for output in outputs:
        provenance = run_study(path, output)
        assert provenance["sequences"] == 30
        assert provenance["runs"] == 630
        with (output / "metrics.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        hashes = {}
        for row in rows:
            hashes.setdefault(row["sequence_id"], set()).add(row["input_sha256"])
            row.pop("step_median_us")
            row.pop("step_p95_us")
        assert all(len(values) == 1 for values in hashes.values())
        normalized.append(rows)
    assert normalized[0] == normalized[1]
    assert (outputs[0] / "inputs.jsonl.gz").read_bytes() == (
        outputs[1] / "inputs.jsonl.gz"
    ).read_bytes()
    assert (outputs[0] / "calibrator.json").read_bytes() == (
        outputs[1] / "calibrator.json"
    ).read_bytes()
