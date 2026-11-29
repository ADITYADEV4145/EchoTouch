# Experiments and metric definitions

## Current event study

Run evaluate_research.py then analyze_research.py with the locked research extra
(README commands). Protocol: configs/research_engine.json. Exact formulas and rules:
docs/RESEARCH_ENGINE_METHODS.md. Candidates/terms: configs/dataset_manifest.json.
Report: results/research_engine/REPORT.md. The 21 variants replay 200 synthetic
sequences including 100 held-out instances across ten reused templates.

Artifacts preserve raw inputs, labels, decisions, per-step timing, CSV event/cue
metrics, null latencies and hashes. False-cue errors distinguish wrong direction
from no active hazard; missed/late errors retain decision reasons and failed-sensor
exposure. Health status is separate from proximity burden. No real recording is scored.

The event study uses the exact implemented definitions in RESEARCH_ENGINE_METHODS.md.
The planned real-recording metrics below are broader requirements; unknown annotation
intervals need adjudication/exclusions not supported by the fully labeled synthetic
benchmark. Interpret template intervals as synthetic-mixture sensitivity only.
Development-selected alternatives and negative Stage 3 findings must accompany any
claim that C reduces burden. No held-out result was used to retune risk weights.

## Phase 0 reproduction

See README setup. Versioned defaults: `configs/phase0.json`; exact resolutions/hashes
in `uv.lock`. Run `python scripts/verify_phase0.py` through the locked environment:

```sh
uv run --frozen --extra dev python scripts/verify_phase0.py
```

The script writes six JSON reports plus a summary under `results/phase0`. They are
synthetic software observations, not user experiments. Each report preserves inputs'
hash, source hash, environment, configuration, raw schedule timings, events and motor
samples. The script checks approach=40, retreat=21, empty=0, multiple=61 and dropout=0
proximity alerts for 60 frames at 10Hz; these counts follow the fixture definitions.
Noisy results are retained, not used as a scientific endpoint. Dropout must produce
one unknown status and a nonzero status-pulse timeline, rather than a false clear.
The replay report must reproduce the multiple-scene events and input hash.

Timing is `perf_counter_ns` around `schedule()` only; it excludes frame generation,
depth reduction, simulator rendering, OS/device/transport delay and human perception.
It includes the first call and is not a real-time bound. Medians/p95 for short Python
calls are sensitive to instrumentation and host load. Repeated end-to-end profiling
on target hardware is a separate Phase 1/2 task. Do not extrapolate to FPS or battery life.

## Planned evaluation definitions (not yet measured)

| Metric | Definition |
|---|---|
| Alert rate | Proximity events / observed sequence minutes; health counts separate |
| Notification episode | Union of overlapping/touching pulses per motor, reported alongside event counts |
| Redundancy | Additional matched cues for the same hazard and unchanged severity within a prespecified window (proposed 1s; freeze after pilot) |
| Missed hazard | Annotated hazard with no direction-compatible cue from onset through deadline |
| False alert | Proximity cue unmatched to an annotated active hazard; unknown annotation intervals excluded and counted separately |
| Latency | First matched cue start minus annotated onset; misses censored/reported explicitly, never assigned zero |
| Deadline miss | First cue after the required warning deadline, or no cue |
| Detection | Precision/recall and AP at declared IoU and depth localization tolerance; N/A for Phase 0 |
| Scheduler cost | Wall/process time for scheduling, separate from perception and transport |
| Cue recognition | Correct identifications / administered trials, confusion matrix by motor/pattern and participant |
| Power | Measured input watts with instrument, supply, workload, temperature and sampling interval recorded |

Define one-to-one matching for first cues by track/hazard ID and direction; report
additional cues separately as redundancy. A cue compatible with multiple hazards
requires a preregistered association rule. Do not count global status pulses as detected
hazards. Do not equate depth threshold crossings with genuine collision annotations.

Future experiment manifest must include dataset/license/version, split IDs, annotation
version, model weights and digest, preprocessing, calibration, source revision/dirty
state, lock hash, configuration/seed, hardware/OS/runtime, raw outputs and analysis version.
Current reports have no trained model or dataset; those fields are not applicable.

