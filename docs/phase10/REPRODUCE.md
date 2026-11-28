# Run and reproduce the coordinator

Use the locked environment from the repository root. The software simulation needs
a C++17 compiler; no camera/model/serial/BLE hardware is required.

```sh
UV_CACHE_DIR=.uv-cache uv sync --frozen --all-extras
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m pytest -q
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff check .
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff format --check .
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m echotouch.run \
  --runtime-config configs/phase10/simulation.json --activate \
  --output results/local/phase10-simulation-repeat
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase10.verify \
  --output results/local/phase10-verification-repeat
```

Output directories must be new. Without --activate, simulation is observational
and no native START is sent. The main run.py CLI remains the sole application;
phase10.verify is an experiment driver using that same coordinator, not an alternate
live application. --runtime-config cannot be mixed with legacy configuration flags.
SIGINT/SIGTERM request shutdown; STOP/close and trace finalization follow. Critical
faults need a clean, explicitly activated restart. No state/pattern is restored.

To replay published measurements exactly, create a schema1 config with mode
`offline_replay`, input.kind `evidence_replay`, input.path pointing to
`results/phase10_integrated_v1/inputs.jsonl`, transport.kind `native`. Use the same
policy and --activate. Verify inputs_sha256 and logical_decision_sha256 against the
published summary. Source snapshots include runtime/firmware/config/lock. Compared
logical records exclude run UUIDs, host timestamps, CPU durations and logging queue
occupancy. Those values are nondeterministic; actual command bytes are compared.
Same-host byte replay was tested. Cross-platform generation remains the earlier
Phase8 failed gate; cross-platform Phase10 frozen replay has not been measured.

For private RGB-D assets already acquired under their license:

```sh
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m echotouch.run \
  --runtime-config configs/phase10/recorded_rgbd.json \
  --output results/local/phase10-recorded-repeat
```

This runs the real pinned CPU model and existing perception/tracking pipeline on30
recorded pairs; spatial-to-wearable output remains unavailable. Never commit real
pixels, per-frame detection traces, model weights or private observation archives.
The new trace contains semantic/track diagnostics and should be treated as private
for real recordings. Public Phase10 traces are synthetic only.

On the qualified Linux host with the exact Astra and private model installed:

```sh
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m echotouch.run \
  --runtime-config configs/phase10/live_rgb.json \
  --output results/local/phase10-live-repeat
ECHOTOUCH_TEST_RUNTIME=1 ECHOTOUCH_TEST_CAMERA=1 \
  UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m pytest \
  tests/test_phase10_hardware.py -q
```

These commands are provided; **no new connected-board Phase10 run was possible**.
ADB discovery returned zero devices. Prior hardware measurements are not reused as
new smoke results. This opt-in test never flashes firmware or activates physical
motors. No wearable hardware was added/provisioned; the user's Phase9 deferral stands.

Dashboard is optional via config.dashboard=true; choose a free explicit port (or0
for an allocated port). It binds127.0.0.1, shows runtime health/telemetry/ACKs, and
has no activation endpoint. Tests of actual loopback binding need local-network
permission; an unprivileged sandbox may explicitly skip that one test. The reported
full run had permission and exercised it successfully. Headless is the default.

Regenerate the published descriptive latency table without rerunning inference:

```sh
uv run --frozen --all-extras python docs/phase10/export_metrics.py \
  --output results/local/phase10-latency-repeat.csv
```

CSV and the manuscript-style table are derived from measured JSON. Per-record
logging queue residence and writer host time are added by the logging worker;
those values vary on replay and are not part of the logical equality check.
Coordinator bench mode records its single read-only status exchange in summary;
frame traces are reserved for processed inputs. The core Phase9 bench tool retains
its own detailed command/event log and explicit physical operator gates.
