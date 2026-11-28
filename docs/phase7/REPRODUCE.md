# Phase 7 reproduction

Use the locked environment and exact hardware/source profile. Actual measurements
were on the user-identified connected VENTUNO Q, Ubuntu24.04.4 ARM64/Python3.12.3;
see the Phase6 discovery evidence for the literal Qualcomm device-tree string.
The board used its existing ONNX Runtime1.31.1 environment; it was not upgraded.

```sh
uv sync --frozen --all-extras
uv run --frozen --all-extras python -m pytest -q
uv run --frozen --all-extras ruff check .
uv run --frozen --all-extras ruff format --check .
```

Acquire models privately using [MODELS.md](MODELS.md). Discover providers without
loading weights:

```sh
uv run --frozen --all-extras python -c 'import onnxruntime as o; print(o.__version__, o.get_available_providers())'
```

Run the existing application, with strict Phase6 capture and explicit CPU model:

```sh
uv run --frozen --all-extras python -m echotouch.run --mode live-virtual \
  --camera-config configs/phase6/astra_rgb.json \
  --model-config configs/phase7/yolox_nano_threads2.json \
  --duration 180 --no-dashboard --output results/local/phase7-live-repeat
```

Omit `--no-dashboard` for the existing loopback dashboard on8765. RGB boxes include
class, raw score and estimated track ID. The diagnostic panel shows provider/model,
relative motion, uncertainty, frame age and timings. Capture/detection FPS and
sensor availability remain visible. It is an optional inspection tool, not a
safety interface. Headless mode skips image encoding/HTTP entirely.

`--provider`, `--allow-cpu-fallback`, `--inference-threads` and `--inference-timeout`
explicitly override model configuration. Configured inference deadlines are0.01–2s
(default0.2s); they do not relax the separate source-age limit (default0.25s).
Late results are discarded and the owned worker is killed. The session stays
unavailable until a new run is explicitly started; no endless model restart loop.
Capture can continue and export explicit unavailable observations. Model startup
failure is a fail-closed initialization error before camera acquisition begins.

For private capture, use the unchanged Phase6 recorder commands. Then run:

```sh
uv run --frozen --all-extras python -m echotouch.run --mode offline-virtual \
  --observation-recording results/local/astra-record-001/recording \
  --model-config configs/phase7/yolox_nano.json --duration 60 --no-dashboard \
  --output results/local/phase7-recorded-repeat
uv run --frozen --all-extras python -m echotouch.run --mode offline-virtual \
  --observation-recording results/local/astra-record-001/recording \
  --detection-replay results/local/phase7-recorded-repeat/trace.jsonl \
  --duration 60 --no-dashboard --output results/local/phase7-outputs-repeat
uv run --frozen --all-extras python -m phase7.verify \
  --runs results/local/phase7-recorded-repeat results/local/phase7-outputs-repeat \
  --output results/local/phase7-verification.json
```

Recorded outputs are explicit replay, not a new inference measurement or labels.
Frame ID, shape and pixel hash must match. Replay mode requires an observation
recording and is rejected for live input. Track IDs are local to scene epochs;
missed frames are retained for0.6s but never extrapolated into metric hazards.
Trajectory history is bounded32 points and total identities128. Confirmation is
heuristic (≥3 hits,≥0.1s, current raw confidence≥0.5 and unambiguous association),
not confirmation of a hazard. Relative velocity is only pixels/second after
supported background translation; log-area change is not metric approach or TTC.

```sh
uv run --frozen --all-extras python -m phase7.benchmark \
  --recording results/local/astra-record-001/recording \
  --models configs/phase7/yolox_nano.json configs/phase7/yolox_tiny.json \
  --output results/local/phase7-benchmark-repeat
ECHOTOUCH_TEST_CAMERA=1 uv run --frozen --all-extras python -m pytest -q \
  tests/test_phase6_hardware.py tests/test_phase7_hardware.py
```

The benchmark uses the first45 identical saved frames for each case, one persistent
session and discarded warmup, with a2s diagnostic inference budget. It measures
one/two threads for each model. Runtime stage times and frame hashes are in CSV;
peak/current worker RSS and loading/warmup costs are in summary JSON. Percentiles
describe correlated frame latency, not independent subjects or confidence intervals.
Hardware tests include actual worker death while camera acquisition continues;
none activates motors. Phase6 contains the prior user-confirmed physical cable
recovery evidence; Phase7 injected tests do not repeat that physical action.

All output directories must be new. Keep RGB captures and detailed traces private;
do not commit them. Public evidence includes aggregates and image-free telemetry.
Neither supported background flow nor temporal persistence supplies metric depth,
calibrated ego-motion, collision velocity or safe navigation guidance.

## Installed board release

`evidence/persistent_release.json` records the installed immutable source directory
and its exact runtime digest. It contains the tested Nano model and an explicit
`.venv` symlink to the existing board environment; that environment was not updated.
The original Git checkout remains separate. To launch from the recorded directory:

```sh
# cd to release_directory from persistent_release.json on the board
PYTHONPATH="$PWD/src:$PWD" .venv/bin/python -m echotouch.run \
  --mode live-virtual --camera-config configs/phase6/astra_rgb.json \
  --model-config configs/phase7/yolox_nano_threads2.json --duration 60 \
  --no-dashboard --output results/local/manual-run-001
```

Choose a new output directory each time. No system service or boot startup was
enabled. For a fresh standalone environment, use the repository's locked `uv sync`
workflow and re-measure versions/providers; do not assume a different environment
reproduces these timings.
