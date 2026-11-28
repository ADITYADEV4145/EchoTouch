"""Manual independent annotation and hash-bound review; no model-label generation."""

import argparse
import math
from dataclasses import dataclass
from pathlib import Path

from echotouch.jsonio import read_json
from phase12.common import save, sha


def required_text(value):
    return isinstance(value, str) and 0 < len(value) <= 2000


def valid_hash(value):
    return isinstance(value, str) and len(value) == 64 and set(value) <= set("0123456789abcdef")


@dataclass(frozen=True)
class Label:
    label_id: str
    object_id: str
    category: str
    first_frame: int
    last_frame: int  # inclusive
    onset_s: float
    resolution_s: float
    hazard: bool
    observable_s: float | None = None
    deadline_s: float | None = None
    sector: int | None = None
    distance_m: float | None = None
    distance_reference: str | None = None
    distance_error_m: float | None = None
    occlusion: str = "unknown"
    camera_motion: str = "unknown"
    sensor_quality: str = "unknown"
    provenance: str = ""

    def validate(self, times, duration):
        if (
            not all(
                required_text(v)
                for v in (self.label_id, self.object_id, self.category, self.provenance)
            )
            or type(self.hazard) is not bool
            or any(type(v) is not int for v in (self.first_frame, self.last_frame))
            or not 0 <= self.first_frame <= self.last_frame < len(times)
            or not all(math.isfinite(v) for v in (self.onset_s, self.resolution_s))
            or not 0 <= self.onset_s < self.resolution_s <= duration
            or not self.onset_s <= times[self.first_frame] < self.resolution_s
            or not self.onset_s <= times[self.last_frame] < self.resolution_s
            or self.occlusion not in ("none", "partial", "full", "unknown")
            or self.camera_motion not in ("stationary_verified", "moving", "unknown")
            or self.sensor_quality not in ("good", "poor", "dropout", "unknown")
        ):
            raise ValueError("invalid label interval/provenance/quality")
        if self.hazard:
            if (
                self.observable_s is None
                or self.deadline_s is None
                or not all(math.isfinite(v) for v in (self.observable_s, self.deadline_s))
                or not self.onset_s <= self.observable_s <= self.deadline_s < self.resolution_s
            ):
                raise ValueError(
                    "hazard needs independently annotated observable time and deadline"
                )
        elif self.observable_s is not None or self.deadline_s is not None:
            raise ValueError("nonhazard cannot declare hazard timing")
        if self.sector is not None and (type(self.sector) is not int or not 0 <= self.sector < 4):
            raise ValueError("invalid direction")
        if self.distance_m is not None:
            if (
                not math.isfinite(self.distance_m)
                or self.distance_m <= 0
                or not required_text(self.distance_reference)
                or self.distance_error_m is None
                or not math.isfinite(self.distance_error_m)
                or self.distance_error_m < 0
            ):
                raise ValueError("distance needs independent reference and error bound")
        elif self.distance_reference is not None or self.distance_error_m is not None:
            raise ValueError("distance reference without distance")


def validate(data):
    expected = {
        "schema",
        "recording_id",
        "recording_sha256",
        "session_id",
        "split",
        "annotator",
        "label_origin",
        "provenance",
        "frame_times_s",
        "duration_s",
        "coverage",
        "labels",
    }
    if set(data) != expected or data["schema"] != 1:
        raise ValueError("annotation schema1 exact fields required")
    if (
        not all(
            required_text(data[k])
            for k in ("recording_id", "session_id", "annotator", "provenance")
        )
        or not valid_hash(data["recording_sha256"])
        or data["label_origin"] != "manual_independent"
        or data["split"] not in ("development", "validation", "heldout")
        or data["coverage"] not in ("unlabeled", "partial", "complete")
    ):
        raise ValueError("independent annotation/source/split required")
    times = data["frame_times_s"]
    duration = data["duration_s"]
    if (
        not isinstance(times, list)
        or not 1 <= len(times) <= 12000
        or not all(type(t) in (int, float) and math.isfinite(t) and t >= 0 for t in times)
        or any(b <= a for a, b in zip(times, times[1:], strict=False))
        or not math.isfinite(duration)
        or duration <= times[-1]
    ):
        raise ValueError("invalid frame catalog")
    if not isinstance(data["labels"], list) or len(data["labels"]) > 12000:
        raise ValueError("annotation capacity exceeded")
    labels = [Label(**row) for row in data["labels"]]
    for label in labels:
        label.validate(times, duration)
    if len({label.label_id for label in labels}) != len(labels):
        raise ValueError("duplicate label identity")
    for object_id in {label.object_id for label in labels}:
        episodes = sorted(
            (label.onset_s, label.resolution_s) for label in labels if label.object_id == object_id
        )
        if any(b[0] < a[1] for a, b in zip(episodes, episodes[1:], strict=False)):
            raise ValueError("overlapping episodes require explicit adjudication")
    return labels


