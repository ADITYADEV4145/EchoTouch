# Phase 9 — host-to-wearable software and compile validation

November28,2026. Starting commit40a5777, clean repository; baseline338 passed/3
hardware skips independently rerun. The user explicitly deferred adding wearable
hardware. This completes the **software and compile-validation scope**, not physical
wearable qualification. No MCU was flashed, radio provisioned or motor energized.

## What changed

Audited existing deployment v1, native Wrist/edge v2, virtual patterns, UNO Linux
USB diagnostics and Phase8 evidence/intent boundaries. Kept every older interface.
A/B/C and research results are preserved. v3 adds missing boot/session/CRC/button
fields rather than silently changing the meaning of old20-byte packets.

- MCU project: `firmware/phase9/wearable`, exact XIAO nRF52840 Sense/Seeed nRF52
  target, USB CDC first; optional Bluefruit secured BLE. No UNO/VENTUNO pin substitution.
- Existing Wrist timing/duty core extended with default-zero mask/duration overrides;
  v2 behavior stays unchanged. v3 adds explicit enable, startup/gap lockout,
  priority/cooldown, per-command bounds, session freshness and fault notification.
- Four independently selected logical motor channels and one-hot mux/register HAL,
  ID/configuration readback, common cutoff/timer/watchdog design. Actual EN access,
  register behavior and power/profile remain unverified; physical build is gated.
- Active-low debounced two-button controls, short/long/both/stuck events, ACKs,
  deduplication and bounded event retries. No button can enable a motor.
- `echotouch.wearable`: reusable40-byte CRC protocol, native controller wrapper,
  host state machine, real POSIX CDC adapter, optional secure BLE adapter and shared
  Client interface. No automatic reconnect, START retry or physical hazard routing.
- Diagnostic CLI: virtual/default read-only, firmware/capability reporting, bounded
  status watch, event logs, explicit exact-port/peer diagnostics and operator-gated
  self-test. Scan mode advertises no actuation and was not run against new hardware.
- Reproducible native/PTY timing runner, target build matrix, wiring/security/test
  procedures and machine-readable acceptance. Optional Bleak3.0.2 is locked.

See [protocol](PROTOCOL.md), [safety/buttons](SAFETY_AND_BUTTONS.md),
[hardware/wiring](HARDWARE_AND_WIRING.md), [BLE security](BLE_SECURITY.md),
[reproduction](REPRODUCE.md) and [deferred bench procedures](HARDWARE_TEST_PROCEDURES.md).

## Verification

Final locked host suite: **371 passed,3 explicit actual-camera skips**. There are33
new parameterized cases beyond the338-test baseline. Native tests compile and run
the MCU controller with injected drive callbacks; they do not emulate electrical
motors. Coverage includes CRC/field bounds,40 corruption positions, four channels,
duration, stale/wrong-session/changed-duplicate/out-of-order commands, loss/reset,
preemption/cooldown/duty, source expiry, STOP priority, driver fault, millis rollover,
clock gaps, bounce/short/cancel/long/both/stuck controls, event retry/queue bounds,
async fault notification, semantic ACK errors and deterministic protocol records.

Transport tests include actual POSIX pseudoterminal byte I/O, native shared Client,
lost ACK closing, BLE security rejection, fragment ordering/timeout/CRC and bounded
notification queues with injected BLE client. The CLI watch test verifies it never
issues ENABLE. No physical serial/BLE result follows from those tests. Ruff,
formatting and diff checks pass. All1,170 historical comparison outcomes/936 event
records reproduce; Phase0 replay passes. Affected30-frame recorded RGB-D CPU/native
v2/mock-BLE replay retains29 supported motion estimates and3 duty-limit refusals,
with guidance unavailable. Real source imagery/weights stay private.

## Actual cross-compilation

Official Arduino CLI1.6.0, Seeed nRF52 core1.1.12, FQBN
`Seeeduino:nrf52:xiaonRF52840Sense`, C++17. Bundled TinyUSB/Wire/Bluefruit and
SoftDevice S1407.3.0, no alternate BLE-stack assumption. Four matrix checks pass:

