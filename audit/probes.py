"""Reproduce audit observations without editing measured code, configs or results."""

import csv
import gzip
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import asdict
from pathlib import Path

import numpy as np

from deployment.mock import Host, Wrist
from deployment.protocol import Op
from echotouch.config import Config
from echotouch.input import Frame
from echotouch.perception import observe
from echotouch.research.events import Cue, Snapshot, Track
from echotouch.research.io import read_events
from echotouch.research.metrics import evaluate
from echotouch.research.risk import assess
from echotouch.research.scenarios import Hazard
from echotouch.research.scheduling import EventScheduler, SchedulerConfig

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results/research_engine"


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_hashes() -> dict:
    paths = [*ROOT.glob("src/**/*.py"), *ROOT.glob("scripts/*.py"), ROOT / "uv.lock"]
    paths += [p for p in RESULTS.rglob("*") if p.is_file()]
    return {str(p.relative_to(ROOT)): file_hash(p) for p in sorted(paths)}


def rows(name: str) -> list[dict]:
    with (RESULTS / name).open() as stream:
        return list(csv.DictReader(stream))


def motion_flag() -> dict:
    outcomes = {}
    with tempfile.TemporaryDirectory() as directory:
        for flag in (False, "false"):
            track = Track("a", (0, 3), 0, (0, -1), motion_reliable=flag)
            path = Path(directory) / "events.jsonl"
            path.write_text(json.dumps({"schema_version": 1, **asdict(Snapshot(0, (track,)))}))
            replayed = tuple(read_events(path))[0].tracks[0]
            risk = assess(replayed, "sparse", 1, SchedulerConfig())
            outcomes[repr(flag)] = {"ttc_s": risk.ttc_s, "score": risk.score}
    return {
        "evidence": "software reproduction with malformed synthetic input",
        "outcomes": outcomes,
        "non_boolean_reliability_accepted": outcomes["'false'"]["ttc_s"] is not None,
    }


def invalid_id() -> dict:
    track = Track(1, (0, 1), 0)
    try:
        EventScheduler("A", SchedulerConfig()).step(Snapshot(0, (track,)))
    except ValueError as error:
        return {"track_accepted_numeric_id": True, "downstream_failure": str(error)}
    return {"track_accepted_numeric_id": True, "downstream_failure": None}


def health_transition() -> dict:
    scheduler = EventScheduler("C", SchedulerConfig())
    first = scheduler.step(Snapshot(0, (Track("a", (0, 1), 0, confidence=0.1),)))
    empty = scheduler.step(Snapshot(0.2, ()))
    return {
        "first_health": first.health,
        "empty_tracks_health": empty.health,
        "interpretation": (
            "global recovery inferred from empty detections; no independent recovery evidence"
        ),
    }


def delayed_ack() -> dict:
    wrist, host = Wrist(), Host(7)
    wrist.connect(7, 0, authorized=True)
    host.observe(0)
    payload = host.prepare(Op.ARM, 0)
    host.acknowledge(wrist.receive(payload, 0).pack(), 0)
    payload = host.prepare(Op.ALERT, 0, duration_ms=300, mask=1, amplitude=80)
    ack = wrist.receive(payload, 0).pack()
    wrist.tick(260)
    accepted = host.acknowledge(ack, 260)  # no timely host tick callback
    return {
        "evidence": "virtual-clock callback-stall reproduction, not physical timing",
        "ack_received_ms": 260,
        "source_ttl_ms": host.source_ttl_ms,
        "ack_timeout_ms": host.ack_timeout_ms,
        "accepted": accepted,
        "host_armed": host.armed,
        "host_closed": host.closed,
        "wrist_logically_active": wrist.active is not None,
        "interpretation": (
            "ACK handler checks packet TTL but not stale source or elapsed ACK timeout"
        ),
    }


def early_warning() -> dict:
    hazard = Hazard("h", "a", 1, 2, 1.8, ((1, 2),))
    result = evaluate((Cue(0.9, 2, ("a",), 1, 1),), (hazard,), 3)
    return {
        "evidence": "handcrafted synthetic endpoint fixture",
        "cue_ms_before_onset": 100,
        "metrics": asdict(result),
        "interpretation": (
            "active-interval definition rejects early warnings; utility is unvalidated"
        ),
    }


def context_ablation() -> dict:
    track = Track("a", (0, 3), 0, (0, -1))
    config = SchedulerConfig(disabled=("context",))
    return {
        "no_context_ttc_in_camera_motion": assess(track, "camera_motion", 1, config).ttc_s,
        "no_context_ttc_in_unknown": assess(track, "unknown", 1, config).ttc_s,
        "interpretation": "camera-motion context guard survives the named context ablation",
    }


