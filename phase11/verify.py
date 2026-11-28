"""Versioned analytic replay plus optional private TUM diagnostics; no hardware claims."""

import argparse
import csv
import hashlib
import json
import time
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from echotouch.evidence import freeze_package
from echotouch.rgbd.association import associate
from echotouch.rgbd.calibration import (
    Calibration,
    CalibrationThresholds,
    Intrinsics,
    known_distance_report,
)
from echotouch.rgbd.contracts import Origin
from echotouch.rgbd.pipeline import Fusion
from echotouch.rgbd.sources import RecordedSource
from echotouch.rgbd.sync import ColorFrame, Synchronizer
from echotouch.rgbd.temporal import DistanceFilter
from echotouch.sensors.orbbec import Sample
from echotouch.vision.contracts import CameraModel, Detection
from echotouch.vision.recording import checked_path

UTC_TEST = datetime(2026, 11, 28, tzinfo=UTC)


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n")


def write_csv(path, rows):
    with path.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def synthetic(output, limits):
    fixture = Path("fixtures/phase11/analytic-mm-v1.json")
    cal = Calibration.load("fixtures/phase11/analytic-calibration-v1.json")
    source = RecordedSource(fixture)
    source.initialize()
    source.start()
    sync = Synchronizer()
    rows = []
    measured, reference = [], []
    box = Detection((2, 2, 14, 14), "analytic_plane_roi", 1)
    try:
        for i, entry in enumerate(source.rows):
            depth = source.read()
            # Explicit analytic RGB canvas, never real captured RGB.
            rgb = ColorFrame(
                str(i),
                "fixture_rgb",
                Origin.SYNTHETIC,
                1,
                Sample(
                    np.zeros((16, 16, 3), np.uint8),
                    depth.host_s,
                    i,
                    depth.sensor_s,
                    clock_domain=depth.source.sensor_clock,
                ),
                cal.calibration_id,
            )
            sync.add_rgb(rgb)
            sync.add_depth(depth)
            pair = sync.pop(time.monotonic())
            start = time.perf_counter_ns()
            a = associate(pair, box, cal, utc=UTC_TEST)
            duration = time.perf_counter_ns() - start
            measured.append(a.axial_m)
            reference.append(entry["reference_axial_m"])
            rows.append(
                {
                    "origin": "synthetic",
                    "scenario": entry["scenario"],
                    "frame": i,
                    "sensor_s": depth.sensor_s,
                    "reference_axial_m": reference[-1],
                    "estimate_axial_m": a.axial_m,
                    "distance_m": a.distance_m,
                    "valid_ratio": a.valid_ratio,
                    "sample_count": a.sample_count,
                    "uncertainty_proxy_m": a.total_std_m,
                    "pair_quality": pair.quality,
                    "association_cpu_ns": duration,
                    "physical_guidance": False,
                }
            )
    finally:
        source.stop()
    write_csv(output / "synthetic.csv", rows)
    positive = known_distance_report(
        measured,
        reference,
        reference_kind="analytic_synthetic_fixture",
        provenance="analytic planes v1",
        thresholds=limits,
    )
    negative = known_distance_report(
        np.array(measured) * 2,
        reference,
        reference_kind="analytic_synthetic_fixture",
        provenance="deliberately wrong scale 2x",
        thresholds=limits,
    )
    save(
        output / "range_reports.json",
        {"correct_analytic_scale": positive, "negative_wrong_scale": negative},
    )
    # Independent scenario labels are explicit mathematical perturbations.
    distance_filter = DistanceFilter()
    temporal = []
    for i in range(16):
        stamp = i * 0.1
        axial = 2 - i * 0.03
        scenario = "approaching_analytic_plane"
        if i == 6:
            axial, scenario = 4, "isolated_far_outlier"
        if i >= 10:
            axial, scenario = 0.5, "sudden_near_step"
        a = replace(a, timestamp_s=stamp, axial_m=axial, distance_m=axial, position_m=(0, 0, axial))
        if i == 8:
            state = distance_filter.missing(stamp)
            scenario = "depth_dropout"
        else:
            state = distance_filter.update(
                a, stamp, binding="analytic_run", motion="stationary_verified"
            )
        temporal.append(
            {
                "frame": i,
                "origin": "synthetic",
                "scenario": scenario,
                "timestamp_s": stamp,
                "input_axial_m": axial,
                "filtered_m": state.distance_m,
                "status": state.status,
                "radial_velocity_m_s": state.radial_velocity_m_s,
                "ttc_s": state.ttc_s,
            }
        )
    write_csv(output / "temporal.csv", temporal)
    if not positive["candidate_pass"] or negative["candidate_pass"]:
        raise RuntimeError("range positive/negative controls failed")
    if temporal[6]["filtered_m"] is not None or temporal[10]["status"] != "sudden_near_unfiltered":
        raise RuntimeError("temporal controls failed")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7, 3.5), layout="constrained")
    ax.plot(
        [r["timestamp_s"] for r in temporal],
        [r["input_axial_m"] for r in temporal],
        ".--",
        color="0.6",
        label="Analytic input",
    )
    ax.plot(
        [r["timestamp_s"] for r in temporal],
        [r["filtered_m"] for r in temporal],
        "o-",
        color="0.1",
        label="Available filter output",
    )
    ax.set(
        xlabel="Fixture time (s)",
        ylabel="Axial range (m)",
        title="Synthetic temporal policies — no physical measurements",
    )
    ax.legend(frameon=False)
    fig.savefig(output / "synthetic_temporal.png", dpi=180)
    fig.savefig(output / "synthetic_temporal.svg")
    plt.close(fig)
    return {
        "frames": len(rows),
        "temporal_frames": len(temporal),
        "correct_scale_candidate_pass": positive["candidate_pass"],
        "wrong_scale_candidate_pass": negative["candidate_pass"],
        "fixture_sha256": hashlib.sha256(fixture.read_bytes()).hexdigest(),
        "ground_truth": "analytic axial geometry, not independent physical measurement",
    }


