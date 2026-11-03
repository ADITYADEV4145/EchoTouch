"""Portable event replay; annotations are loaded independently of runtime input."""

import json
from collections.abc import Iterator
from pathlib import Path

from echotouch.research.events import Snapshot, Track


def read_events(path: Path) -> Iterator[Snapshot]:
    previous = -1.0
    with path.open() as stream:
        for line in stream:
            raw = json.loads(line)
            if raw.pop("schema_version") != 1:
                raise ValueError("unsupported event schema")
            tracks = []
            for item in raw.pop("tracks"):
                item["position_m"] = tuple(item["position_m"])
                if item.get("velocity_m_s") is not None:
                    item["velocity_m_s"] = tuple(item["velocity_m_s"])
                tracks.append(Track(**item))
            snapshot = Snapshot(tracks=tuple(tracks), **raw)
            if snapshot.timestamp_s <= previous:
                raise ValueError("timestamps must strictly increase")
            previous = snapshot.timestamp_s
            yield snapshot
