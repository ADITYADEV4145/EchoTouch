"""Static offline performance dashboard and figures derived only from recorded CSV/JSON."""

import argparse
import html
from pathlib import Path

from echotouch.jsonio import read_json


def report(study, profile, output):
    output.mkdir(parents=True, exist_ok=False)
    s = read_json(study / "summary.json")
    p = read_json(profile / "summary.json")
    experiment = read_json(study / "environment.json")
    blocks = len(experiment["config"]["heldout_seeds"])
    sequences = blocks * len(experiment["dataset"]["families"])
    hazards = next(iter(s["heldout"].values()))["hazards"]
    headings = ("Method", "Hazards", "Missed", "Late", "False cues", "Cues/min")
    body = []
    for method, r in s["heldout"].items():
        cells = [
            method,
            r["hazards"],
            r["missed"],
            r["late"],
            r["false_cues"],
            round(r["alerts_per_min"], 2),
        ]
        body.append(
            "<tr>" + "".join("<td>" + html.escape(str(v)) + "</td>" for v in cells) + "</tr>"
        )
    template = Path(__file__).with_name("dashboard.html").read_text()
    template = template.replace("50 held-out sequences", f"{sequences} held-out sequences")
    template = template.replace("five seed blocks", f"{blocks} seed blocks")
    template = template.replace("40 hazard episodes", f"{hazards} hazard episodes")
    performance = "<pre>" + html.escape(str(p["stages_ms"])) + "</pre>"
    (output / "dashboard.html").write_text(
        template.replace("HEAD", "".join('<th scope="col">' + v + "</th>" for v in headings))
        .replace("BODY", "".join(body))
        .replace("PERFORMANCE", performance)
    )
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    methods = list(s["heldout"])
    values = [s["heldout"][m] for m in methods]
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), layout="constrained", sharey=True)
    axes[0].barh(methods, [v["missed"] for v in values], color=".2", label="Missed")
    axes[0].barh(
        methods,
        [v["late"] for v in values],
        left=[v["missed"] for v in values],
        color=".7",
        label="Late",
    )
    axes[0].set_xlabel(f"Episodes /{hazards} hazards")
    axes[0].legend(frameon=False)
    axes[1].barh(methods, [v["false_cues"] for v in values], color=".4")
    axes[1].set_xlabel("False accepted virtual cues")
    fig.suptitle("Synthetic held-out instances — reused templates; no physical measurements")
    fig.savefig(output / "comparison.png", dpi=160)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--study", type=Path, required=True)
    p.add_argument("--profile", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    report(a.study, a.profile, a.output)


if __name__ == "__main__":
    main()