| Build | Result | Program bytes | Global static data bytes |
|---|---|---:|---:|
| USB dry-run/default | PASS |52,580|7,580|
| BLE dry-run/private compile PIN fixture | PASS |128,160|14,508|
| Hardware HAL compile fixture, unconditional no-actuation | PASS |52,772|7,576|
| Unapproved physical build | PASS: expected compilation rejection |—|—|

These are actual compiler figures, not measured runtime heap/stack or hardware
memory/endurance data. The fixture enables type checking of the physical HAL but
unconditionally disables actuation and physical-ready; it is not an approved motor
profile. No binary is published/flashed. Firmware hashes/log digests are in
[evidence/compile-matrix.json](evidence/compile-matrix.json).

The first build failed because the core invokes `python` and none was on PATH.
Adding the existing .venv/bin fixed the build without changing board firmware.
The failed attempt remains documented. A temporary Python import failure during
lint cleanup was corrected before final tests. Final review found status queries could refresh an active source lease. That
software defect was fixed: status/event ACK/cancel no longer renew it, and ENABLE
cancels any old pattern. Two regression tests and a new frozen-source build matrix
verify the correction. No failed hardware trial is relabeled
as success. There were no physical trials in this phase.

## Communication timing — software only

Final source digest:
`cea3a018f36def642edbe3414c540b8b2813088b37e4900db43771e8718335b0`.
One Mac ARM64/Python3.12.9/Apple clang17 session;20 warmup+200 measured status
exchanges per path, outputs remain off throughout. Final run followed owned
compile/test work; other system load is uncontrolled. Percentiles are descriptive
within-process samples, not independent users/devices or a real-time guarantee.

| Path | Median RTT ms | P95 ms | P99 ms | Errors |
|---|---:|---:|---:|---:|
| Direct compiled native controller |0.015792|0.021548|0.051085|0/200|
| Real serial adapter over host PTY to native controller |2.371854|3.004188|2.737133|0/200|
| Actual USB MCU |NOT TESTED|—|—|—|
| Actual BLE |NOT TESTED|—|—|—|
| Electrical/mechanical motor onset |NOT TESTED|—|—|—|

Earlier overlapping-build runs are retained separately: PTY median/P99
2.399729/5.854786ms and2.409916/11.942012ms. Source changes and concurrent work
prevent treating those as controlled performance comparisons. No optimization win
is claimed. A superseded pre-review isolated snapshot measured PTY median/P99
2.369854/2.736933ms; its summary is retained separately after correcting the source
lease defect. Source versions differ; this also is not a controlled comparison. Public CSV/summaries/code-only archives reproduce the software study;
all repeated runs are one development session, not independent subjects.

## Safety, security and remaining gates

Default image has physical output and BLE control compiled out. Firmware physical
mode requires a separately approved electrical profile and explicit enable; host
self-test also requires exact interactive confirmation. STOP precedes I²C cleanup,
and timer/MCU watchdog are independent intended cutoff mechanisms. **Their physical
latencies are unmeasured.** Current board documentation does not establish exposed
EN on the photographed PID2305 revision. If unavailable, the cutoff circuit/HAL
must be revised and bench-validated before enabling physical mode.

Only two distinct driver packages and a mux are supported by prior photo evidence;
four driver channels, XIAO, battery and actual wiring remain unconfirmed/deferred.
No battery/thermal telemetry or protection is invented. BLE MITM/bond enforcement
is implemented and cross-compiled, but actual pairing/security/delivery behavior
is unqualified. Default host security verifier is Linux BlueZ only and uses pinned
backend internals; macOS/Windows control fails closed pending qualification.

This transport is not automatically attached to Phase8 hazard output. In particular,
real RGB has no validated distance and cannot gain physical navigation permission
through a button, connection or model detection. Pattern recognition, comfort,
accessibility and mobility benefit remain untested. No scientific safety improvement,
certification or completed physical wearable is claimed.

## Readiness and next step

Virtual software demonstration and target cross-compilation: PASS. Host USB/BLE
adapter implementation: software tested; actual wearable transport NOT TESTED.
Flashing/electrical/motors/buttons/watchdog/current/thermal/battery/endurance:
NOT TESTED and explicitly deferred by user. Add verified hardware, close the
cutoff/profile/inventory gates and authorize an off-body wired one-motor test before
BLE or on-body use. [Exact acceptance](evidence/acceptance.json).
