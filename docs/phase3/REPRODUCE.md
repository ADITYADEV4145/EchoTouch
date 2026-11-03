# Reproduce Phase 3 locally

Run from the repository root. No command below commits or pushes. Do not use old
scripts' historical default result paths. Each new study/demo output must be new.
Models, recordings and derived RGB frames remain in ignored `data/`/`results/local/`.
Allow approximately0.5GB for acquisition plus the optional environment and output.

```sh
UV_CACHE_DIR=.uv-cache uv sync --frozen --all-extras
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase3.acquire yolox_nano.onnx
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase3.acquire rgbd_dataset_freiburg1_xyz.tgz
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase3.prepare_tum --archive data/phase3/rgbd_dataset_freiburg1_xyz.tgz --output data/phase3/tum-repeat --frames 30
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase3.demo --manifest data/phase3/tum-repeat/manifest.json --model data/phase3/yolox_nano.onnx --sha256 c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d --output results/local/phase3-repeat
MPLCONFIGDIR=results/local/mpl-cache UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase3.experiments --output results/local/phase3-study-repeat
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m pytest -q tests deployment/tests
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff check .
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff format --check .
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python scripts/verify_phase0.py --output results/local/phase3-replay-repeat
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python manuscript/tools/prepare_sources.py --measured-source-ref 0e42db363b13fcf4f29020bd0212daa48952d1a8
```

The acquisition tool refuses existing assets. If already downloaded, verify the
SHA256/byte counts against `configs/phase3_assets_v1.json` and reuse them instead.
The model adapter requires the supplied SHA; dataset consumption verifies every
selected image against its manifest. Archive pins are locally recorded rather than
publisher signatures. Dataset rights and weight-specific terms remain explicit in
the asset manifest; do not redistribute weights or footage in a repository release.

Open the generated `dashboard.html` with its neighboring `frames/` directory intact.
A local HTTP server can also serve **only that output directory**:

```sh
python -m http.server 8765 --bind 127.0.0.1 --directory results/local/phase3-repeat
```

Then open http://127.0.0.1:8765/dashboard.html locally. Frame slider, previous/next
and A/B/C selector display the same observation stream with different decisions.
Recorded RGB, estimated boxes/depth/IDs, measured compute and simulated motor states
are labeled separately. The dashboard is a developer tool, not a mobility interface.

Optional preferences: save a JSON object with `schema_version:1`, a nonempty revision,
and any supported fields from `echotouch.tactile.Preferences`; pass `--preferences`.
The complete effective values are exported in the summary. Restore a previous
versioned JSON file to roll back; there is no background model/preference update.

Every successful demo writes summary.json, trace.jsonl, dashboard.html, local RGB
previews and a source_snapshot.zip. Failure writes FAILED.json/partial_trace.jsonl
and raises; it must not be counted as a completed run. The source archive excludes
recordings/weights and includes hashes of executable source/config/lock bytes,
allowing exact reconstruction despite the prohibition on Git commits. Synthetic
studies similarly include raw inputs/independent analytic annotations, metrics,
calibration, family-level intervals, figures and source snapshots.

Timing samples depend on host load. Non-timing synthetic rows reproduce in the
repeatability test; final v1/v2 full-study rows also agree after excluding timing.
New figure labeling differs between v1 and v2; neither old output was overwritten.
Original research artifacts remain tied to their original measured Git revision.
