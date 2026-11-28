# Replay data and reproduction

| Source | License / preprocessing | Split / annotations / limits |
|---|---|---|
| fixtures/phase11/analytic-mm-v1.json | CC0-1.0 analytic fixture;16x16 explicit uint16 mm planes, zero sentinel and float validity masks; no captured images | Development contract test;6 frames,3 known analytic axial ranges with2 repeats. Not independently measured ground truth or held-out scenes |
| fixtures/phase11/analytic-calibration-v1.json | Analytic pinhole, identity registration and injected uncertainty proxies | Synthetic only; cannot qualify real sensor data |
| fixtures/phase11/known-distance-analytic-v1.json | Analytic observations/reference arrays for candidate CLI | Development report-format test, not physical calibration |
| Existing private data/phase3/tum-fr1-xyz-smoke-v2/manifest.json | [TUM RGB-D](https://cvg.cit.tum.de/data/datasets/rgbd-dataset); existing manifest records CC BY4.0 unless otherwise stated, source/citation/archive and frame hashes. No new license verification in Phase11. uint16 PNG /5000=m; preserve original depth and RGB timestamps |30 pairs from freiburg1_xyz, same prior development smoke. Registered depth/pinhole are publisher/default declarations, not new physical qualification. No hazard labels/independent range truth; no public redistribution of pixels |

The versioned fixture manifest contains schema=1, format=echotouch.depth.fixture.v1,
capabilities, provenance/license/split and frames. Each row contains raw pixels,
sensor_s, invalid_values, optional validity, scenario and optional analytic/reference
annotation with reference_kind. Capabilities define encoding/scale, resolution,
source, calibration reference, sensor clock and origin. A file source cannot declare
live acquisition. Future recorded sessions must supply actual device/calibration
metadata, licensed de-identified assets and documented independent labels. Never
relabel analytic pixels as recorded physical evidence.

All public CSVs contain only synthetic values or aggregate recorded depth/ROI
statistics. No RGB/depth pixels, real detection traces, model weights or identifiable
footage are committed. Source ZIPs contain code/config/lock and analytic fixtures.
`source_manifest.json` binds each file. Input fixture/TUM-manifest/threshold hashes
are recorded in summary.json. V1 is the first experiment source snapshot; V2 adds CLI and replay-origin checks;
V3 adds allocation checks for validity masks before reading them. Preserve all versions; the measured
CPU times vary, and neither is a physical latency study.

```sh
UV_CACHE_DIR=.uv-cache uv sync --frozen --all-extras
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m pytest -q
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff check .
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff format --check .
MPLCONFIGDIR=results/local/matplotlib UV_CACHE_DIR=.uv-cache \
  uv run --frozen --all-extras python -m phase11.verify \
  --output results/local/phase11-repeat
```

Output directory must be new. Optional `--recording
 data/phase3/tum-fr1-xyz-smoke-v2/manifest.json` adds real recorded diagnostics when
the already licensed private assets exist; otherwise the summary says NOT_RUN.
The runner checks positive scale and deliberately doubled-scale negative controls,
far outlier inhibition and immediate near discontinuity, and refuses qualified
hazard output on publisher-only calibration. Do not expect identical wall timings.

Published V3: results/phase11_depth_v3 includes synthetic.csv, temporal.csv,
range_reports.json, recorded_diagnostics.csv, summary.json, source snapshot and
PNG/SVG figure. The figure illustrates explicit synthetic perturbations, not measured
collision performance. The6/16/30 frames are correlated sequences, not52 independent
experimental subjects; no p-values, confidence intervals or superiority inference.

Regression commands (new local output directories):

```sh
uv run --frozen --all-extras python scripts/verify_phase0.py \
  --output results/local/phase11-phase0-repeat
uv run --frozen --all-extras python -m phase4.regression \
  --output results/local/phase11-historical-repeat
uv run --frozen --all-extras python -m phase10.verify \
  --output results/local/phase11-runtime-repeat
uv run --frozen --all-extras python -m echotouch.run \
  --runtime-config configs/phase10/recorded_rgbd.json \
  --output results/local/phase11-recorded-runtime-repeat
```

The last command needs the existing private pinned model/TUM assets. These commands
verify earlier behavior; they do not connect the new depth module to live guidance.
Use `python -m pytest`, as documented: bare `pytest` in this environment omitted the
repository root and failed collection of9 existing phase/deployment modules. That
failed invocation is recorded locally; the corrected full invocation passed. Four
actual-camera tests remain opt-in; local loopback permission exercised the dashboard.
