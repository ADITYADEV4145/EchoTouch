"""Aggregate image-free live timing/RSS/thermal diagnostics; no accuracy inference."""

import argparse
import csv
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diagnostics", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    rows = []
    for i, line in enumerate(args.diagnostics.read_text().splitlines()):
        value = json.loads(line)
        row = {
            "sample": i,
            "capture_fps": value["capture_fps"],
            "dropped": value["queue"]["dropped"],
            "failures": value["counters"]["failures"],
        }
        for name, key in [
            ("parent", "parent"),
            ("capture", "capture_worker"),
            ("inference", "inference_worker"),
        ]:
            process = value.get(key) or {}
            row[name + "_rss_bytes"] = process.get("current_rss_bytes")
            row[name + "_cpu_time_s"] = process.get("cpu_time_s")
        temperatures = [v["celsius"] for v in value.get("thermal", {}).values()]
        row["max_reported_zone_c"] = max(temperatures, default=None)
        rows.append(row)
    with (args.output / "telemetry.csv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    result = {
        "samples": len(rows),
        "interpretation": (
            "Finite run; diagnostic samples roughly1s apart. "
            "Thermal zones are unqualified telemetry, not a temperature safety certification."
        ),
    }
    for name in ["parent", "capture", "inference"]:
        values = [r[name + "_rss_bytes"] for r in rows[10:] if r[name + "_rss_bytes"] is not None]
        if values:
            result[name] = {
                "warmup": "discard first10 diagnostic samples",
                "min_bytes": min(values),
                "max_bytes": max(values),
                "final30_min_bytes": min(values[-30:]),
                "final30_max_bytes": max(values[-30:]),
                "final30_delta_bytes": values[-1] - values[-30:][0],
            }
    temperatures = [r["max_reported_zone_c"] for r in rows if r["max_reported_zone_c"] is not None]
    result["max_reported_zone_range_c"] = (
        [min(temperatures), max(temperatures)] if temperatures else None
    )
    (args.output / "summary.json").write_text(json.dumps(result, indent=2))
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 1, figsize=(7, 5), layout="constrained", sharex=True)
    for name, style in [("parent", "-"), ("capture", "--"), ("inference", ":")]:
        axes[0].plot(
            [r["sample"] for r in rows],
            [
                r[name + "_rss_bytes"] / 2**20 if r[name + "_rss_bytes"] else float("nan")
                for r in rows
            ],
            style,
            label=name,
        )
    axes[0].set_ylabel("Current RSS (MiB)")
    axes[0].legend(frameon=False)
    axes[1].plot(
        [r["sample"] for r in rows], [r["max_reported_zone_c"] for r in rows], color="#444444"
    )
    axes[1].set_ylabel("Max reported zone (°C)")
    axes[1].set_xlabel("Diagnostic sample (nominal ~1s)")
    for axis in axes:
        axis.spines[["top", "right"]].set_visible(False)
    fig.savefig(args.output / "live_telemetry.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    main()
