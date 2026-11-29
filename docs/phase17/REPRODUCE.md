# Software checks and deferred lab commands

Use the locked checkout. Commands below produce new private directories/files and do
not install a service, change a driver, flash firmware or turn on motors.

```sh
UV_CACHE_DIR=.uv-cache uv sync --frozen --all-extras
uv run --frozen --all-extras python -m phase17.verify --output results/local/phase17-controls
uv run --frozen --all-extras python -m phase17.tools mechanical --input configs/phase17/mechanical_measurements.json --output results/local/mechanical-pending.json
uv run --frozen --all-extras python -m phase17.tools sample --samples 3 --output results/local/host-health.json
uv run --frozen --all-extras python -m pytest
uv run --frozen --all-extras ruff check .
uv run --frozen --all-extras ruff format --check .
```

Sampling on this Mac is not a board measurement: Linux-only fields remain unknown.
Synthetic control results exercise code paths only; their masses/temperatures/energy/
ACK timings must never appear in physical reports as actual measurements. Input records
for power/wireless analysis are JSON arrays; power requires `t_s,watts,domain,evidence`,
wireless requires `kind,session,sequence,t_s` and send `expiry_s`. All event times must
share a host clock per session. Temperature limits key exact zone+type labels; voltage
limits key exact hwmon+driver label. Revalidate mappings after boot/revision changes.

## Optional runtime health

Schema2 `integration.health_profile` names a checksummed health profile. Default null
keeps existing runs unchanged apart from declared schema2 config metadata. Example
`configs/phase17/live_rgb_observational.json` uses current exact Astra profile/model.
The observational profile has no qualified limits and reports BLOCKED. Add no guessed
CPU/surface/power threshold. Operator/electrical/depth restrictions remain unchanged.

The monitor samples at0.5–5s, one worker call in flight, at most64 entries per sysfs
family and8KiB/file; errors are capped32. Optional status is in the existing bounded
trace and summary. Configured missing sensors revoke resources/permission, thermal/
voltage violations latch FAULT, memory pressure degrades/revokes permission. A stopped
or older-than3-interval sampler reaches the independent supervisor as FAULT. New data
does not re-authorize output. No warnings can qualify mount/calibration or enable
physical guidance. Python threads/filesystem scheduling are not hard real-time;
uncooperative kernel reads can outlive cancellation, so external cutoff is essential.

## Later target procedure — NOT RUN

Preserve the actual working target checkout/supply; use an isolated reviewed checkout.
Verify board/OS/source/model/USB and exact sensor names first; do not run broad I²C scans
or initialize the known-failing depth SDK unchanged. Leave wristband circuitry off.

```sh
uv run --frozen --all-extras python -m phase17.tools sample --samples 3 --output results/local/board-health-discovery.json
uv run --frozen --all-extras python -m phase16.tools readiness --config configs/phase17/live_rgb_observational.json --output results/local/board-readiness.json
uv run --frozen --all-extras python -m phase17.session --config configs/phase17/live_rgb_observational.json --stage-seconds 60 --output results/local/bench-60s
```

Review measured trace/model FPS, faults, sensor mapping/independent probe agreement,
power/ambient/fan and frame-cap termination before selecting180s, then300s manually.
Observational BLOCKED is expected until limits are reviewed; it is not physical PASS.
The separate endurance plan leaves final intended-use duration/thresholds unapproved.
No commands for OS poweroff, source switching, charging, firmware upload, real BLE or
motor actuation are executed by these tools. Follow existing approved bench workflows
separately when hardware/electrical review is available.
