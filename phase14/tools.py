"""Offline capture/fit/report tools. Never installs a live qualification profile."""

import argparse
import csv
from dataclasses import asdict
from pathlib import Path

import numpy as np

from echotouch.jsonio import read_json
from echotouch.metrology.analysis import drift_report, range_report
from echotouch.metrology.profile import Profile, Transform, digest, fit_fixture, validate_bundle
from echotouch.metrology.timing import fit_clock
from echotouch.rgbd.calibration import (
    Calibration,
    checkerboard_candidate,
    checkerboard_corners,
    stereo_candidate,
)
from phase12.common import save, sha


def capture_corners(manifest):
    import cv2

    if (
        manifest["schema"] != 1
        or manifest["kind"] not in ("rgb", "depth_intensity")
        or not 1 <= len(manifest["images"]) <= 500
        or len(manifest["board_inner_corners"]) != 2
        or any(type(v) is not int or not 3 <= v <= 30 for v in manifest["board_inner_corners"])
        or not 0 < manifest["square_size_m"] < 1
        or not manifest["square_size_reference"]
    ):
        raise ValueError("measured board and RGB/depth intensity images required")
    output, seen, sessions = [], set(), {}
    cols, rows = manifest["board_inner_corners"]
    obj = np.zeros((rows * cols, 3), float)
    obj[:, :2] = np.mgrid[:cols, :rows].T.reshape(-1, 2) * manifest["square_size_m"]
    for row in manifest["images"]:
        path = Path(row["path"])
        if (
            path.stat().st_size > 32 * 1048576
            or sha(path) != row["sha256"]
            or row["sha256"] in seen
            or row["split"] not in ("fit", "held_out")
            or not row["session_id"]
            or (row["session_id"] in sessions and sessions[row["session_id"]] != row["split"])
        ):
            raise ValueError("image hash/size/split/session invalid")
        seen.add(row["sha256"])
        sessions[row["session_id"]] = row["split"]
        # Decode bounded dimensions before allocating raster (Pillow header check).
        from PIL import Image

        with Image.open(path) as header:
            if header.width * header.height > 4194304:
                raise ValueError("calibration image allocation limit")
        image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if image is None:
            raise ValueError("undecodable calibration image")
        found = checkerboard_corners(image, cols, rows, manifest["square_size_m"])
        points = found[1] if found is not None else None
        output.append(
            {
                "session_id": row["session_id"],
                "split": row["split"],
                "image_sha256": row["sha256"],
                "pair_id": row.get("pair_id"),
                "image_size": list(image.shape[::-1]),
                "image_points_px": points.tolist() if points is not None else None,
                "object_points_m": obj.tolist(),
                "status": "found" if points is not None else "not_found",
            }
        )
    return {
        "schema": 1,
        "origin": manifest["origin"],
        "kind": manifest["kind"],
        "square_size_reference": manifest["square_size_reference"],
        "observations": output,
        "hardware_qualified": False,
    }


def fit_captured_intrinsics(capture, provenance):
    """Fit only fit sessions; report pose-fit held-out residuals separately."""
    import cv2

    observations = capture["observations"]
    if not provenance or not observations:
        raise ValueError("captured observations and provenance required")
    ids = [r["image_sha256"] for r in observations]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate calibration image")
    sessions = {}
    for row in observations:
        if row["split"] not in ("fit", "held_out") or (
            row["session_id"] in sessions and sessions[row["session_id"]] != row["split"]
        ):
            raise ValueError("calibration session leakage")
        sessions[row["session_id"]] = row["split"]
    usable = [r for r in observations if r["image_points_px"] is not None]
    fit = [r for r in usable if r["split"] == "fit"]
    if not fit or any(r["image_size"] != fit[0]["image_size"] for r in usable):
        raise ValueError("same calibration resolution and fit views required")
    report = checkerboard_candidate(
        [r["object_points_m"] for r in fit],
        [r["image_points_px"] for r in fit],
        fit[0]["image_size"],
        origin=capture["origin"],
        provenance=provenance,
    )
    held = []
    for row in usable:
        if row["split"] != "held_out":
            continue
        obj, image = (
            np.asarray(row["object_points_m"], float),
            np.asarray(row["image_points_px"], float),
        )
        k, dist = np.asarray(report["camera_matrix"]), np.asarray(report["distortion"])
        ok, rv, tv = cv2.solvePnP(obj, image, k, dist)
        if not ok:
            held.append(
                {"image_sha256": row["image_sha256"], "rms_px": None, "reason": "pose_fit_failed"}
            )
            continue
        projected, _ = cv2.projectPoints(obj, rv, tv, k, dist)
        rms = float(np.sqrt(np.mean(np.sum((projected.reshape(-1, 2) - image) ** 2, axis=1))))
        held.append({"image_sha256": row["image_sha256"], "rms_px": rms, "reason": None})
    report.update(
        held_out_views=held,
        rejected_views=len(observations) - len(usable),
        held_out_scope="Intrinsics fixed; board pose fitted per held-out view; not range accuracy",
        capture_sha256=digest(capture),
    )
    return report