def depth_outlier() -> dict:
    frame = Frame(0, np.zeros((4, 4, 3), dtype=np.uint8), np.full((4, 4), 3.0), np.ones((4, 4)))
    before = [asdict(o) for o in observe(frame, Config())]
    frame.depth_m[0, 0] = 0.05
    after = [asdict(o) for o in observe(frame, Config())]
    return {
        "evidence": "toy registered depth array, not stereo-camera validation",
        "before": before,
        "after": after,
        "interpretation": (
            "one valid-depth outlier dominates minimum; frozen Frame arrays remain mutable"
        ),
    }


def optimized_python_bypasses_integrity() -> dict:
    # Only a disposable copy is corrupted. Never edit the archived study.
    with tempfile.TemporaryDirectory() as directory:
        clone = Path(directory)
        for name in (
            "src",
            "scripts",
            "docs/research",
            "results/research_engine",
            "manuscript/latex",
        ):
            shutil.copytree(ROOT / name, clone / name)
        (clone / "manuscript/tools").mkdir(parents=True)
        shutil.copy2(ROOT / "manuscript/tools/prepare_sources.py", clone / "manuscript/tools")
        shutil.copy2(ROOT / "uv.lock", clone / "uv.lock")
        summary = clone / "results/research_engine/heldout_summary.csv"
        summary.write_bytes(summary.read_bytes() + b"\n")  # invalidate expected hash only
        tool = str(clone / "manuscript/tools/prepare_sources.py")
        normal = subprocess.run([sys.executable, tool], capture_output=True, text=True, check=False)
        optimized = subprocess.run(
            [sys.executable, "-O", tool], capture_output=True, text=True, check=False
        )
        return {
            "evidence": "integrity-check test on disposable copy; numeric results unmodified",
            "normal_returncode": normal.returncode,
            "normal_rejected_hash": "AssertionError" in normal.stderr,
            "optimized_returncode": optimized.returncode,
            "optimized_stdout": optimized.stdout.strip(),
        }


def archive_snapshot() -> dict:
    with zipfile.ZipFile(
        ROOT / "manuscript/reproducibility/echotouch-review-package.zip"
    ) as archive:
        manifest = json.loads(archive.read("REVIEW_MANIFEST.json"))["files"]
        invalid = [
            p for p, h in manifest.items() if hashlib.sha256(archive.read(p)).hexdigest() != h
        ]
        differing = [
            p for p, h in manifest.items() if (ROOT / p).exists() and file_hash(ROOT / p) != h
        ]
    return {
        "files": len(manifest),
        "internally_invalid": invalid,
        "different_from_current_tree": differing,
        "includes_deployment": any(p.startswith("deployment/") for p in manifest),
        "interpretation": (
            "valid historical research snapshot, not complete current deployment package"
        ),
    }


def corpus_checks() -> dict:
    bad_motion_flags = 0
    with gzip.open(RESULTS / "inputs.jsonl.gz", "rt") as stream:
        inputs = [json.loads(line) for line in stream]
    for sequence in inputs:
        for snapshot in sequence["snapshots"]:
            bad_motion_flags += sum(
                type(t["motion_reliable"]) is not bool for t in snapshot["tracks"]
            )
    all_rows = rows("metrics.csv")
    main_rows = [r for r in all_rows if r["split"] == "heldout"]
    health = {s: sum(int(r["health_events"]) for r in main_rows if r["system"] == s) for s in "ABC"}
    return {
        "sequences": len(inputs),
        "bad_motion_flags_in_archived_corpus": bad_motion_flags,
        "unique_hash_per_sequence": all(
            len({r["input_sha256"] for r in all_rows if r["sequence_id"] == seq["sequence_id"]})
            == 1
            for seq in inputs
        ),
        "heldout_hazards_by_family": {
            r["family"]: int(r["hazards"]) for r in rows("family_summary.csv") if r["system"] == "C"
        },
        "heldout_health_transitions_excluded_from_cue_rate": health,
    }


def main() -> None:
    before = frozen_hashes()
    evidence = {
        "audited_commit": "0e42db363b13fcf4f29020bd0212daa48952d1a8",
        "kind": "software audit observations, not physical hardware tests",
        "motion_flag": motion_flag(),
        "invalid_id": invalid_id(),
        "health_transition": health_transition(),
        "delayed_ack": delayed_ack(),
        "early_warning": early_warning(),
        "context_ablation": context_ablation(),
        "depth_outlier": depth_outlier(),
        "integrity_under_python_optimization": optimized_python_bypasses_integrity(),
        "archive": archive_snapshot(),
        "corpus": corpus_checks(),
    }
    if frozen_hashes() != before:
        raise RuntimeError("audit changed frozen research files")
    evidence["frozen_research_files_unchanged"] = True
    output = ROOT / "audit/evidence/probes.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(evidence, indent=2, allow_nan=False) + "\n")
    print(f"Wrote audit observations: {output.relative_to(ROOT)}; research files unchanged")


if __name__ == "__main__":
    main()
