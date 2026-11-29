# Phase17 — physical reliability preparation and instrumented diagnostics

Implemented the feasible software and engineering-documentation portion of the new
hardware directive. The camera is specified near the cane handle and VENTUNO Q in a
separate carried enclosure, connected by cable; the wristband remains wireless. No
new board access, physical measurement, assembly, CAD fit, flash, charging, pairing,
motor energy or user handling was performed. Hardware work remains deferred.

## What is implemented

Optional schema2 `integration.health_profile` extends the existing Coordinator and
central supervisor, preserving default/schema1 behavior. Read-only bounded Linux
sampling reports CPU deltas, system available memory, coordinator-only RSS, labeled
thermal zones, frequency, cooling state and documented INA232 input readings when
exposed. Missing sensors are unknown, not zero. Sensor acquisition clocks/units and
scope remain explicit; ambient/battery/throttling/mount acceptance remain unknown.

Profiles bind exact sensor labels and limits with a rationale; none is auto-selected
from an ambient rating or enabled in existing configurations. Configured missing
sensors revoke resources/permission; temperature/voltage violations latch central
FAULT; memory pressure degrades and revokes permission. Stale/stopped samplers fault
through independently scheduled supervision. Fault recovery cannot silently restore
operator permission. Runtime trace/snapshot/summary includes health evidence. No
health observation can validate calibration/mount or unlock physical guidance.

The progressive diagnostic harness runs the same Coordinator, requires no transport/
activation, and manually selects60/180/300s rehearsal stages. It reports incomplete
runtime/sample spans, gaps and startup failures; no automatic escalation. Final
intended-use duration and physical limits remain unapproved/null. It records host
process scope rather than inventing whole-system memory or battery lifetime.

Analysis tools compute supplied mass/balance/moment arithmetic, same-domain sampled
power/energy and unique host send/ACK diagnostics. Duplicate/late/unknown ACKs, clock
errors, reused sequence IDs and sampling gaps remain distinct. Synthetic control
numbers are never treated as scale/meter/radio measurements. No battery recommendation,
physical BLE reliability or enclosure-temperature claim is generated.

## Validation and honest failures

Exact results and log/source hashes are in [evidence/checks.json](evidence/checks.json).
Public controls and scoped replay receipts are in
[results/phase17_software](../../results/phase17_software/README.md).

The initial full run passed613 tests/4 hardware skips. Review added telemetry-gap and
startup-failure reporting checks; the next full run passed615/4. A real host replay
rehearsal then exposed a normal-shutdown race: supervisor observed the deliberately
cancelled sampler and emitted `health_monitor_stale`. The failed session is retained
as a development receipt. Shutdown now stops supervision before sampler cancellation
and rechecks stop after the supervisor's sleep; a regression test exercises the race.
The final full suite passed **616 tests with four hardware skips**, including24 added
reliability tests. Ruff/format/dependency checks pass. Native40-frame/3-ACK replay,17
fault/config controls,30 recorded frames (198 detections/351 tracks/zero qualified metric
commands), Phase0, legacy replay and1170 historical comparisons/936 event rows pass.
The final full-suite receipt is authoritative, rather than pooling separate runs.

The corrected short-recording rehearsal must still report endurance FAIL because it
cannot complete60s; it must not report a false healthy endurance result. Host reads on
this Mac have no Linux sensor evidence and report observational BLOCKED. Empty actual
mechanical measurements also report BLOCKED. These are useful refusals, not physical
results. Earlier Ruff import/format/zip diagnostics were fixed before release checks.

All source and artifact identities preserve their dirty parent/revision context;
experiments are not attributed to a future clean commit. Private real traces/images
remain out of Git. Descriptive recorded timing is one dependent30-frame sequence under
concurrent host load, not an optimization comparison or independent subjects.

## Physical acceptance matrix

| Requested area | Feasible deliverable | Current physical result |
|---|---|---|
| Mechanical measurements | Measurement record and arithmetic; grip/balance/cable protocol | BLOCKED: actual masses/dimensions/forces unknown |
| Mount/CAD | Interface/attachment/optical/service constraints | BLOCKED: no actual geometry, dimensioned CAD or fit trial |
| Actual BOM and power | Evidence-qualified inventory, domain budget and instrument plan | BLOCKED: full wrist MCU/driver/power/cutoff set unconfirmed |
| Thermal | Read-only sensor tooling and independent-probe protocol | NOT TESTED: no fresh target/enclosure/ambient/load data |
| Cable reliability | Strain/snag/release/occlusion/USB matrix | NOT TESTED on new assembly |
| BLE reliability | Keyed event analysis and RF/body/reboot trial specification | BLOCKED: no physical wristband/radio trial |
| Sustained operation | Diagnostic harness, duration/gap refusals and session metadata | Software controls; physical endurance NOT TESTED |
| Mechanical motion | Non-user-loaded fixture protocol and stop criteria | BLOCKED pending actual fixture/limits |
| System health | Central supervisor feed and scoped trace/summary | Fixture-tested; target sensor mappings NOT TESTED |
| Build/maintenance/risks | Staged unpowered inspection/build/service/risk register | Physical review and sign-off pending |

## Readiness

Ready for software rehearsal and preparing a measured lab build. Not ready to claim
physical integration, thermal/power qualification, reliable BLE, safe mechanical
handling, navigation guidance or participant benefit. Resolve exact assembly geometry,
power/cutoff and actual Astra depth failure before dependent qualification. Confirm
intended-use duration and predeclare thresholds before a final endurance campaign.

Deliverables: [mechanical/mount](MECHANICAL_AND_MOUNT.md),
[power/BOM/thermal](POWER_AND_THERMAL.md),
[cable/BLE/endurance](CABLE_WIRELESS_AND_ENDURANCE.md),
[build/maintenance/risks](BUILD_MAINTENANCE_AND_RISKS.md),
[reproduce/deferred lab commands](REPRODUCE.md).