def fit_captured_stereo(depth_capture, rgb_capture, calibration_path, timing, provenance):
    cal = Calibration.load(calibration_path)
    if (
        depth_capture["kind"] != "depth_intensity"
        or rgb_capture["kind"] != "rgb"
        or depth_capture["origin"] != rgb_capture["origin"]
        or depth_capture["origin"] != cal.origin.value
    ):
        raise ValueError("same-origin physical depth intensity and RGB captures required")

    def index(capture):
        records = capture["observations"]
        ids = [r["pair_id"] for r in records]
        if not all(ids) or len(set(ids)) != len(ids):
            raise ValueError("unique explicit stereo pair IDs required")
        return dict(zip(ids, records, strict=True))

    depth, rgb = index(depth_capture), index(rgb_capture)
    times = {r["pair_id"]: r for r in timing}
    if len(times) != len(timing) or set(depth) != set(rgb) or set(depth) != set(times):
        raise ValueError("stereo correspondence/timing mismatch")
    obj, dep, color = [], [], []
    sessions = {}
    rejected = 0
    for pair_id, d in depth.items():
        r, t = rgb[pair_id], times[pair_id]
        if (
            d["split"] != r["split"]
            or d["session_id"] != r["session_id"]
            or d["split"] not in ("fit", "held_out")
            or (d["session_id"] in sessions and sessions[d["session_id"]] != d["split"])
            or d["object_points_m"] != r["object_points_m"]
            or tuple(d["image_size"]) != (cal.depth.camera.width, cal.depth.camera.height)
            or tuple(r["image_size"]) != (cal.rgb.camera.width, cal.rgb.camera.height)
            or t["method"] != "independent_external_events"
            or not t["reference"]
            or not np.isfinite(t["delta_s"])
            or not np.isfinite(t["error_bound_s"])
            or t["error_bound_s"] < 0
            or abs(t["delta_s"]) + t["error_bound_s"] > 0.005
        ):
            raise ValueError("stereo board/domain/split or independent timing invalid")
        sessions[d["session_id"]] = d["split"]
        if d["image_points_px"] is None or r["image_points_px"] is None:
            rejected += 1
            continue
        if d["split"] == "fit":
            obj.append(d["object_points_m"])
            dep.append(d["image_points_px"])
            color.append(r["image_points_px"])
    result = stereo_candidate(
        obj,
        dep,
        color,
        cal.depth,
        cal.rgb,
        origin=cal.origin,
        provenance=provenance,
        timing_evidence=digest(timing),
    )
    result.update(
        rgb_to_depth=asdict(
            Transform(
                "depth_optical", "rgb_optical", result["rotation"], result["translation_m"]
            ).inverse()
        ),
        rejected_pairs=rejected,
        input_capture_sha256=[digest(depth_capture), digest(rgb_capture)],
        intrinsics_geometry_sha256=cal.digest(),
        held_out_alignment="NOT_TESTED_use_phase11_alignment",
    )
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "kind",
        choices=("profile", "corners", "intrinsics", "stereo", "mount", "clock", "range", "drift"),
    )
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--geometry", type=Path)
    p.add_argument("--evidence", type=Path, action="append", default=[])
    a = p.parse_args()
    if a.output.exists():
        raise FileExistsError(a.output)
    d = read_json(a.input)
    if a.kind == "profile":
        report = validate_bundle(
            Profile.load(a.input), Calibration.load(a.geometry) if a.geometry else None, a.evidence
        )
    elif a.kind == "corners":
        report = capture_corners(d)
    elif a.kind == "intrinsics":
        report = fit_captured_intrinsics(**d)
    elif a.kind == "stereo":
        report = fit_captured_stereo(**d)
    elif a.kind == "mount":
        report = fit_fixture(**d)
    elif a.kind == "clock":
        report = {"study": asdict(fit_clock(**d)), "hardware_qualified": False}
    elif a.kind == "drift":
        report = drift_report(**d)
    else:
        report = range_report(**d)
    a.output.mkdir(parents=True, exist_ok=False, mode=0o700)
    report["input_sha256"] = sha(a.input)
    save(a.output / "report.json", report)
    if a.kind == "range" and report["groups"]:
        rows = report["groups"]
        with (a.output / "sessions.csv").open("x", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots()
        for group in rows:
            if group["mae_m"] is not None:
                ax.scatter(group["reference_m"], group["mae_m"], marker="x", color="black")
        ax.set(
            xlabel="Independent reference surface distance (m)",
            ylabel="Session-condition MAE (m)",
            title=f"{report['origin']} observations; available measurements only",
        )
        if report["origin"] == "analytic":
            ax.set(
                xlabel="Analytic surface reference (m)",
                ylabel="Floating-point residual MAE (m)",
                title="Analytic geometry controls (not physical accuracy)",
            )
        fig.tight_layout()
        fig.savefig(a.output / "range_errors.svg")
        fig.savefig(a.output / "range_errors.png", dpi=160)
        plt.close(fig)
    print(f"Wrote {a.output}; live qualification unchanged")


if __name__ == "__main__":
    main()
