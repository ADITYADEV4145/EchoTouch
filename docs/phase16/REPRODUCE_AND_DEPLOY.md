# One runtime entrypoint and reproducible checks

Use the existing locked source checkout; no new service/runtime is installed. All new
outputs must be private new directories. No downloads, camera substitution, SDK retry,
MCU flash, radio provisioning or motor power is part of these software commands.

```sh
UV_CACHE_DIR=.uv-cache uv sync --frozen --all-extras
uv run --frozen --all-extras python -m phase16.tools validate --config configs/phase16/simulation.json --output results/local/config-check.json
uv run --frozen --all-extras python -m echotouch.run --runtime-config configs/phase16/simulation.json --activate --output results/local/sim-session
uv run --frozen --all-extras python -m echotouch.run --runtime-config configs/phase16/haptic_bench.json --bench-pulse 0 --output results/local/native-bench
uv run --frozen --all-extras python -m phase16.verify --output results/local/integration-check
uv run --frozen --all-extras python -m phase16.verify --recording --output results/local/integration-recorded-check
uv run --frozen --all-extras python -m phase16.report --source results/local/integration-recorded-check --output results/local/integration-analysis
uv run --frozen --all-extras python -m phase16.tools fault-export --trace results/local/sim-session/trace.jsonl --output results/local/fault-export.json
uv run --frozen --all-extras python -m pytest
uv run --frozen --all-extras ruff check .
uv run --frozen --all-extras ruff format --check .
```

`--recording` requires existing private TUM manifest/images and pinned YOLOX weights;
without them omit that option. Never fetch replacement weights or relabel synthetic
frames as real. Same17 correctness cases, not17 subjects/devices. Unit tests additionally
exercise actual bounded-queue overflow,300ms worker delay, real subprocess SIGTERM,
config rejection and an approved-capability/confirmation fixture with virtual pins.
The last fixture is not a physical trial.

## Frozen equivalence

The verification writes simulation/inputs.jsonl. Construct schema2 REPLAY with
input.kind=evidence_replay and input.path pointing to that file, same policy/method,
explicit native transport and --activate. Then:

```sh
uv run --frozen --all-extras python -m phase16.tools compare --first FIRST_SESSION --second REPLAY_SESSION --output results/local/comparison.json
```

Compare separately checks frozen-input hashes, effective policy/method, operator
activation, abstract hazards/intents/patterns/priorities/expiry/local suppression and
delivery feedback. Wall time, UUIDs and actual physical transport timings are excluded.
A mismatch exits nonzero; matching empty decisions alone cannot prove equivalent input.
Real live-to-replay equivalence on current hardware remains NOT TESTED.

Runtime source/config/lock snapshots and dirty Git parent are preserved. The measured
runtime snapshot and later report/source release snapshot can differ by analysis-only
files; retain both identities, never pretend a pre-commit experiment ran a future clean
commit. Public fault-trace archive contains only synthetic logs, not real semantic data.

## Deferred VENTUNO Q procedure (NOT RUN)

After user reconnects the existing board/camera, verify current board/OS/USB/model and
owned process state, use an isolated checkout/environment or reviewed update rather
than overwrite the existing working pipeline. Run from that checked source:

```sh
uv run --frozen --all-extras python -m phase16.tools readiness --config configs/phase16/live_rgb.json --inspect-usb --output results/local/board-readiness.json
uv run --frozen --all-extras python -m echotouch.run --runtime-config configs/phase16/live_rgb.json --output results/local/board-rgb-session
```

The existing exact Astra RGB profile is requested, not a different camera. Verify the
actual UVC path/revision/permissions; update a reviewed per-device config if needed,
never bypass identity checks. CPU provider is the measured host path; no Qualcomm
accelerator/runtime compatibility claim. Keep real logs/frames/private identities out
of Git. Run readiness/export after each fault and check source/queue/latency scope.
LIVE_RGBD_DIAGNOSTIC intentionally fails before SDK initialization with the current
pending profile. Resolve Phase13 with causal supported driver evidence and real units/
clock/registration/mount/mask data before revisiting that gate. Do not retry unchanged SDK.

For a future approved physical wrist controller, make a schema2 HAPTIC_BENCH_TEST config
with transport.kind=serial or ble, exact port/peer and expected numeric device. First run
without an action flag (status only). Only after electrical/cutoff review and explicit
physical test approval, use the SAME runtime entrypoint with --bench-pulse N
--electrical-reviewed and interactive confirmation. No such action is authorized/run
here. Physical mode needs actual MCU ready/clear status and bounded bench permission;
these are not a certification. Source-driven physical guidance remains unavailable.

## Optional service template

`deployment/phase16/echotouch-diagnostic.service` is UNINSTALLED. Review actual board
paths/user/permissions and create the private writable results directory before any
separately authorized installation. It invokes phase16.service, which only accepts
schema2 live RGB, transport none, no faults/dashboard/activation. It delegates to the
same Coordinator. Each launch has a fresh UUID output; Restart=no, no automatic
activation and no daemon-reload/enable/start commands were executed. Service permission,
USB/BlueZ, thermal/power/endurance and stop timing need real board validation.
