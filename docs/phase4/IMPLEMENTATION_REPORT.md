# Phase 4 implementation and evidence report

Date: 2026-11-03. This extends the existing architecture. No commit or push is
authorized by the Phase 4 directive; prior dirty Phase 3 work is retained.

## Evidence boundaries

- **Verified locally:** the 207-test Phase 3 baseline; exact input hashes and event
  metrics in 1,170 replayed Stage 2, calibrated Stage 3 and raw Stage 3 runs.
- **Tested only in simulation:** native portable C++ controller, register HAL with
  fake I²C, v2 packet/ACK/session negotiation, bounded queue, failure paths, motor
  masks, mock BLE, synthetic geometric compensation and calibration experiments.
- **Recorded-data measured:** 30 TUM fr1_xyz frames with actual YOLOX-Nano CPU
  inference and geometric ego-motion estimation. This is ONE recording, with
  approximate intrinsics and no independently labeled hazard outcomes.
- **Inferred:** applicability of vendor capabilities to this assembly and relative
  benefit of processing partitions. No hardware throughput or user benefit follows.
- **Unverified / blocked by unavailable hardware:** VENTUNO Q execution, OAK-D S2
  physical acquisition/output calibration, radio security, timer-driven controller,
  motor voltages/current, physical BLE latency, thermal/power behavior and cane fit.

## Five highest-impact risks

1. **Upper-cane radio separation is unresolved.** The actual VENTUNO Q datasheet
   requires at least 20 cm separation from the user during operation. An upper
   shaft location near the gripping hand cannot be assumed compliant. Wearable
   mounting is blocked pending geometry, manufacturer clarification where needed,
   and the applicable integration assessment. See [cane specification](CANE_INTEGRATION.md).
2. **No moving-cane navigation validation or real hazard labels.** PnP support is
   a geometric heuristic, not proof of correct camera motion. Dominant moving
   objects, rolling shutter, blur, depth boundaries and approximate intrinsics can
   produce plausible wrong transforms. Body alignment and ground support remain
   unverified; guidance remains unavailable. No effective mobility claim is supported.
3. **Stage 3 has adverse timing evidence.** At held-out budget 4 it has 23 missed
   or late hazards versus 20 for Stage 2. Four previously timely events worsen;
   one previously late event becomes timely. Calibration, uncertainty weighting
   and notification arbitration need independent labeled evaluation.
4. **Actuation cannot yet be safely provisioned.** No BLE wristband MCU is confirmed.
   ERM part numbers/voltage/current and EN shutdown behavior are unknown. Portable
   firmware and register code are prepared, but physical initialization is gated.
   Independent timer/host watchdogs and fault behavior require bench verification.
5. **Target runtime/camera path is unexecuted.** Linux AArch64 package availability,
   output-specific intrinsics, SDK/BSP/QNN operators and USB power/synchronization
   are gates. CPU ONNX laptop execution proves none of these. Camera output shape
   and identity checks intentionally reject mismatches rather than silently adapt.

## Regression analysis

Run `python -m phase4.regression --output <new-directory>`. The historical inputs
are regenerated from the frozen seeds and hashed against `phase3_synthetic_v2`.
Misses, deadlines, cue counts, false cues and redundancies must match before the
run is accepted. The original A/B/C implementations and 3,120-run artifacts remain.
Only a risk-stage timer was added to the scheduler; numerical rules are unchanged.

`results/phase4_regression_v3/events.jsonl` records **936 hazard/system/budget
rows**, including every missed or late event across all three splits and budgets.
It includes raw tracks, risks, pre-step history/active/pending state, thresholds,
health transitions, scheduling and delivery decisions through the deadline.
`paired_events.csv` joins Stage 2, calibrated Stage 3 and raw Stage 3 by the same
hazard and budget. Attribution is observable evidence, not an exclusive causal label.

At held-out budget 4, among 40 hazards: 18 remain late, one remains missed, 16
remain timely, three become late, one becomes missed, and one becomes timely.
Among the 23 Stage 3 missed-or-late hazards, 19 have below-threshold decisions in
the deadline interval, three have scheduled emissions, and one has cooldown.
Two have active-pattern priority suppression; one has a delivered but wrong-sector
cue. These categories overlap. Early cues before label onset do not count as timely.

The four regressions are `poor_depth-3200` (first 2.0→3.4 s),
`intermittent-3202` (2.4→2.8 s), `intermittent-3203` (2.4→3.6 s),
and `poor_depth-3204` (1.8 s→no match); full sequence/hazard IDs are in the CSV.
No detector, depth estimator or tracker was executed in this oracle event study,
so their contribution is **unobservable**, rather than verified absent.
Motion and positional noise are synthetic inputs. Hysteresis state, cooldown,
capacity, output gaps and tactile arbitration are traceable. Calibration-only
comparisons use raw Stage 3; Stage 2/3 differences also change uncertainty handling.

