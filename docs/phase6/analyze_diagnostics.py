"""Summarize image-free RGB telemetry; finite-run evidence, never exposure latency."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("diagnostics", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = [json.loads(line) for line in args.diagnostics.read_text().splitlines()]
    rows = []
    origin = raw[0]["transitions"][0]["host_s"]
    for item in raw:
        # Last receive time reconstructed from the bounded monotonic transition/age
        # telemetry is unavailable; use valid-frame counts and frame-rate estimates
        # only for relative plotting. Prefer diagnostics file sample index for time.
        rows.append(
            dict(
                sample=len(rows),
                valid_frames=item["counters"]["valid_frames"],
                capture_fps=item["capture_fps"],
                queue_depth=item["queue"]["depth"],
                drops=item["queue"]["dropped"],
                failures=item["counters"]["failures"],
                parent_rss_bytes=item["parent"]["current_rss_bytes"],
                worker_rss_bytes=(item.get("capture_worker") or {}).get("current_rss_bytes"),
            )
        )
    args.output.mkdir(parents=True, exist_ok=False)
    with (args.output / "telemetry.csv").open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    stats = {"samples": len(rows), "origin_host_monotonic_s": origin}
    for process in ("parent", "worker"):
        values = [r[process + "_rss_bytes"] for r in rows[10:] if r[process + "_rss_bytes"]]
        if values:
            stats[process] = dict(
                warmup_policy="discard first 10 diagnostic samples",
                min_bytes=min(values),
                max_bytes=max(values),
                first_bytes=values[0],
                last_bytes=values[-1],
                slope_bytes_per_sample=float(np.polyfit(np.arange(len(values)), values, 1)[0]),
                final_30_samples=dict(
                    n=len(values[-30:]),
                    min_bytes=min(values[-30:]),
                    max_bytes=max(values[-30:]),
                    delta_bytes=values[-1] - values[-30:][0],
                ),
            )
    (args.output / "analysis.json").write_text(json.dumps(stats, indent=2))
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 1, figsize=(7.5, 5), sharex=True, constrained_layout=True)
    axes[0].plot([r["sample"] for r in rows], [r["capture_fps"] for r in rows], color="#242424")
    axes[0].set_ylabel("Cumulative capture FPS")
    for process, style in (("parent", "-"), ("worker", "--")):
        axes[1].plot(
            [r["sample"] for r in rows],
            [
                r[process + "_rss_bytes"] / 2**20 if r[process + "_rss_bytes"] else np.nan
                for r in rows
            ],
            style,
            label=process,
        )
    axes[1].set_ylabel("Current RSS (MiB)")
    axes[1].set_xlabel("Diagnostic sample (nominally one per second)")
    axes[1].legend(frameon=False)
    for axis in axes:
        axis.spines[["top", "right"]].set_visible(False)
        axis.grid(alpha=0.15)
    fig.savefig(args.output / "capture.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
