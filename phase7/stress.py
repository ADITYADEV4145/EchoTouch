"""Actual model on deterministic degraded recorded RGB; no accuracy ground truth."""

import argparse
import hashlib
import json
from dataclasses import replace
from pathlib import Path

import cv2
import numpy as np

from echotouch.live import LivePipeline
from echotouch.sensors.recording import replay
from echotouch.vision.backend import IsolatedDetector, ModelConfig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recording", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    base = next(replay(args.recording))
    rgb = base.rgb.image
    black = np.zeros_like(rgb)
    glare = rgb.copy()
    glare[80:400, 100:540] = 255
    occluded = rgb.copy()
    occluded[:, 200:440] = 0
    blur = cv2.blur(rgb, (31, 1))
    pan = cv2.warpAffine(rgb, np.float32([[1, 0, 100], [0, 1, 0]]), (rgb.shape[1], rgb.shape[0]))
    repeated = np.concatenate((rgb, rgb), axis=1)
    variants = {
        "blank": black,
        "dark": (rgb * 0.05).astype(np.uint8),
        "glare": glare,
        "motion_blur": blur,
        "fast_pan": pan,
        "partial_occlusion": occluded,
        "repeated_objects": repeated,
        "empty": black,
        "rapid_return": rgb,
    }
    detector = IsolatedDetector(ModelConfig(inference_timeout_s=0.5))
    pipeline = LivePipeline(detector)
    report = {
        "kind": "transformed-recording model smoke; not recorded natural conditions",
        "input_index_sha256": hashlib.sha256(
            (args.recording / "index.jsonl").read_bytes()
        ).hexdigest(),
        "model": detector.provenance,
        "cases": [],
    }
    sequence = 0
    try:
        for name, image in variants.items():
            rows = []
            for _ in range(3):
                obs = replace(
                    base,
                    rgb=replace(
                        base.rgb, image=image, host_s=1 + sequence * 0.1, sequence=sequence
                    ),
                    input_kind="recorded_rgb_transformed_fixture",
                )
                row = pipeline.process(obs)
                if (
                    row["physical_output"]
                    or row["scene"]["objects"]
                    or row["distance_decisions"] != "abstained"
                ):
                    raise ValueError("RGB-only safety contract")
                rows.append(row)
                sequence += 1
            report["cases"].append(
                {
                    "condition": name,
                    "frames": len(rows),
                    "perception_states": [r["perception"]["status"] for r in rows],
                    "detection_counts": [len(r["detections"]) for r in rows],
                    "motion_states": [r["perception"]["image_motion"]["status"] for r in rows],
                    "safety_contract": "PASS",
                }
            )
    finally:
        detector.close()
    (args.output / "summary.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