## Phase 6 connected-board RGB diagnostics

See [implementation and adverse outcomes](docs/phase6/IMPLEMENTATION_REPORT.md).
Real capture and inference are separate measurements: final capture5353 frames in
180.12s (30.052 streaming FPS); actual CPU live perception213 frames in20.14s
(10.57 pipeline FPS), with bounded application drops. A user-confirmed physical
Astra removal recovered after14.524s including unplug/backoff. Private45-frame
RGB recording/replay preserved original metadata and all depth decisions abstained.
No independent event labels, accuracy scores, motor latency or participant outcomes
were produced. Full image-free diagnostics/CSV/figure and source hashes are under
docs/phase6/evidence. Original synthetic results remain unchanged.

## Phase 7 CPU model and RGB diagnostic experiments

Actual paired Nano/Tiny FP32 inference on the same45 private Astra frames,1/2
threads; all input frame IDs/hashes matched. Actual180s Nano2 live run produced2199
RGB observations,12.207/s, inference P50/P9939.16/50.25ms and zero confirmed live
tracks. Recorded-input/output replay retains one ID across37 estimated detections;
no ID/box labels establish accuracy. Tiny1 live deadline fails and safely reports
unavailable perception while camera continues.27 transformed-recording stress
frames are a separate evidence class. Preserve both successful and unsuccessful
runs; full report/data/figures:docs/phase7/IMPLEMENTATION_REPORT.md. No hazards,
distance, physical motor latency or user outcomes were validated.

## Phase 8 hazard intelligence

Reproduce with python -m phase8.evaluate, analyze and benchmark in the locked
environment; commands and exact environments are in docs/phase8/REPRODUCE.md.
results/phase8_initial_v1 preserves original640 configurations; phase8_synthetic_v1
contains720 including that subset. There are80 inputs,40 heldout sequences/32episodes,
nine methods and four heldout seed blocks. Policy hash is fixed. Post-hoc same-score
control and compound Stage2 reference are explicitly distinguished. Gated4misses+
19late vs same-score0misses+23late, false9vs15; no safety benefit. Original adverse
historical23vs20 remains separate. Host/board labels/events/outcomes reproduce;
input byte hashes do not. Actual real-RGB trials verify abstention only. No model
weights, real recordings or private full traces are redistributed.

## Phase 9 software/firmware verification

371 tests pass/3 actual-camera skips;1,170 historical outcomes and30-frame recorded
native-v2/mock replay reproduced. Target compile matrix includes USB/BLE dry builds,
no-actuation HAL fixture and required rejection of unapproved physical builds.
results/phase9_software_v1 contains source/lock manifests, code-only source archive,
200 native +200 PTY status RTTs,20 warmups each; no physical output. Final native
median/P990.015792/0.051085ms, PTY2.547417/3.415882ms. Earlier contended software
summaries are retained and not claimed controlled optimization comparisons. Actual
USB MCU, BLE, motor latency, power and participant metrics remain NOT TESTED.

## Phase 10 integrated diagnostic replay

results/phase10_integrated_v1 stores40 canonical synthetic measurement frames,
source/config/lock archive, native command/ACK trace, exact replay digests and12 fault
case summaries. Baseline/replay+faults are14 configurations of one shared template,
not560 independent inputs. No latent labels enter the coordinator. Three accepted
native commands and matching logical replay are software evidence, not vibration.
Source-matched actual CPU processing of30 prior recorded pairs stays metric-output
gated; real images/detection traces remain private. Fault detection/software CPU
latencies and logger residence are labeled; physical latency fields null. New ADB
smoke NOT TESTED, no target. Details and commands:docs/phase10/IMPLEMENTATION_REPORT.md.

## Phase 11 depth architecture checks

results/phase11_depth_v3 freezes final package/config/lock/analytic fixtures. Six analytic
range frames pass declared scale and reject a doubled-scale control;16-frame temporal
scenario tests far-outlier, dropout and close-step policies. Earlier source versions1/2 are retained.
Actual prior TUM30-pair raw replay preserves separate timestamps: all30 approximate;
11 ambiguous ROI refusals,17 mixture refusals,2 unqualified numeric estimates;0 metric
hazard candidates. One correlated development recording has no independent range/hazard
labels. No p-values or physical improvement claim.434 full tests/4 hardware skips,
Phase0/1170 historical outcomes/936 rows and existing runtime/native/CPU replay pass.
Details:docs/phase11/IMPLEMENTATION_REPORT.md and DATASETS_AND_REPRODUCE.md.

