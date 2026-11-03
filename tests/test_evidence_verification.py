"""Historical evidence checks stay active after source evolution and under -O."""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "manuscript/tools/prepare_sources.py"
SPEC = importlib.util.spec_from_file_location("prepare_sources", TOOL)
prepare = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prepare)
MEASURED = "0e42db363b13fcf4f29020bd0212daa48952d1a8"


def test_measured_commit_hash_and_current_source_are_distinguished():
    historical = prepare.measured_source_digest(ROOT, MEASURED)
    assert historical == "963619b2c538441bc5228b83f58b6f2c777ea73bc067fab44e043390f6365f72"
    assert prepare.measured_source_digest(ROOT) != historical
    with pytest.raises(ValueError, match="full measured"):
        prepare.measured_source_digest(ROOT, "main")


def test_integrity_guard_cannot_be_removed_by_python_optimization():
    code = (
        "import importlib.util; "
        f"s=importlib.util.spec_from_file_location('prepare', {str(TOOL)!r}); "
        "m=importlib.util.module_from_spec(s); s.loader.exec_module(m); "
        "m.require(False, 'corrupt fixture')"
    )
    for flags in ([], ["-O"]):
        completed = subprocess.run(
            [sys.executable, *flags, "-c", code], capture_output=True, text=True, check=False
        )
        assert completed.returncode != 0
        assert "ValueError: corrupt fixture" in completed.stderr
