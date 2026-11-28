"""Measured latency comparison and explicitly synthetic overlay, no private imagery."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    cases = json.loads(args.benchmark.read_text())["cases"]
    labels = [
        ("Nano" if "Nano" in c["config"]["model_id"] else "Tiny")
        + f" · {c['config']['threads']} thread(s)"
        for c in cases
    ]
    median = [c["timing_ms"]["inference_ns"]["p50"] for c in cases]
    tail = [c["timing_ms"]["inference_ns"]["p99"] for c in cases]
    fig, ax = plt.subplots(figsize=(7, 3.8), layout="constrained")
    ax.barh(labels, median, color="#555555")
    ax.scatter(tail, range(len(labels)), marker="|", s=160, color="black", label="P99")
    ax.set_xlabel("Actual CPU inference latency (ms)")
    ax.set_title("One board · same 45 recorded frames · no accuracy claim")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.savefig(args.output / "model_latency.png", dpi=170)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(7, 4), layout="constrained")
    ax.set_facecolor("#eeeeee")
    ax.set_xlim(0, 640)
    ax.set_ylim(480, 0)
    ax.add_patch(Rectangle((160, 100), 140, 260, fill=False, color="black", linewidth=2))
    ax.text(165, 90, "vision-1 · person · 90% raw (scripted)", fontsize=10)
    ax.text(
        20,
        425,
        (
            "Depth unavailable · distance/TTC abstained\n"
            "CPU/test display is diagnostic, not navigation"
        ),
        fontsize=10,
    )
    ax.set_title("Synthetic overlay fixture — not camera evidence")
    ax.set_xlabel("Image x (pixels)")
    ax.set_ylabel("Image y (pixels)")
    fig.savefig(args.output / "synthetic_overlay.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    main()
