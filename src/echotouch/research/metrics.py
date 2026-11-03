"""Event-level association and timing; frames are never statistical subjects."""

import math
from dataclasses import dataclass
from itertools import pairwise

from echotouch.research.events import Cue
from echotouch.research.scenarios import Hazard


@dataclass(frozen=True)
class Metrics:
    hazards: int
    detected: int
    missed: int
    deadline_misses: int
    cues: int
    true_cues: int
    false_cues: int
    redundant_cues: int
    precision: float | None
    recall: float | None
    alerts_per_min: float
    mean_latency_s: float | None
    motor_duty: float


def matches(cue: Cue, hazard: Hazard) -> bool:
    if hazard.track_id not in cue.track_ids or not hazard.start_s <= cue.timestamp_s < hazard.end_s:
        return False
    directions = [s for t, s in hazard.directions if t <= cue.timestamp_s]
    # Manual metric fixtures may omit direction labels; generated study labels never do.
    return not hazard.directions or (bool(directions) and cue.sector == directions[-1])


def evaluate(cues: tuple[Cue, ...], hazards: tuple[Hazard, ...], duration_s: float) -> Metrics:
    """Cues match active labels by track ID; first cue per hazard establishes detection.

    Additional cues within one second for any previously matched hazard are redundant.
    A combined cue can communicate several hazards but counts as one physical cue.
    Full identity association is a synthetic oracle; real evaluation needs association QA.
    """
    if not math.isfinite(duration_s) or duration_s <= 0:
        raise ValueError("duration must be positive finite")
    ids = [h.hazard_id for h in hazards]
    if len(ids) != len(set(ids)) or any(h.end_s > duration_s for h in hazards):
        raise ValueError("hazard IDs must be unique and intervals within observation")
    for key in {h.track_id for h in hazards}:
        intervals_for_track = sorted((h.start_s, h.end_s) for h in hazards if h.track_id == key)
        if any(b[0] < a[1] for a, b in pairwise(intervals_for_track)):
            raise ValueError("overlapping hazard episodes for the same actor")
    first, previous = {}, {}
    true_count, false_count, redundant = 0, 0, 0
    intervals = {sector: [] for sector in range(4)}
    for cue in sorted(cues, key=lambda c: (c.timestamp_s, c.sector)):
        if not 0 <= cue.timestamp_s < duration_s or not 0 <= cue.sector < 4:
            raise ValueError("cue outside observed interval/sectors")
        matched = [h for h in hazards if matches(cue, h)]
        if matched:
            true_count += 1
            redundant += int(
                all(h.hazard_id in previous for h in matched)
                and any(
                    h.hazard_id in previous and cue.timestamp_s - previous[h.hazard_id] < 1.0
                    for h in matched
                )
            )
            for hazard in matched:
                first.setdefault(hazard.hazard_id, cue.timestamp_s)
                previous[hazard.hazard_id] = cue.timestamp_s
        else:
            false_count += 1
        intervals[cue.sector].append(
            (cue.timestamp_s, min(duration_s, cue.timestamp_s + cue.duration_s))
        )
    active_time = 0.0
    for rows in intervals.values():
        end = -math.inf
        for start, stop in rows:
            active_time += max(0.0, stop - max(start, end))
            end = max(end, stop)
    latency = [first[h.hazard_id] - h.start_s for h in hazards if h.hazard_id in first]
    deadline_misses = sum(
        h.hazard_id not in first or first[h.hazard_id] > h.deadline_s + 1e-9 for h in hazards
    )
    count = len(cues)
    return Metrics(
        len(hazards),
        len(first),
        len(hazards) - len(first),
        deadline_misses,
        count,
        true_count,
        false_count,
        redundant,
        true_count / count if count else None,
        len(first) / len(hazards) if hazards else None,
        count * 60 / duration_s,
        sum(latency) / len(latency) if latency else None,
        active_time / (4 * duration_s),
    )
