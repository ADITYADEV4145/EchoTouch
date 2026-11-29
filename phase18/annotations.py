"""Independent annotation facts and review, extending Phase12 interval contracts."""

import argparse
import json
from pathlib import Path

from echotouch.jsonio import read_json
from echotouch.runtime.config import reference_sha
from phase12.annotations import required_text, valid_hash, validate
from phase12.common import save


def validate_pack(pack, *, for_evaluation=False):
    if (
        set(pack) != {"schema", "annotations", "facts", "model_evidence_used_as_truth"}
        or pack["schema"] != 1
    ):
        raise ValueError("exact annotation pack schema1 required")
    if pack["model_evidence_used_as_truth"] is not False:
        raise ValueError("model inference cannot supply independent truth")
    labels = validate(pack["annotations"])
    facts = pack["facts"]
    if not isinstance(facts, list) or len(facts) != len(labels):
        raise ValueError("one fact record per label required")
    if (
        len({r["label_id"] for r in facts}) != len(facts)
        or len({r["unit_id"] for r in facts}) != len(facts)
        or {r["label_id"] for r in facts} != {label.label_id for label in labels}
    ):
        raise ValueError("unique preassigned units and label linkage required")
    lookup = {label.label_id: label for label in labels}
    for r in facts:
        if set(r) != {
            "unit_id",
            "label_id",
            "visible_object",
            "physical_obstacle",
            "truth_authority",
            "independent_reference",
            "scene_difficulty",
            "obstacle_motion",
            "measurement_available",
            "hazard_certainty",
        }:
            raise ValueError("exact fact fields required")
        label = lookup[r["label_id"]]
        if (
            not required_text(r["unit_id"])
            or any(
                v is not None and type(v) is not bool
                for v in (r["visible_object"], r["physical_obstacle"], r["measurement_available"])
            )
            or r["truth_authority"] not in ("human_annotation", "instrumented_reference")
            or r["scene_difficulty"] not in ("simple", "cluttered", "difficult", "unknown")
            or r["obstacle_motion"]
            not in ("stationary", "approaching", "crossing", "other", "unknown")
            or r["hazard_certainty"] not in ("agreed", "disputed", "unknown")
            or (label.hazard and r["physical_obstacle"] is not True)
        ):
            raise ValueError("invalid independent object/obstacle/hazard facts")
        ref = r["independent_reference"]
        if r["truth_authority"] == "instrumented_reference":
            if (
                not isinstance(ref, dict)
                or set(ref) != {"instrument_id", "evidence_sha256", "uncertainty_m"}
                or not required_text(ref["instrument_id"])
                or not valid_hash(ref["evidence_sha256"])
                or type(ref["uncertainty_m"]) not in (int, float)
                or not 0 <= ref["uncertainty_m"] < float("inf")
            ):
                raise ValueError("traceable independent instrument reference required")
        elif ref is not None:
            raise ValueError("instrument references need instrument authority")
        if label.distance_m is not None and (r["measurement_available"] is not True or ref is None):
            raise ValueError("distance requires independent instrument measurement")
        if for_evaluation and (r["hazard_certainty"] != "agreed" or label.sector is None):
            raise ValueError(
                "ambiguous direction/hazard must be excluded and adjudicated before scoring"
            )
    if for_evaluation and pack["annotations"]["coverage"] != "complete":
        raise ValueError("complete independent coverage required")
    return labels


def reviewed(path, reviews):
    reference_sha(path)
    pack = read_json(path)
    labels = validate_pack(pack, for_evaluation=True)
    digest = reference_sha(path)
    people = set()
    for p in reviews:
        reference_sha(p)
        r = read_json(p)
        if (
            set(r) != {"schema", "annotation_sha256", "reviewer", "decision", "rationale"}
            or r["schema"] != 1
            or r["annotation_sha256"] != digest
            or not required_text(r["reviewer"])
            or not required_text(r["rationale"])
            or r["reviewer"] == pack["annotations"]["annotator"]
            or r["reviewer"] in people
            or r["decision"] != "accept"
        ):
            raise ValueError(
                "independent accepting hash-bound pack review required; disagreement unresolved"
            )
        people.add(r["reviewer"])
    if len(people) < 2:
        raise ValueError("two independent reviews required")
    return pack, labels


