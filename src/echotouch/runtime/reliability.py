"""Read-only Linux diagnostics; thresholds are reviewed mappings, never qualification."""

import math
import time
from dataclasses import dataclass, field, replace
from pathlib import Path

from echotouch.jsonio import read_json


def numeric(value):
    return type(value) in (int, float) and math.isfinite(value)


@dataclass(frozen=True)
class HealthProfile:
    schema: int = 1
    thermal_limits_c: dict = field(default_factory=dict)
    power_sensor: str | None = None
    voltage_range_v: tuple | None = None
    min_available_mb: float | None = None
    interval_s: float = 1.0
    rationale: str = "Unqualified observational profile; no physical acceptance"

    def __post_init__(self):
        if type(self.schema) is not int or self.schema != 1:
            raise ValueError("health profile schema1 required")
        if not numeric(self.interval_s) or not 0.5 <= self.interval_s <= 5:
            raise ValueError("health sampling interval .5..5s")
        if (
            not isinstance(self.thermal_limits_c, dict)
            or len(self.thermal_limits_c) > 16
            or any(
                not isinstance(k, str)
                or not k
                or len(k) > 128
                or not numeric(v)
                or not -40 <= v <= 150
                for k, v in self.thermal_limits_c.items()
            )
        ):
            raise ValueError("exact labeled thermal limits required")
        if self.min_available_mb is not None and (
            not numeric(self.min_available_mb) or self.min_available_mb < 0
        ):
            raise ValueError("invalid available memory limit")
        if (self.power_sensor is None) != (self.voltage_range_v is None):
            raise ValueError("voltage range requires an exact sensor")
        if self.power_sensor is not None:
            r = self.voltage_range_v
            if (
                not isinstance(self.power_sensor, str)
                or not self.power_sensor
                or len(self.power_sensor) > 128
                or not isinstance(r, (list, tuple))
                or len(r) != 2
                or not all(numeric(v) for v in r)
                or not 0 < r[0] < r[1] <= 60
            ):
                raise ValueError("invalid exact voltage mapping")

    @classmethod
    def load(cls, path):
        from echotouch.runtime.config import reference_sha

        reference_sha(path)
        return cls(**read_json(path))


