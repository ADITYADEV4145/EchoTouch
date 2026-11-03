# Hardware verification suite — Phase F

The suite in `deployment/bench_suite.json` defines **11 physical test categories**:
camera initialization, depth streaming, inference, BLE, motor activation,
end-to-end latency, power, thermals, stability, reconnect and sensor failures.
Every physical test currently has status **not_run**. No connected camera/board,
BLE exchange, driver activation, physical timing, power or thermal run occurred.

## What is executable now

- `python -m deployment.demo`: deterministic virtual transport trace.
- `python -m pytest -q tests deployment/tests`: original software tests plus protocol,
  CAD-file parser, evidence-validation and telemetry-analysis tests. These are software
  tests; they are not counted as physical passes.
- `python -m deployment.bench init --ledger deployment/local/run/ledger.json`:
  creates an explicit unrun ledger; refuses to overwrite an existing one.
- `python -m deployment.bench validate --ledger deployment/local/run/ledger.json`:
  checks test coverage, physical-vs-simulation labels, run metadata, finite endpoint
  values, reviewed criteria, criteria/outcome consistency and raw artifact hashes.
- `python -m deployment.telemetry ...`: analyzes externally acquired CSV. It is
  **not an acquisition driver** and cannot verify an operator's physical evidence.

Use `uv run --frozen --all-extras` before each command from the repository root.
Real DepthAI/QNN/BlueZ/Zephyr acquisition and firmware adapters remain gated by the
compatibility plan. None is claimed to be a working hardware test here. The ledger
and procedures make pending tests reproducible without pretending they ran.

## Physical-run prerequisites and reporting

Freeze test configuration, duration, reviewed acceptance limits and instrumentation
before collection. Limits for warning timing, permitted error, contact temperature,
motor/pack current and acceptable battery behavior remain to be justified; there
are deliberately no guessed deployment pass thresholds. Prototype wire timeouts
are test values, not evidence that a physical deadline is safe or met.

Record run ID, operator, device/revision, OS image/kernel/architecture, DepthAI/BSP/
QNN/BlueZ/model/firmware versions, model and input hashes, supply/cable, mode/FPS,
ambient, instrument model/calibration and clock uncertainty. Populate a per-test
`criteria_review_id` and one numeric rule per required endpoint using `eq`, `le` or
`ge` with a finite limit. Keep approved criteria separate from test observations;
this validator checks structure, not whether review actually preceded collection.
Use stable IDs and a timestamped, controlled run manifest to audit that process.

Raw trace files referenced by `artifacts` must be relative to the ledger directory,
with SHA-256 hashes. A pass requires physical evidence, all required measurements
and satisfied reviewed criteria. A failed test retains available measurements,
raw logs and a mandatory failure reason even if hardware crashed before finishing.
Unperformed/blocked tests retain empty measurements and never assert physical
evidence. Any physical pass/fail requires `physical_tests_performed: true` and
complete run metadata. Software fixtures cannot be relabelled as physical passes.
The validator cannot detect fabricated measurements or establish device safety.

Do not commit private device identifiers, keys or identifiable video automatically;
use ignored local captures, then review/sanitize a publishable evidence package.
Never remove failed runs or treat unavailable telemetry as zero. A battery percent
in the virtual trace is injected test data, not an instrument observation.

## External instrument CSV contracts

| Kind | Required headers | Analysis |
|---|---|---|
| latency | `event_id,capture_ms,onset_ms` | Unique event IDs; blank onset is a miss. Mean/p95/max conditional on observed onset; missed events separate. Negative latency rejected. Clocks must already be aligned with documented uncertainty. |
| power | `t_s,voltage_v,current_a` | Strictly increasing nonnegative time, nonnegative input V/A; trapezoidal energy, time-weighted average power, sample maximum and maximum sampling gap. Signed charging/reverse-current analysis is outside this helper. |
| thermal | `t_s,ambient_c,board_c,case_c,battery_c` | Strictly increasing time and finite temperatures; component sample maxima. These do not automatically decide contact or battery safety. |

Example **future real instrument export**, not a command run on invented measurements:

```sh
uv run --frozen --all-extras python -m deployment.telemetry power --csv deployment/local/run/input-power.csv --evidence-kind physical --run-id YOUR_ACTUAL_RUN_ID --output deployment/local/run/power-summary.json
```

For simulated traces use `--evidence-kind simulation`. The analyzer preserves that
label and raw source hash. Set a maximum acceptable sampling gap and sufficient
sample rate in the acquisition protocol; trapezoidal integration cannot recover
unobserved startup spikes. Measure actual vibration with a current probe/accelerometer,
not GATT ACK time. Host, camera and wrist timestamps require characterized offsets;
their raw numerical difference is not automatically end-to-end physical latency.

## Sustained and fault tests

Test supply/startup first, then camera, one inference backend, BLE with motors
disabled, individually calibrated ERMs, combined operation and sustained load.
Only after default-off and independent pause/watchdog behavior is verified should
disconnect, bus-stall, sensor-silence and controlled thermal/power faults be applied
off-body with supervision and instrumentation. Do not intentionally exceed ratings.

Long-duration tests require prespecified exposure, scene/load, repeated runs, full
logging, physical stop thresholds and supervised fault procedures. Report every
restart/drop/missed event. Keep cold/warm performance and post-throttling behavior
distinct. Paired optimization comparisons use recording/run units, not frames as
independent subjects. A physical pass must be reviewed before any integration change
to the working research path or any wearable claim.