def binary_agreement(a, b):
    pairs = [(x, y) for x, y in zip(a, b, strict=True) if type(x) is bool and type(y) is bool]
    if not pairs:
        return {"n": 0, "agreement": None, "kappa": None}
    n = len(pairs)
    observed = sum(x == y for x, y in pairs) / n
    pa = sum(x for x, y in pairs) / n
    pb = sum(y for x, y in pairs) / n
    expected = pa * pb + (1 - pa) * (1 - pb)
    return {
        "n": n,
        "agreement": observed,
        "kappa": (observed - expected) / (1 - expected) if expected < 1 else None,
    }


def agreement(first, second):
    la = validate_pack(first)
    lb = validate_pack(second)
    a = first["annotations"]
    b = second["annotations"]
    if (
        a["annotator"] == b["annotator"]
        or a["recording_sha256"] != b["recording_sha256"]
        or a["frame_times_s"] != b["frame_times_s"]
    ):
        raise ValueError("distinct annotators of the identical catalog required")
    aa = {
        r["unit_id"]: (r, next(label for label in la if label.label_id == r["label_id"]))
        for r in first["facts"]
    }
    bb = {
        r["unit_id"]: (r, next(label for label in lb if label.label_id == r["label_id"]))
        for r in second["facts"]
    }
    units = sorted(set(aa) & set(bb))
    if any(aa[u][1].object_id != bb[u][1].object_id for u in units):
        raise ValueError("unit/object association requires adjudication")
    deltas = [
        abs(aa[u][1].onset_s - bb[u][1].onset_s)
        for u in units
        if aa[u][1].hazard and bb[u][1].hazard
    ]
    return {
        "matched_units": len(units),
        "unmatched_units": len(set(aa) ^ set(bb)),
        "hazard": binary_agreement(
            [aa[u][1].hazard for u in units], [bb[u][1].hazard for u in units]
        ),
        "obstacle": binary_agreement(
            [aa[u][0]["physical_obstacle"] for u in units],
            [bb[u][0]["physical_obstacle"] for u in units],
        ),
        "mean_onset_absolute_difference_s": sum(deltas) / len(deltas) if deltas else None,
        "ground_truth_validated": False,
        "scope": "paired fixed units, not independent frames or proof of truth",
    }


def validate_split_records(records):
    ids = set()
    groups = {}
    sources = {}
    for r in records:
        if (
            not required_text(r.get("id"))
            or r["id"] in ids
            or not valid_hash(r.get("source_sha256"))
            or r.get("split") not in ("development", "validation", "heldout")
            or not isinstance(r.get("groups"), list)
            or not r["groups"]
            or not all(required_text(g) for g in r["groups"])
        ):
            raise ValueError("record identity/hash/split/group required")
        ids.add(r["id"])
        for mapping, keys in ((groups, r["groups"]), (sources, [r["source_sha256"]])):
            for key in keys:
                if key in mapping and mapping[key] != r["split"]:
                    raise ValueError("group/source split leakage")
                mapping[key] = r["split"]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("init", "validate", "agreement", "review"))
    p.add_argument("--input", type=Path, required=True)
    p.add_argument("--second", type=Path)
    p.add_argument("--reviews", type=Path, nargs="*", default=[])
    p.add_argument("--for-evaluation", action="store_true")
    p.add_argument("--reviewer")
    p.add_argument("--decision", choices=("accept", "disagree"))
    p.add_argument("--rationale")
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    reference_sha(a.input)
    data = read_json(a.input)
    if a.command == "init":
        validate(data)
        if data["labels"] or data["coverage"] != "unlabeled":
            p.error("init requires empty manual annotation template")
        result = {
            "schema": 1,
            "annotations": data,
            "facts": [],
            "model_evidence_used_as_truth": False,
        }
    elif a.command == "agreement":
        if not a.second:
            p.error("--second required")
        reference_sha(a.second)
        result = agreement(data, read_json(a.second))
    elif a.command == "review":
        validate_pack(data)
        if (
            not required_text(a.reviewer)
            or a.reviewer == data["annotations"]["annotator"]
            or not a.decision
            or not required_text(a.rationale)
        ):
            p.error("independent named review/rationale required")
        result = {
            "schema": 1,
            "annotation_sha256": reference_sha(a.input),
            "reviewer": a.reviewer,
            "decision": a.decision,
            "rationale": a.rationale,
        }
    else:
        if a.for_evaluation:
            reviewed(a.input, a.reviews)
        else:
            validate_pack(data)
        result = {
            "status": "PASS",
            "evaluation_authorized": a.for_evaluation,
            "scope": "declarations/contract only; not authenticated human judgment",
        }
    if a.output:
        if a.output.exists():
            raise FileExistsError(a.output)
        save(a.output, result)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
