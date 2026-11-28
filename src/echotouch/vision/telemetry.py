"""Read-only Linux thermal telemetry; labels are reported, never interpreted as safety."""

from pathlib import Path


def thermal_snapshot(root=Path("/sys/class/thermal")):
    result = {}
    for zone in root.glob("thermal_zone*"):
        try:
            value = int((zone / "temp").read_text()) / 1000
            result[zone.name] = {"type": (zone / "type").read_text().strip(), "celsius": value}
        except (OSError, ValueError):
            continue
    return result
