# Reproduce Phase 8

Use the repository lock for host checks. The board measurements used its existing
ARM64 Python3.12.3 environment; consult Phase7 environment/model manifests. Do not
upgrade the board environment to imply an equivalent locked host environment.

```sh
UV_CACHE_DIR=.uv-cache uv sync --frozen --all-extras
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m pytest -q
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff check .
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff format --check .
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python scripts/verify_phase0.py --output results/local/phase8-phase0-repeat
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase8.evaluate --output results/local/phase8-repeat
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase8.analyze --run results/local/phase8-repeat --output results/local/phase8-repeat-analysis
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase8.benchmark --output results/local/phase8-budget-repeat
```

Output directories must be new; no historical artifact is overwritten. Default policy
and experiment configs are in configs/phase8. The complete regenerated trace can
exceed132MB; it remains local. It records source inputs, evidence, intent, refusal,
virtual acceptance and ACK, with separate runner truth labels. Treat real traces as
private; do not commit RGB, detections or identifiable footage. Synthetic CSV and
code-only source archives are public evidence, not real recordings.

Public packages: `results/phase8_initial_v1` (original eight settings),
`results/phase8_synthetic_v1` (nine settings, including the original subset). Final
plot is `analysis_split/tradeoff.png`; its manifest hashes input tables and renderer.
Source manifests hash each file, and summary.source_digest hashes manifest text.
To reproduce the exact measured algorithm checkout, inspect/extract its code-only
source_snapshot.zip into a separate directory and use the declared environment.
Current runtime algorithms are identical; the final renderer separately exposes
complete misses and late alerts. No retuning was performed.

Compare event identities/states/counts and non-timing metrics; CPU times vary.
**Do not assert identical generated-input hashes across platforms.** The documented
host/board check found differences≤4.45e-16, identical labels/events/outcomes, and a
failed bitwise portability gate. A single serialized-input interchange loader is
still required for strict cross-platform byte identity. Within each experiment,
all methods receive the same Snapshot objects and never receive truth labels.

For actual board RGB, acquire the private checksum-pinned Nano model following
[Phase7 models](../phase7/MODELS.md), connect the exact Astra UVC interface and run
from the separate persistent release directory in evidence/persistent_release.json:

```sh
PYTHONPATH=src .venv/bin/python -m echotouch.run --mode live-virtual \
  --camera-config configs/phase6/astra_rgb.json \
  --model-config configs/phase7/yolox_nano_threads2.json \
  --hazard-policy configs/phase8/policy.json --duration 8 --no-dashboard \
  --output results/local/phase8-live-repeat
```

For private replay, use `--mode offline-virtual --observation-recording PATH` in
place of live mode/camera config, retaining explicit model and hazard policy. See
[Phase7 replay verification](../phase7/REPRODUCE.md) for hash/order alignment. Verify
Phase8 trace abstention with the standalone `verify_rgb.py` helper (inspect its CLI).
This demonstrates unavailable-geometry handling, not real hazard performance.
No physical transport/autostart is enabled. No motors are exercised by these commands.
