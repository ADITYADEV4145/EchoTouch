"""Experimental five-pattern language with bounded preference and interruption rules."""

import math
from collections import deque
from dataclasses import dataclass, replace

from echotouch.haptics import HapticSimulator, Pulse
from echotouch.research.scheduling import SchedulerConfig


@dataclass(frozen=True)
class Preferences:
    schema_version: int = 1
    revision: str = "default-v1"
    intensity: float = 0.6
    sensitivity: float = 1.0
    notifications_per_minute: int = 30
    pattern_duration_scale: float = 1.0
    camera_motion_intensity: float = 0.5

    def __post_init__(self) -> None:
        if (
            type(self.schema_version) is not int
            or self.schema_version != 1
            or not isinstance(self.revision, str)
            or not self.revision
        ):
            raise ValueError("versioned preferences required")
        for name, lower, upper in (
            ("intensity", 0.1, 0.8),
            ("sensitivity", 0.8, 1.2),
            ("pattern_duration_scale", 0.5, 1.5),
            ("camera_motion_intensity", 0.1, 0.8),
        ):
            value = getattr(self, name)
            if isinstance(value, bool) or not math.isfinite(value) or not lower <= value <= upper:
                raise ValueError(f"invalid preference: {name}")
        if (
            type(self.notifications_per_minute) is not int
            or not 1 <= self.notifications_per_minute <= 120
        ):
            raise ValueError("notification limit must be 1..120 per minute")

    def scheduler(self) -> SchedulerConfig:
        return SchedulerConfig(
            threshold_m=2 * self.sensitivity,
            enter_score=0.52 / self.sensitivity,
            exit_score=0.38 / self.sensitivity,
        )


# Logical motor locations require future wearer orientation/recognition calibration.
PATTERNS = {
    "left_obstacle": (1, ((0.0, 0.15, (0,)),)),
    "right_obstacle": (1, ((0.0, 0.15, (3,)),)),
    "ahead_obstruction": (2, ((0.0, 0.15, (1, 2)),)),
    "approaching_event": (3, ((0.0, 0.08, (0, 3)), (0.16, 0.08, (0, 3)))),
    "perception_unavailable": (4, ((0.0, 0.08, (0, 1, 2, 3)), (0.16, 0.08, (0, 1, 2, 3)))),
}


class VirtualWrist:
    """Offline virtual clock; no physical/watchdog/communication guarantee."""

    def __init__(self, preferences: Preferences | None = None) -> None:
        self.preferences = preferences or Preferences()
        self.simulator = HapticSimulator()
        self.notifications: deque[float] = deque()
        self.current: str | None = None
        self.end_s = 0.0
        self.now = 0.0

    def notify(self, pattern: str, now: float, *, camera_motion: bool = False) -> str:
        if pattern not in PATTERNS or not math.isfinite(now) or now < self.now:
            raise ValueError("invalid pattern or virtual time")
        self.now = now
        self.simulator.events = [
            p for p in self.simulator.events if p.start_s + p.duration_s > now - 2
        ]
        active = self.current if now < self.end_s else None
        if active == pattern:
            return "duplicate_pattern"
        if active and PATTERNS[pattern][0] <= PATTERNS[active][0]:
            return "active_higher_or_equal_priority"
        while self.notifications and self.notifications[0] <= now - 60:
            self.notifications.popleft()
        if len(self.notifications) >= self.preferences.notifications_per_minute:
            if pattern == "perception_unavailable":
                self._interrupt(now)
            return "notification_budget"
        if active:
            self._interrupt(now)
        intensity = (
            self.preferences.camera_motion_intensity
            if camera_motion
            else self.preferences.intensity
        )
        scale = self.preferences.pattern_duration_scale
        for offset, duration, motors in PATTERNS[pattern][1]:
            for motor in motors:
                self.simulator.send(Pulse(motor, now + offset * scale, duration * scale, intensity))
        self.end_s = now + max((o + d) * scale for o, d, _ in PATTERNS[pattern][1])
        self.current = pattern
        self.notifications.append(now)
        return "emitted"

    def _interrupt(self, now: float) -> None:
        shortened = []
        for pulse in self.simulator.events:
            if pulse.start_s < now:
                duration = min(pulse.duration_s, now - pulse.start_s)
                if duration > 0:
                    shortened.append(replace(pulse, duration_s=duration))
        self.simulator.events = shortened
        self.current = None
        self.end_s = now

    def state_at(self, now: float) -> tuple[float, ...]:
        return self.simulator.state_at(now)

    def cancel(self, now: float) -> None:
        if not math.isfinite(now) or now < self.now:
            raise ValueError("cancellation time must be monotonic")
        self.now = now
        self._interrupt(now)


def obstacle_pattern(sector: int, approaching: bool = False) -> str:
    if type(sector) is not int or sector not in range(4):
        raise ValueError("sector must be 0..3")
    if approaching:
        return "approaching_event"
    return {
        0: "left_obstacle",
        1: "ahead_obstruction",
        2: "ahead_obstruction",
        3: "right_obstacle",
    }[sector]


def dispatch(
    wrist: VirtualWrist,
    cues: tuple,
    now: float,
    *,
    health_unknown: bool = False,
    approaching_ids: frozenset = frozenset(),
    camera_motion: bool = False,
) -> list[dict]:
    """One pattern per tick; never credit instantaneously preempted cues."""
    from dataclasses import asdict

    def pattern(cue):
        return obstacle_pattern(cue.sector, bool(set(cue.track_ids) & approaching_ids))

    ordered = sorted(cues, key=lambda c: (-c.urgency, -PATTERNS[pattern(c)][0], -c.score, c.sector))
    transport = []
    if health_unknown:
        transport.append(
            {
                "pattern": "perception_unavailable",
                "reason": wrist.notify("perception_unavailable", now, camera_motion=camera_motion),
            }
        )
    for index, cue in enumerate(ordered):
        name = pattern(cue)
        outcome = (
            wrist.notify(name, now, camera_motion=camera_motion)
            if index == 0 and not health_unknown
            else "same_tick_arbitration"
        )
        transport.append({"pattern": name, "reason": outcome, "cue": asdict(cue)})
    return transport
