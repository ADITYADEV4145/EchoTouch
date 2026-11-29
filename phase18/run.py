"""Use the existing Phase12 runner; detailed traces are opt-in and labels stay outside policies."""

import argparse
import json
from pathlib import Path

from echotouch.jsonio import read_json
from phase12.common import save, sha
from phase12.evaluate import run


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=Path("configs/phase18/experiment.json"))
    p.add_argument(
        "--stratum",
        choices=("synthetic", "real_static", "real_moving", "real_cane", "participant"),
        default="synthetic",
    )
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--replay", type=Path)
    a = p.parse_args()
    if a.output.exists():
        raise FileExistsError(a.output)
    if a.stratum != "synthetic":
        a.output.mkdir(parents=True, mode=0o700)
        save(
            a.output / "BLOCKED.json",
            {
                "status": "BLOCKED",
                "stratum": a.stratum,
                "reason": (
                    "No eligible independently reviewed recording/association/measurement dataset"
                ),
                "real_hazard_metrics": None,
                "model_predictions_used_as_truth": False,
            },
        )
        print(json.dumps({"status": "BLOCKED", "stratum": a.stratum}))
        return
    run(read_json(a.config), a.output, a.replay, detailed=True)
    save(
        a.output / "protocol.json",
        {
            "protocol_path": "docs/phase18/PROTOCOL.md",
            "protocol_sha256": sha("docs/phase18/PROTOCOL.md"),
            "config_sha256": sha(a.config),
            "design_commit": "9a5fad8",
            "scope": "prospective synthetic replication; reused known templates; exploratory",
        },
    )


if __name__ == "__main__":
    main()