def reviewed(path, reviews, *, for_evaluation=False):
    data = read_json(path)
    labels = validate(data)
    digest = sha(path)
    reviewers = set()
    accepted = 0
    for review_path in reviews:
        r = read_json(review_path)
        if (
            set(r) != {"schema", "annotation_sha256", "reviewer", "decision", "rationale"}
            or r["schema"] != 1
            or r["annotation_sha256"] != digest
            or not required_text(r["reviewer"])
            or r["reviewer"] == data["annotator"]
            or r["reviewer"] in reviewers
            or not required_text(r["rationale"])
            or r["decision"] not in ("accept", "disagree")
        ):
            raise ValueError("invalid independent hash-bound review")
        reviewers.add(r["reviewer"])
        if r["decision"] == "disagree":
            raise ValueError("unresolved disagreement; revise and obtain fresh reviews")
        accepted += 1
    if for_evaluation and (data["coverage"] != "complete" or accepted < 2):
        raise ValueError("complete coverage and two independent accepting reviews required")
    return data, labels


def split_check(documents):
    sessions = {}
    recordings = {}
    for d in documents:
        validate(d)
        for mapping, key in ((sessions, d["session_id"]), (recordings, d["recording_sha256"])):
            if key in mapping and mapping[key] != d["split"]:
                raise ValueError("recording/session split leakage")
            mapping[key] = d["split"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init")
    init.add_argument(
        "--catalog",
        type=Path,
        required=True,
        help="JSON recording_id,recording_sha256,session_id,split,frame_times_s,duration_s",
    )
    init.add_argument("--annotator", required=True)
    init.add_argument("--output", type=Path, required=True)
    check = sub.add_parser("validate")
    check.add_argument("--annotations", type=Path, required=True)
    check.add_argument("--reviews", type=Path, nargs="*", default=[])
    check.add_argument("--for-evaluation", action="store_true")
    review = sub.add_parser("review")
    review.add_argument("--annotations", type=Path, required=True)
    review.add_argument("--reviewer", required=True)
    review.add_argument("--decision", choices=("accept", "disagree"), required=True)
    review.add_argument("--rationale", required=True)
    review.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if a.command == "validate":
        _, labels = reviewed(a.annotations, a.reviews, for_evaluation=a.for_evaluation)
        print(f"Valid contract: {len(labels)} labels; declarations are not external attestation")
        return
    if a.output.exists():
        raise FileExistsError(a.output)
    if a.command == "init":
        d = {
            **read_json(a.catalog),
            "schema": 1,
            "annotator": a.annotator,
            "label_origin": "manual_independent",
            "provenance": "Manual annotation required",
            "coverage": "unlabeled",
            "labels": [],
        }
        validate(d)
    else:
        reviewed(a.annotations, [])
        d = {
            "schema": 1,
            "annotation_sha256": sha(a.annotations),
            "reviewer": a.reviewer,
            "decision": a.decision,
            "rationale": a.rationale,
        }
        if a.reviewer == read_json(a.annotations)["annotator"]:
            raise ValueError("annotator cannot self-review")
    save(a.output, d)


if __name__ == "__main__":
    main()
