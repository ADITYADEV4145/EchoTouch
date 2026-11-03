"""Descriptive measured latency figures. Separate runs/targets; no paired inference."""

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    out = Path("manuscript/latex/figures/phase5")
    out.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(Path("results/phase5_offline_v4/latency.csv").open()))
    selected = [
        r
        for r in rows
        if r["stage"]
        in ("camera_acquisition_ns", "depth_association_ns", "scene_ns", "end_to_end_software_ns")
    ]
    usb = json.loads(Path("results/phase5_uno_v2/samples.json").read_text())
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    labels = [r["stage"].removesuffix("_ns").replace("_", " ") for r in selected]
    axes[0].barh(labels, [float(r["median_ms"]) for r in selected], color="#237a88")
    axes[0].set(xlabel="Median ms (30 recorded frames)", title="Mac CPU recorded RGB-D replay")
    axes[1].plot([r["sample"] for r in usb], [r["roundtrip_ms"] for r in usb], color="#9e5531")
    axes[1].set(
        xlabel="Command index", ylabel="Round trip ms", title="Actual UNO Q USB ACKs (n=100)"
    )
    fig.suptitle("Separate descriptive runs; no live-depth or motor latency measurement")
    for ext in ("pdf", "png"):
        fig.savefig(out / f"software_latency.{ext}", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
