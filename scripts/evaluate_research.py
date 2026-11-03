"""Run frozen event study. See docs/RESEARCH_ENGINE_METHODS.md before interpreting."""

import argparse
from pathlib import Path

from echotouch.research.study import run_study


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/research_engine.json"))
    parser.add_argument("--output", type=Path, default=Path("results/research_engine"))
    args = parser.parse_args()
    provenance = run_study(args.config, args.output)
    print(f"Verified {provenance['sequences']} sequences, {provenance['runs']} synthetic runs")


if __name__ == "__main__":
    main()
