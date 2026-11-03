import csv
import json
from pathlib import Path

import pytest

from phase3.experiments import run

CONFIG = Path(__file__).resolve().parents[1] / "configs/phase3_experiment_v1.json"


def test_common_budgets_identical_inputs_split_integrity_and_repeatability(tmp_path, monkeypatch):
    import phase3.figures

    monkeypatch.setattr(phase3.figures, "figures", lambda *args: None)
    config = json.loads(CONFIG.read_text())
    config["patterns_per_eight_second_sequence"] = [2]
    config["bootstrap_replicates"] = 100
    for split, seed in (("development", 3000), ("validation", 3100), ("heldout", 3200)):
        config[split + "_seeds"] = [seed]
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config))
    comparisons = []
    for output in (tmp_path / "one", tmp_path / "two"):
        evidence = run(path, output)
        assert evidence["runs"] == 240
        with (output / "metrics.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        hashes = {}
        for row in rows:
            assert int(row["emitted_total"]) <= int(row["budget"])
            assert int(row["emitted_total"]) == int(row["cues"]) + int(row["emitted_health"])
            hashes.setdefault(row["sequence"], set()).add(row["input_sha256"])
            row.pop("step_median_us")
            row.pop("step_p95_us")
        assert all(len(values) == 1 for values in hashes.values())
        comparisons.append(rows)
    assert comparisons[0] == comparisons[1]
    config["heldout_seeds"] = config["development_seeds"]
    path.write_text(json.dumps(config))
    with pytest.raises(ValueError, match="disjoint"):
        run(path, tmp_path / "bad")
