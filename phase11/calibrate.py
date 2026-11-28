"""Generate candidate reports from explicit observations; never installs calibration."""

import argparse
import json
from pathlib import Path

from echotouch.rgbd.calibration import (
    Calibration,
    CalibrationThresholds,
    alignment_report,
    checkerboard_candidate,
    known_distance_report,
    stereo_candidate,
)
from echotouch.runtime.config import read_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("range", "alignment", "checkerboard", "stereo"))
    parser.add_argument("--observations", type=Path, required=True)
    parser.add_argument("--calibration", type=Path)
    parser.add_argument(
        "--thresholds", type=Path, default=Path("configs/phase11/calibration_thresholds.json")
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = read_json(args.observations)
    limits = CalibrationThresholds(**read_json(args.thresholds))
    provenance = data["provenance"]
    if args.kind == "range":
        report = known_distance_report(
            data["measured_m"],
            data["reference_m"],
            reference_kind=data["reference_kind"],
            provenance=provenance,
            thresholds=limits,
        )
    elif args.kind == "alignment":
        report = alignment_report(
            data["expected_uv"],
            data["projected_uv"],
            split=data["split"],
            provenance=provenance,
            thresholds=limits,
        )
    elif args.kind == "checkerboard":
        report = checkerboard_candidate(
            data["object_points_m"],
            data["image_points_px"],
            data["image_size"],
            origin=data["origin"],
            provenance=provenance,
            thresholds=limits,
        )
    else:
        if args.calibration is None:
            parser.error("stereo requires explicit depth/RGB intrinsics via --calibration")
        calibration = Calibration.load(args.calibration)
        report = stereo_candidate(
            data["object_points_m"],
            data["depth_points_px"],
            data["rgb_points_px"],
            calibration.depth,
            calibration.rgb,
            origin=data["origin"],
            provenance=provenance,
            timing_evidence=data["timing_evidence"],
            thresholds=limits,
        )
    report["observations_path"] = str(args.observations)
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(f"Candidate report written to {args.output}; hardware qualification unchanged")


if __name__ == "__main__":
    main()