## Calibration investigation

`phase4.calibration` evaluates 1,560 runs: raw, global histogram, global correction
capped at raw confidence, and context-specific histograms. Fit uses development
only and excludes poor-depth/camera-motion families, as before. Context buckets
are oracle input labels, not a context classifier. Unseen context uses raw scores.
Validation selects lexicographically by missed-or-late, missed, then false cues
across the three fixed budgets. The selection rule is declared in the script;
it was not preregistered. Held-out results are descriptive and were not used to tune.

Validation totals (late-or-miss / miss / false): raw 50/13/155, global 44/16/99,
capped 51/18/97, context 44/16/108. Stage 2 has 40/2/79. Neither new candidate
improves the hazard-first validation objective. The capped method reduces false
cues at the expense of hazard timing; context conditioning adds no timing benefit.
**No new calibrator or automatic fallback is enabled.** Fixed-template validation
supports retaining a simpler comparator, not a reliable deployment shift detector.

Correctness labels mean synthetic position error ≤0.25 m, not collision probability.
Missing observations have no correctness labels; invalid-motion labels do not
measure velocity correctness; occlusion/intermittency calibration is conditional
on detection survival. Sparse and camera-motion results do not validate a learned
context or shift classifier. Scores are never interpreted as evidence that low
confidence implies safety. There is no learned prioritization or on-device learning.

## Motion compensation

`edge.motion.RGBDMotion` uses bounded ORB features, ratio-test Hamming matching,
previous-depth back-projection and PnP-RANSAC to estimate previous→current camera
coordinates. At least 20 inliers, 60% inlier support, 25% image span in both axes,
median reprojection ≤1.5 px, dt≤0.25 s, translation rate≤3 m/s and rotation
rate≤5 rad/s are engineering gates, not validated cane operating thresholds.
The exported confidence is a support heuristic, not calibrated transform correctness.

For matched object positions, residual velocity is
`(p_current - (R * p_previous + t)) / dt`, in current camera axes. Unknown transforms
reset the coordinate epoch and accumulated origin transform. Only positions in
matching epochs can be compensated. Residuals remain diagnostic: they do not
silently convert the existing camera-motion-unknown tracker into body-relative
TTC or guidance. Synthetic tests cover known camera rotation/translation with
stationary and moving objects, weak texture, insufficient geometry and time gaps.
The recorded replay reports supported transforms without claiming motion accuracy.

## Edge/camera/transport architecture

OAK-D S2 performs stereo and depth alignment once. The prepared host backend uses
DepthAI v3; the adapter accepts injected packets for tests, enforces device identity,
RGB/depth timing ≤20 ms, shape/types, monotonic source/sequence, host age ≤250 ms,
and valid depth coverage. Depth is uint16 millimeters→float meters, zero/out-of-range
unknown; binary validity is not calibrated depth confidence. Output calibration must
be explicitly verified for the chosen resize/undistortion/alignment; raw EEPROM
intrinsics alone are insufficient. Disconnect/timeout/corruption closes the source.
Reconnect requires explicit new acquisition and transport sessions. Append-only
per-frame NPZ/hash/index recording supports bounded-memory replay.

`edge.runtime.EdgeRuntime` reuses depth association, tracker, scene, event estimator,
risk scheduler and five-pattern arbitration. It reaches `PatternHost`→`MockLink`→
compiled C++ firmware→injected motor HAL. The latest-frame queue bounds capacity
and counts overwritten/coalesced frames. The benchmark streams frames sequentially,
so only one is in flight. Sensor/model/time/order failures produce explicit degraded
states and disconnect/stop commands, never an obstacle-free success result.

Inference limits are checked after a synchronous call. A blocked call cannot be
preempted by this supervisor. Target release requires a separate host worker/watchdog
and independent device timer. The software simulation exercises silence and timeout
paths but does not provide a physical stopping guarantee. Bleak GATT I/O is an async
boundary, not an implemented board security stack or a hidden synchronous queue.

Three execution profiles and explicit gates are in `configs/phase4/profiles.json`.
`phase4.diagnostics` records package/model/platform status read-only. Laptop CPU
packages are locked by the existing `uv.lock`; hardware dependencies are deliberately
isolated and not asserted compatible with a target image. See [platform matrix](PLATFORM.md).

## Native firmware and BLE

The controller remains **unselected**; the earlier nRF52840 candidate is not approval.
`firmware/core/wrist.cpp` is C++17 portable logic with an injected drive callback and
C ABI for host tests. It implements the five original masks/timings/priorities,
interruptions, bounded rolling duty storage, amplitude cap, modular expiry, host
lease, pause/battery inhibit, sequence checks, fault latch and disconnect shutdown.
`edge.drivers` implements TCA channel selection, DRV2605L RTP/ERM registers, zero
output and fault checks. It requires verified per-motor voltage registers and a
separate electrical approval; no final wiring or battery design is supplied.