def recorded(output, manifest):
    """Real depth units/availability diagnostics; central ROI is not an object label."""
    from PIL import Image

    source = RecordedSource(manifest)
    source.initialize()
    cam = CameraModel(**source.data["camera"])
    intrinsics = Intrinsics(cam)
    cal = Calibration(
        cam.calibration_id,
        "publisher-default-v1",
        Origin.RECORDED,
        "tum:rgb",
        source.active.source_id,
        intrinsics,
        intrinsics,
        ((1.0, 0, 0), (0, 1.0, 0), (0, 0, 1.0)),
        (0.0, 0, 0),
        "registered",
        "existing TUM manifest: publisher/default approximate calibration, unvalidated locally",
        source.active.scale_m,
        qualification="dataset_declared",
    )
    sync = Synchronizer()
    fusion = Fusion(cal)
    rows = []
    source.start()
    try:
        for i, entry in enumerate(source.rows):
            depth = source.read()
            rgb_path = checked_path(source.root, entry["rgb"])
            if hashlib.sha256(rgb_path.read_bytes()).hexdigest() != entry["rgb_sha256"]:
                raise ValueError("recorded RGB hash mismatch")
            with Image.open(rgb_path) as image:
                rgb = np.asarray(image.convert("RGB")).copy()
            frame = ColorFrame(
                str(i),
                "tum:rgb",
                Origin.RECORDED,
                source.epoch,
                Sample(
                    rgb, time.monotonic(), i, entry["timestamp_s"], clock_domain="tum_dataset_clock"
                ),
                cam.calibration_id,
            )
            sync.add_rgb(frame)
            sync.add_depth(depth)
            pair = sync.pop(time.monotonic())
            box = Detection(
                (cam.width * 0.3, cam.height * 0.3, cam.width * 0.7, cam.height * 0.7),
                "diagnostic_roi_not_object_label",
                1.0,
            )
            a = (
                associate(pair, box, cal, utc=UTC_TEST, allow_approximate_recorded=True)
                if pair
                else None
            )
            r = fusion.process(pair, (box,), now_host_s=time.monotonic(), utc=UTC_TEST)
            z = depth.meters()
            finite = z[np.isfinite(z)]
            rows.append(
                {
                    "frame": i,
                    "origin": "recorded",
                    "rgb_s": entry["timestamp_s"],
                    "depth_s": entry["depth_timestamp_s"],
                    "pair_quality": pair.quality if pair else "unavailable",
                    "absolute_delta_s": abs(pair.delta_s) if pair else None,
                    "valid_fraction": float(np.isfinite(z).mean()),
                    "frame_median_axial_m": float(np.median(finite)) if len(finite) else None,
                    "roi_axial_m": a.axial_m if a else None,
                    "roi_metric_usable": a.metric_usable if a else False,
                    "reasons": ";".join(a.reasons) if a else "unpaired",
                    "metric_hazard_candidates": len(r.evidence.candidates),
                    "physical_guidance": r.physical_guidance,
                }
            )
    finally:
        source.stop()
    write_csv(output / "recorded_diagnostics.csv", rows)
    if any(r["metric_hazard_candidates"] or r["physical_guidance"] for r in rows):
        raise RuntimeError("unqualified real recording promoted to guidance")
    return {
        "frames": len(rows),
        "pairing": sync.snapshot(),
        "manifest_sha256": hashlib.sha256(Path(manifest).read_bytes()).hexdigest(),
        "metric_hazard_candidates": sum(r["metric_hazard_candidates"] for r in rows),
        "hazard_labels": None,
        "distance_accuracy": None,
        "limitation": (
            "one development recording, approximate publisher intrinsics; not hardware accuracy"
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--recording", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    thresholds_path = Path("configs/phase11/calibration_thresholds.json")
    limits = CalibrationThresholds(**json.loads(thresholds_path.read_text()))
    source_sha = freeze_package(args.output)
    report = {
        "schema": 1,
        "source_sha256": source_sha,
        "thresholds_sha256": hashlib.sha256(thresholds_path.read_bytes()).hexdigest(),
        "synthetic": synthetic(args.output, limits),
        "recorded": recorded(args.output, args.recording) if args.recording else "NOT_RUN",
        "hardware_gates": {
            k: "NOT VERIFIED"
            for k in (
                "live_depth",
                "units",
                "accuracy",
                "repeatability",
                "invalid_pixels",
                "alignment",
                "sustained_stream",
                "sensor_latency",
            )
        },
        "physical_guidance": False,
    }
    save(args.output / "summary.json", report)
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
