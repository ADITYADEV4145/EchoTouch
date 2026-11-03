"""Real PNG RGB-D → CPU detector → scene → A/B/C → virtual four-motor dashboard."""

import argparse
import hashlib
import json
import platform
import resource
from dataclasses import asdict
from enum import Enum
from pathlib import Path
from time import perf_counter_ns

import numpy as np

from echotouch.spatial_runtime import SpatialRuntime
from echotouch.tactile import Preferences
from echotouch.vision.detector import YoloXNano
from echotouch.vision.recording import PNGRecording
from phase3.evidence import freeze_sources


def json_default(value):
    if isinstance(value, Enum):
        return value.value
    raise TypeError(type(value).__name__)


def run(
    manifest: Path, model: Path, sha256: str, output: Path, preferences: Preferences | None = None
) -> dict:
    from PIL import Image

    preferences = preferences or Preferences()
    recording = PNGRecording(manifest)
    startup = perf_counter_ns()
    detector = YoloXNano(model, sha256)
    startup_ns = perf_counter_ns() - startup
    runtime = SpatialRuntime(recording.camera, preferences)
    output.mkdir(parents=True, exist_ok=False)
    root = Path(__file__).resolve().parents[1]
    frozen_source = freeze_sources(root, output)
    (output / "frames").mkdir()
    rows = []
    try:
        for index, frame in enumerate(recording):
            start = perf_counter_ns()
            detections = detector.detect(frame.rgb)
            detector_ns = perf_counter_ns() - start
            row = runtime.step(frame, detections, source_ok=True)
            row["detector_ns"] = detector_ns
            row["pipeline_ns"] = perf_counter_ns() - start
            row["image"] = f"frames/{index:04d}.jpg"
            Image.fromarray(frame.rgb).save(output / row["image"], quality=85)
            rows.append(row)
    except Exception as error:
        failure_time = max(0.0, runtime.perception.tracker.previous_s + 0.001)
        fault = runtime.fail(failure_time, type(error).__name__)
        (output / "FAILED.json").write_text(
            json.dumps(
                {
                    "completed_frames": len(rows),
                    "error": type(error).__name__,
                    "message": str(error),
                    "fault": fault,
                }
            )
        )
        with (output / "partial_trace.jsonl").open("w") as stream:
            for row in rows:
                stream.write(json.dumps(row, default=json_default, allow_nan=False) + "\n")
        raise
    if not rows:
        raise ValueError("no recording frames processed")
    source = hashlib.sha256()
    root = Path(__file__).resolve().parents[1]
    for path in sorted([*root.glob("src/**/*.py"), *root.glob("phase3/*.py")]):
        source.update(str(path.relative_to(root)).encode())
        source.update(path.read_bytes())
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    summary = {
        "schema_version": 1,
        "evidence": recording.metadata.get("kind", "unverified_recording")
        + " input; estimated perception; simulated motors",
        "recording_manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
        "recording": recording.metadata,
        "model": detector.provenance,
        "source_sha256": source.hexdigest(),
        "source_snapshot_digest": frozen_source,
        "lock_sha256": hashlib.sha256((root / "uv.lock").read_bytes()).hexdigest(),
        "preferences": asdict(preferences),
        "frames": len(rows),
        "environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "numpy": np.__version__,
        },
        "startup_ms": startup_ns / 1e6,
        "process_peak_rss_bytes": rss if platform.system() == "Darwin" else rss * 1024,
        "rss_scope": "whole Python process high-water mark; not model-only allocation",
        "timing_scope": "sequential CPU compute; excludes PNG/JPEG/dashboard IO and BLE/motors",
        "pipeline_median_ms": float(np.median([r["pipeline_ns"] for r in rows]) / 1e6),
        "pipeline_p95_ms": float(np.percentile([r["pipeline_ns"] for r in rows], 95) / 1e6),
        "detector_median_ms": float(np.median([r["detector_ns"] for r in rows]) / 1e6),
        "sequential_processing_fps": len(rows) / sum(r["pipeline_ns"] / 1e9 for r in rows),
        "detections": sum(len(r["detections"]) for r in rows),
        "metric_object_observations": sum(len(r["scene"]["objects"]) for r in rows),
        "guidance_unavailable_frames": sum(r["guidance"]["state"] == "unavailable" for r in rows),
        "hazard_precision": None,
        "hazard_recall": None,
        "label_limitation": "no independent hazard/box/ID annotations; predictions are not truth",
        "systems": {
            key: {
                "scheduled_cues": sum(len(r["systems"][key]["scheduler"]["cues"]) for r in rows),
                "emitted_patterns": sum(
                    t["reason"] == "emitted" for r in rows for t in r["systems"][key]["transport"]
                ),
                "health_transitions": sum(
                    r["systems"][key]["scheduler"]["health"] is not None for r in rows
                ),
                "nonzero_motor_frames": sum(any(r["systems"][key]["motors"]) for r in rows),
            }
            for key in "ABC"
        },
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    with (output / "trace.jsonl").open("w") as stream:
        for row in rows:
            stream.write(json.dumps(row, default=json_default, allow_nan=False) + "\n")
    from echotouch.web.template import dashboard_template

    template = dashboard_template()
    payload = json.dumps(
        {"summary": summary, "rows": rows}, default=json_default, allow_nan=False
    ).replace("<", "\\u003c")
    (output / "dashboard.html").write_text(template.replace("/*PAYLOAD*/", payload))
    print(
        json.dumps(
            {
                k: summary[k]
                for k in (
                    "frames",
                    "detections",
                    "metric_object_observations",
                    "pipeline_median_ms",
                    "systems",
                )
            }
        )
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--preferences", type=Path)
    args = parser.parse_args()
    preferences = (
        Preferences(**json.loads(args.preferences.read_text()))
        if args.preferences
        else Preferences()
    )
    run(args.manifest, args.model, args.sha256, args.output, preferences)


if __name__ == "__main__":
    main()