class LinuxHealth:
    """No commands/I2C scanning/writes. At most64 entries per sysfs family,8KiB per file."""

    def __init__(self, root=Path("/")):
        self.root = Path(root)
        self.previous_cpu = None
        self.errors = []

    def text(self, path):
        try:
            with path.open("r") as stream:
                value = stream.read(8193)
            if len(value) > 8192:
                raise ValueError("bounded read")
            return value.strip()
        except (OSError, ValueError, UnicodeError):
            if len(self.errors) < 32:
                self.errors.append(str(path.relative_to(self.root)))
            return None

    def number(self, path, factor=1):
        try:
            value = float(self.text(path)) * factor
            return value if math.isfinite(value) else None
        except (TypeError, ValueError):
            return None

    def entries(self, path, pattern):
        from itertools import islice

        return list(islice((self.root / path).glob(pattern), 64))

    def sample(self):
        self.errors = []
        row = {
            "schema": "echotouch.system_health.v1",
            "monotonic_s": time.monotonic(),
            "clock_domain": "host_monotonic",
            "scope": "read-only host; no mount or physical qualification",
            "cpu_busy_percent": None,
            "memory_available_mb": None,
            "process_rss_mb": None,
            "rss_scope": "coordinator process only; isolated detector/writer excluded",
            "thermal": {},
            "power": {},
            "cpu_frequency_mhz": {},
            "cooling_state": {},
            "throttling_verified": None,
            "ambient_c": None,
            "battery_remaining_percent": None,
        }
        stat = self.text(self.root / "proc/stat")
        try:
            fields = stat.splitlines()[0].split()
            if fields[0] != "cpu" or len(fields) < 5:
                raise ValueError("cpu")
            values = [int(x) for x in fields[1:9]]
            total = sum(values)
            idle = values[3] + (values[4] if len(values) > 4 else 0)
            if self.previous_cpu:
                dt = total - self.previous_cpu[0]
                di = idle - self.previous_cpu[1]
                if dt > 0 and 0 <= di <= dt:
                    row["cpu_busy_percent"] = 100 * (dt - di) / dt
            self.previous_cpu = (total, idle)
        except (AttributeError, ValueError, IndexError):
            self.previous_cpu = None
        for path, key, field_name in [
            ("proc/meminfo", "memory_available_mb", "MemAvailable:"),
            ("proc/self/status", "process_rss_mb", "VmRSS:"),
        ]:
            content = self.text(self.root / path)
            for line in (content or "").splitlines():
                parts = line.split()
                if len(parts) == 3 and parts[0] == field_name and parts[2] == "kB":
                    try:
                        value = float(parts[1]) / 1024
                        if math.isfinite(value) and value >= 0:
                            row[key] = value
                    except ValueError:
                        pass
        for zone in self.entries("sys/class/thermal", "thermal_zone*"):
            label = self.text(zone / "type")
            value = self.number(zone / "temp", 0.001)
            if label and value is not None and -40 <= value <= 200:
                row["thermal"][zone.name + ":" + label[:80]] = value
        for dev in self.entries("sys/class/hwmon", "hwmon*"):
            label = self.text(dev / "name")
            if label == "ina232":
                row["power"][dev.name + ":" + label] = {
                    "watts": self.number(dev / "power1_input", 1e-6),
                    "volts": self.number(dev / "in1_input", 0.001),
                    "amps": self.number(dev / "curr1_input", 0.001),
                    "scope": "driver-reported board input; mapping/topology must be verified",
                }
        for dev in self.entries("sys/devices/system/cpu/cpufreq", "policy*"):
            row["cpu_frequency_mhz"][dev.name] = self.number(dev / "scaling_cur_freq", 0.001)
        for dev in self.entries("sys/class/thermal", "cooling_device*"):
            row["cooling_state"][dev.name] = {
                "type": self.text(dev / "type"),
                "state": self.number(dev / "cur_state"),
            }
        row["read_errors"] = self.errors.copy()
        return row


def assess(row, profile):
    missing = []
    critical = []
    resource = []
    for name, limit in profile.thermal_limits_c.items():
        value = row["thermal"].get(name)
        if not numeric(value):
            missing.append("temperature:" + name)
        elif value >= limit:
            critical.append("thermal_limit")
    if profile.power_sensor:
        value = row["power"].get(profile.power_sensor, {}).get("volts")
        if not numeric(value):
            missing.append("voltage:" + profile.power_sensor)
        elif not profile.voltage_range_v[0] <= value <= profile.voltage_range_v[1]:
            critical.append("voltage_limit")
    if profile.min_available_mb is not None:
        value = row["memory_available_mb"]
        if not numeric(value):
            missing.append("memory_available")
        elif value < profile.min_available_mb:
            resource.append("memory_pressure")
    configured = bool(
        profile.thermal_limits_c or profile.power_sensor or profile.min_available_mb is not None
    )
    return {
        "status": "FAIL"
        if critical or resource
        else "BLOCKED"
        if missing or not configured
        else "PASS",
        "critical": sorted(set(critical)),
        "resource_failures": resource,
        "missing": missing,
        "physical_qualification": False,
        "scope": "configured host threshold checks only; no thresholds means observational BLOCKED",
    }


def apply_health(health, assessment):
    critical = assessment["critical"]
    unavailable = bool(assessment["missing"] or assessment["resource_failures"])
    revoke = bool(critical or unavailable)
    return replace(
        health,
        thermal_warning="thermal_limit" in critical,
        power_warning="voltage_limit" in critical,
        resources=health.resources and not unavailable,
        operator=health.operator and not revoke,
    )
