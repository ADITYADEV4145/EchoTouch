"""Frozen noisy measurements only. No latent labels enter the coordinator."""

import json
from dataclasses import asdict
from itertools import islice
from pathlib import Path

from echotouch.jsonio import loads
from echotouch.research.events import Track
from echotouch.research.intelligence import Candidate, EvidenceFrame
from echotouch.research.scenarios import generate


def decode(value):
    value = dict(value)
    candidates = []
    for raw in value.pop("candidates"):
        item = dict(raw)
        if item.get("track") is not None:
            item["track"] = Track(**item["track"])
        item["inconsistencies"] = tuple(item.get("inconsistencies", ()))
        candidates.append(Candidate(**item))
    return EvidenceFrame(**value, candidates=tuple(candidates))


def metric_inputs(config):
    if config.input.kind == "synthetic":
        for i, snapshot in enumerate(
            generate(config.input.scenario, config.input.seed, "development").snapshots
        ):
            yield EvidenceFrame.synthetic(snapshot, str(i))
    else:
        path = Path(config.input.path)
        if path.stat().st_size > 67108864:
            raise ValueError("input file size limit")
        with path.open("rb") as stream:
            for i, line in enumerate(
                islice(iter(lambda: stream.readline(262145), b""), config.max_frames)
            ):
                if i >= config.max_frames:
                    break
                if len(line) > 262144:
                    raise ValueError("input event too large")
                frame = decode(loads(line))
                if (
                    frame.geometry not in ("synthetic_metric", "unavailable")
                    or frame.source != "synthetic"
                ):
                    raise PermissionError(
                        "metric replay requires synthetic inputs; real calibration is unqualified"
                    )
                yield frame


def encode(frame):
    return json.dumps(asdict(frame), sort_keys=True, allow_nan=False) + "\n"
