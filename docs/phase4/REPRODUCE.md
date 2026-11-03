# Reproduction commands

From the EchoTouch root, use Python supported by `pyproject.toml`, frozen `uv.lock`,
C++17 and local hashed model/TUM assets from Phase 3. Assets retain their original
licenses/manifests; no new independently labeled recordings were obtained. Each
result output must be a **new directory**. Use the same inputs for all algorithms.

```sh
UV_CACHE_DIR=.uv-cache uv sync --frozen --all-extras
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m pytest -q tests deployment/tests
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff check .
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff format --check .
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase4.regression --output results/local/reproduced-regression
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase4.calibration --output results/local/reproduced-calibration
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase4.benchmark --output results/local/reproduced-recorded
MPLCONFIGDIR=results/local/mpl-cache UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase4.analysis --regression results/local/reproduced-regression --calibration results/local/reproduced-calibration --recorded results/local/reproduced-recorded --output results/local/reproduced-analysis
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase4.diagnostics
```

Optional isolated SDK probe, without modifying the research lock or accessing a camera:

```sh
UV_CACHE_DIR=.uv-cache uv run --isolated --no-project --with 'depthai==3.11.0' python phase4/sdk_probe.py --output results/local/new-sdk-probe.json
```

The native test fixture and benchmark compile `firmware/core/wrist.cpp` with
`c++ -std=c++17 -Wall -Wextra -Werror -shared -fPIC`. Binaries are host-specific
build artifacts, not board firmware. SDK graph construction requires an actual
camera and was blocked in the no-device probe. Real camera activation also needs
approved output calibration and provisioned identity. No command enables a physical
wristband, bypasses security or deploys the target profile.

Phase 4 evidence is captured with `python -m phase4.freeze --output <new-directory>`.
The historical manuscript main file is `manuscript/latex/history/phase3_main.tex`;
the phase-start source/manuscript ZIP and protected hashes are also retained locally
under `results/local/phase4-baseline`. That baseline ZIP is not a Git commit.
Historical manuscript source export verification remains:

```sh
python manuscript/tools/prepare_sources.py --measured-source-ref 0e42db363b13fcf4f29020bd0212daa48952d1a8
```

New generated figures use descriptive scenario totals and latency distributions.
No frame-level hypothesis tests, participant claims, or selected successful-only
runs are used. Recorded v1 and v4 failures remain available alongside final v7.