Protocol v1 remains unchanged. Negotiated v2 assigns five pattern IDs and reserved
fields strictly; it cannot be sent to a v1 peripheral. Host allows one pending command,
rejects late ACKs, checks source age even in callbacks, and stops/disconnects on
failure. Firmware uses current-session checks, increasing sequences, exact duplicate
handling, expiry and a 400 ms/1000 ms aggregate-on duty cap. Session IDs must increase
within a controller lifetime; the unimplemented board layer must provision secure
freshness across reboot, bonding and nonce handling. Mock authenticated flags are
not cryptography. See [protocol and firmware specification](WRISTBAND.md).

## Recorded replay, latency and unsuccessful runs

All prior directories are preserved. `phase4_recorded_v1` exposed a real integration
bug: completed short patterns stayed active until 240 ms and the next equal-priority
pattern was rejected. Its 28 rejected subsequent frames are retained. A native
regression test now checks a new equal-priority pattern after 150 ms. Versions 2/3
are intermediate runs; v4 added motor amplitude and fault-latch fixes but exposed duty-limit rejection.
Version 5 distinguishes an explicitly unactuated rate-limited notification from
transport failure: 27 frames remain geometry-degraded and three are wrist-rate-limited.
All 30 frames process; 29 geometric transforms pass heuristic support gates.
Version 6 adds exact pre-run source archives and verifies packaged v2 imports.
Version 7 fixes duty accounting to count the elapsed interval before changing
output, avoiding a one-millisecond undercount at pulse boundaries; an independent
integrated motor-on test verifies the 400ms ceiling. No ceiling was relaxed.
The first run also exposed cold OpenCV import cost. Later runs measure dependency/
model/firmware initialization separately, not silently omit it from the report.

The old analysis-v1 latency figure used a static sample-count label on a failed
input run; it is not used as final evidence. The current analysis derives sample
counts from the input CSV.

The final numerical summary and stage median/p95/p99/max are in
`results/phase4_recorded_v7/{summary.json,latency.csv}`. Compute median/p95/max
is52.31/83.22/126.15ms in that run, excluding recording acquisition;
initialization1372ms is separate. This is not a controlled performance improvement
comparison against Phase3: work, startup scope and laptop load differ. CPU wall-clock compute,
recording acquisition, and virtual transport time are distinct. Detector total
contains preprocessing/inference/decode; risk+scheduling contains its two subtimers;
never add these totals twice. Transport includes serialization and synchronous mock
processing; its ACK timing is not BLE radio latency. No optimization is accepted or
claimed faster without labeled perception and hazard evaluation. See [optimization
and bench plan](VALIDATION.md).

## Reproducibility and preservation

Run commands are in [REPRODUCE.md](REPRODUCE.md). Each output command refuses an
existing directory. `phase4_evidence_v1` freezes source/config/test/manuscript hashes
and result hashes; model/recording provenance remains in Phase 3 manifests. Baseline
snapshots preserve prior Phase 3 manuscript/source and the protected artifact hashes.
Historical result directories were not regenerated in place. No p-values or frame-level
bootstrap are used. Families are fixed synthetic templates and seeds are reused across
conditions; budget comparisons are paired, not independent experimental subjects.

## Readiness and acceptance

| Area | Assessment |
|---|---|
| Software demonstration | Recorded and mock end-to-end demonstrable; guidance explicitly unavailable |
| Hardware integration | Blocked: controller, electrical/EN design, SDK execution, calibration, separation and bench evidence |
| Controlled research | Synthetic diagnostic evaluation ready; independent real hazard annotations and protocol approval missing |
| Thesis submission | Methodology/failure analysis draft available; hardware/effectiveness claims unsupported; supervisor review needed |
| Peer-reviewed publication | Exploratory artifact candidate; novelty replication, independent recordings and human accessibility evidence remain |

The software acceptance evidence covers regression analysis, calibration candidates,
geometric motion tests, injected camera behavior, prepared profile, portable firmware,
mock GATT, native end-to-end replay, deterministic failures and reproducible figures.
**Phase 4 is not an unconditional deployment completion.** Output-specific camera
calibration, actual SDK execution, secure board firmware and independent physical
watchdogs remain open; the target profile is prepared and gated, not validated.

Final local verification: **245 tests passed**; Ruff lint/format passed; the
updated manuscript compiled successfully. The historical 21-entry literature and
result-table source checks passed against the explicit measured commit. The final
recorded run includes an exact source archive matching the current executable tree.