## Phase12 controlled software study and profiles

Final phase12_study_v5/replay_v5:90 serialized synthetic sequences,10 methods,900
configurations;50 held-out sequences from5 blocks/40 hazards per method. Earlier
versions are the same instances, not more independent trials. Exact logical/input/
label/episode replay matches; CPU timings excluded. All missed/late/false outcomes
and exploratory block intervals reported. Phase12 profile_v2 records200 post-warmup
128-candidate CPU samples (P50/P99 4.908/7.676ms) and30 actual pinned-model recorded
stage samples. components_v2 records16-object tracking/scoring/scheduling; initial
component harness failed before measurement and is retained. No physical timing,
CVE-freedom, target WCET or participant-benefit inference. Full report:docs/phase12.

## Phase14 — calibration correctness controls

results/phase14_analytic_v4 contains20 exact synthetic plane observations at five ranges,
9 negative controls, candidate mount/clock controls, CSV/JSON and frozen source. Analysis
SVG/PNG is floating-point residual only. No real physical observations; separate
phase14_physical_empty_v1 reports BLOCKED_NO_OBSERVATIONS with null metrics. Tests
exercise simulated physical-shaped input solely for statistics correctness; those fixtures
are never exported as physical measurements. Details:docs/phase14/IMPLEMENTATION_REPORT.md.

## Phase15 — wearable software and compile controls

Native and POSIX PTY status RTT use20 warmup+200 measured requests/path with outputs
off, one host session, no USB MCU/radio/motor. Raw CSV/frozen code and final source hashes
are in results/phase15_transport_release; builds/tests have separate scoped receipts
in docs/phase15/evidence. No optimization or physical timing claim. Full physical test
matrix is NOT TESTED; no board flashed and no circuit energized.

## Phase16 — unified integration controls

Same40 synthetic frames produce3 v4 native pattern ACKs; exact equivalent-input/policy/
operator/feedback comparison passes.17 scripted fault/config controls distinguish
actual software protocol faults from health/resource flags. Actual30-pair recorded CPU
run yields198 detection/351 track observations,0 qualified metric commands; dependent
frame counts are not accuracy. Public software traces/CSV/figure/source and private raw
real traces are separately scoped in docs/phase16/IMPLEMENTATION_REPORT.md. All new
hardware/physical timing gates NOT TESTED by user request.

## Phase17 reliability controls

Six analytic controls use explicitly synthetic mass/power/ACK/thermal values and retain
expected blocked/incomplete cases. Actual host recorded30-frame diagnostic endurance
rehearsal rejects a requested60s span; a shutdown-race failure was retained/fixed.
Public scoped evidence:results/phase17_software; physical trials0. No host/recorded
measurement is relabeled as fresh VENTUNO, BLE or mechanical validation.

## Phase18 frozen-protocol replication

Design9a5fad8 and tested infrastructure f94512b precede2400 runs/240 sequences.
Heldout200 sequences in20 seed blocks,160 hazard episodes/method. Full serialized
replay matches inputs/labels/episodes/logical outputs. Negative tradeoffs, block effects,
calibration shift, sensitivity and1359 inferred failure cases are preserved. Primary
source/archive:results/phase18_study_v1; final analysis/report/figures v2. No real/
physical/user success is inferred; see docs/phase18/IMPLEMENTATION_REPORT.md.

## Phase19 software assurance

503 role/state/fault cases,6 compiled native controls and4 nonphysical release runs;
full685 pass/4 hardware skips,52 new cases. Existing40-frame/3-pattern-ACK and17 runtime
fault controls,30 unannotated recorded pairs and1170 historical comparisons reproduce.
No physical/user outcome. Public data:results/phase19_verification; source/evidence
matrix/bundle separately scoped in docs/phase19/IMPLEMENTATION_REPORT.md.
