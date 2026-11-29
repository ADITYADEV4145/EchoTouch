# Progress — spatial research engine and Phase 0 history

## Phase 3 deterministic integration (2026-11-03)

Step 0 reproduced existing tests and identified missing real inference/recording/
simulator prerequisites. Added pinned YOLOX-Nano CPU inference, hash-checked TUM PNG
streaming, typed current-view scene/occupancy/history, camera-motion inhibition,
observed/predicted/uncertain/failure events, conditional unavailable guidance,
explicit bounded preferences and an interruptible five-pattern virtual language.
Real 30-frame development smoke: 198 estimated detections,154 usable depth/object
observations; A/B/C deliver12/5/12 virtual patterns; all30 guidance states unavailable.
No detection/hazard accuracy, physical actuation or VENTUNO performance is inferred.

Separate common-ceiling study:130 synthetic sequences,3120 runs, eight variants and
2/4/8 patterns per8s. At ceiling4, A/B/C missed-or-late35/35/23 of40; Stage2 has20.
C uses39 health patterns vs Stage2's5. Calibration worsens in withheld poor-depth
and camera-motion families. New results live in results/phase3_synthetic_v1; original
study/audit evidence remains unchanged. Final figures and metrics are under
results/phase3_synthetic_v2 after correcting overlapping labels; v1 remains intact.
Relevance labels do not justify learned D.

207 local tests pass, including actual-model/real-frame smoke and injected integrity
failure handling; lint/format checks pass. Historical manuscript tables/exports and
Phase0 replay verify with the original measured commit. New manuscript supplement
and methods document the extension separately. See docs/phase3/IMPLEMENTATION_REPORT.md
for acceptance, measurements, failure cases and remaining gates. No commits/pushes:
the Phase3 directive overrides earlier automatic-commit instructions.
## Phase 2B increment 1 (2026-11-03)

Added `echotouch.vision` for registered axial-depth geometry, explicit ambiguous/
missing box depth, bounded conservative IoU tracking and risk-engine snapshots.
Unknown camera motion never enables TTC; independently verified stationary motion
needs repeated consistent observations. Missing/source-failed intervals break motion
history. All 178 tests pass, including 20 new synthetic geometry/tracking contracts.
Ruff, seven replay checks, historical manuscript verification and transport demo pass.
Local 320×240/ten-box post-detection median/p95 1.126/1.217 ms excludes model inference.
No real recordings, trained detector, segmentation or hardware were evaluated.

Verified official YOLOX Nano/Tiny and Torchvision LR-ASPP candidate documentation;
no weights/runtime acquired. New dataset supplement, methodology addendum and claims
ledger keep synthetic evidence and remaining gates explicit. Phase 2B is partial;
next is pinned pretrained inference and permitted recorded-data validation. No push.

## Phase 2A correctness (2026-11-03)

Completed four scoped fixes after 23 failing regression cases (four controls passed):
strict motion/ID fields, deadline-aware ACK admission with queued STOP, explicit
source-health recovery, and local support for sector depth. Complete suite: 158 pass;
Ruff, offline lock and dependencies pass. Seven Phase 0 replay checks pass in fresh
output. Full 4200-run CI-equivalent replay has equal non-timing metrics; transport
normal-case trace matches. Historical artifacts remain unchanged. Depth reduction
640×480 local CPU median/p95 21.154/22.221 ms excludes inference and is not target
hardware evidence. See docs/phase2/PHASE2A_REPORT.md for tests, measurements and limits.

New user directive supersedes chest mounting with a proposed upper-cane enclosure,
retains submitted hardware/quantities, prohibits unapproved additions and pushes.
No mounting, radio, motor, cane or human validation exists. Proceed to 2B incrementally.

## Research/engineering audit (2026-11-03)

Audited baseline 0e42db3 with source inspection, synthetic adversarial probes and
primary-source rechecks. Reproduced 4200 runs and all checked non-timing metrics/
analysis tables in a separate ignored output directory; original evidence is intact.
129 local tests, Ruff, offline lock and installed-package checks pass. Read-only
GitHub records now verify both baseline workflows, including Python 3.11–3.14.
The report distinguishes critical physical-integration gates from high/medium
method/interface gaps; malformed motion flags and delayed ACK freshness gaps are
reproduced, not fixed. No code/config/result was altered to improve findings.
This same-assistant audit is not independent human review. See docs/audit/ and audit/.

## Qualcomm deployment track — Phase A (2026-11-03)

Completed official-document compatibility research and an integration plan separate
from the research engine. No physical compatibility is established. Current Arduino
datasheet body-separation instructions block chest mounting pending clarification;
Debian availability, Bluetooth version and power tables contain source conflicts.
The matrix identifies runtime, DepthAI ABI/USB and BLE bench gates. Phase B compute allocation and Phase C optimization/measurement protocols are
documented. These are designs, not validated runtime or model results; paired
accuracy, latency, memory, power and thermal experiments remain unperformed.

## Deployment Phase D — software-only wristband transport (2026-11-03)

Added separate command/ACK wire records, virtual-clock host/wrist model, one-hot
I²C log, pulse expiry, communication/source watchdog models, pause/mode/battery
lockout, driver-fault latch, duty/off-time limits and bounded retry/reconnect policy.
49 fault-injection tests pass; mock trace explicitly contains no physical evidence.
Real GATT, pairing, clock estimation, status encoding, firmware and motors remain
unimplemented. The measured research source and lock still match their hashes.

## Deployment Phase E — provisional mechanical/power planning (2026-11-03)

Inspected manufacturer camera STL bounds and associated STEP millimeter declarations;
archived source hashes and unit caveats. Added a gated OpenSCAD envelope concept and
connector/optical/thermal/power fit checklist. No CAD assembly, physical dimensions,
mass, runtime or skin-side thermal claim is validated. Full board/fan height remains
unknown and the manufacturer body-separation gate remains open.

## Deployment Phase F — verification materials (2026-11-03)

Added an 11-category physical test plan, unrun ledger, provenance/criteria validator
and external latency/power/thermal CSV analysis. No device acquisition or physical
pass is claimed. Original 58 plus 71 deployment tests pass (129 total); Ruff passes.
The virtual trace reproduces exactly. Phase 0 replay verification ran in a temporary
output directory, and research source/lock/artifact checks remain unchanged.
Separate deployment CI is defined but remote execution is not claimed.

## Literature and manuscript extension (2026-11-03)

Completed a structured rapid scoping review with 21 detailed paper records (20
verified peer-reviewed records and one identified preprint), extraction CSV/Markdown,
comparison matrix, search/access log and a narrowed claims ledger. This is singly
extracted and access-limited, not an exhaustive systematic review. Prior tactile
filtering and uncertainty-aware preference learning limit broad novelty claims.

Created a venue-neutral LaTeX manuscript, reusable references, supplementary methods
and an experimental protocol separating the completed synthetic study from planned
recorded-data, bench and participant evaluations. Tables regenerate from verified
measurement artifacts. Built-in LaTeX compilation succeeded. The source documents
the evaluated quadratic stale-check complexity without changing measured code.
Official venue requirements/deadlines and unresolved publisher-access checks are in
docs/PUBLICATION_PLAN.md. The local review ZIP verifies 106 files against its manifest;
58 tests and Ruff lint/format checks pass. Standalone PDF export/visual inspection
remain open after a compiler dependency download stalled and was cancelled.
No submission, public release or human evaluation occurred.

## Current research-engine extension (2026-11-02)

Implemented typed metric Track/Snapshot/Cue contracts, geometric collision-entry/
closest-approach diagnostics, interpretable risk, A threshold, B fixed class/distance
priority and C staged context/uncertainty/history scheduling. C includes hysteresis,
cooldown, escalation, capacity, same-sector combination, renewed eligibility on
deferral and stale rejection. Runtime modules cannot receive Hazard labels.

Added ten deterministic scenario families with separate future-truth labels, disjoint
development/validation/held-out seeds, a frozen five-bin observation-reliability table,
normalized JSONL replay, event metrics with true-direction matching, baseline sweeps,
ten feature ablations and stage comparisons. The 200-sequence study runs 21 variants
(4200 runs), including 100 held-out sequences. Every algorithm sees the same input hash.

Deliverables: configs/research_engine.json, configs/dataset_manifest.json, CSV metrics/
error tables, compressed raw inputs/labels/decisions, model/evaluation/analysis
provenance, six PNG/PDF figures, exact mathematical methods, and manuscript/methodology.md.
Reproduction commands are in README; analysis is separate from evaluation.

Current synthetic result: default A/B/C missed-or-late counts are 61/62/45; cue rates
163.65/64.42/29.93 per minute. C misses one hazard, A none, B two. The development-
selected 3m A has only 21 missed-or-late hazards at 265.95 cues/min. Stage 2 has 39
missed-or-late hazards versus Stage 3's 45 despite better aggregate calibration Brier
after fitting. These are tradeoffs and adverse results, not a proven adaptive benefit.
No risk weights were retuned after held-out inspection. Personalization is unimplemented.

Local validation: 58 tests, Ruff checks and formatting, repeated small-study metric
reproduction, the full 4200-run study and analysis, plus Phase 0 replay verification.
PNG figures were inspected for layout. Initial test/lint issues were corrected: a
hysteresis test incorrectly expected active state beyond its freshness TTL; that
fixture now tests within TTL. Timing outputs vary by host load; decision metrics and
input/model hashes reproduce. Remote matrix CI is defined but unexecuted.

Dataset research used primary pages via TinyFish. Current TUM terms explicitly state
CC BY 4.0 with exceptions; depth units/registration/zero-invalid are documented.
NYU/Washington grants were not found in retrieved primary text; JRDB site-level
license scope/archive agreement remains provisional. All remain unacquired candidates.
No real-data scheduler metrics, trained perception, actual tracker, BLE output, human
recognition, power, enclosure validation or clinical evidence exists.

Next: independently annotate licensed real sequences with uncertainty/visibility
handling, improve poor-depth/failure behavior, compare a literature-derived filter
and matched-budget baselines, and verify context/motion estimates before considering
a learned policy. The Stage 4/5 data/shift/rollback requirements are documented in
docs/RESEARCH_ENGINE_METHODS.md. Human trials and wearable integration retain all gates.

## Phase 0 historical record

Development date: 2026-11-02, America/Chicago. Machine reports are timestamped in UTC.

## Repository and environment audit

Initial workspace was empty, with no repository, project files, tests or local
AGENTS.md. The user's supplied project directive and TinyFish instructions apply.
Git was initialized; no remote or commit was created. No hardware connection was
verified. The target platforms remain user-specified plans.

Host: macOS 26.5 arm64. Default Python was 3.14.3; installed Python 3.12.9 was
selected for `.venv`. uv and pytest executables were already available, but the
project uses its own locked dependencies. Global uv cache access and initial PyPI
network requests failed under the sandbox. A workspace-local cache and authorized
PyPI download resolved environment setup; no system package installation was needed.

Installed locked test environment: Python 3.12.9, NumPy 2.5.4, pytest 9.2.0,
Ruff 0.17.3 (full resolution in uv.lock). Linux/Python 3.11–3.14 CI is defined
but has not run on a remote service. Broad environment compatibility is unverified.

## Implemented

- Registered RGB-D Frame and source protocol with validation and NPZ save/replay.
- Seeded approach, retreat, empty, multiple, missing-depth and noisy sector fixtures;
  separate evaluation truth, excluded from runtime messages.
- Depth-only sector reduction and threshold system A, without hidden adaptation.
- Separate sensor-unknown/recovered events and experimental unknown pulse pattern.
- Four independent logical motor channels, timed pulse encoding, expiry and overlap.
- CLI with structured JSON, raw events/timings, config/environment/input/source provenance.
- Locked environment, unit/integration tests, lint/format checks, CI definition and
  fixture verification script with archived raw reports.
- Architecture, hardware evidence, research/experiment plans, decisions, limitations,
  initial primary-source review, manuscript framework and detailed Phase 1 plan.

## Verification

Executed locally in `.venv`:

```sh
.venv/bin/pytest -q
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/python scripts/verify_phase0.py
```

23 tests passed. Initial formatting/lint checks found long lines and formatting
differences; these were corrected and the checks then passed. Tests include invalid
depth, confidence/shape validation, coverage, exact threshold timing, motor mapping,
expiry, deterministic generation, replay round trip and reversed timestamps.

Seven 60-frame runs passed fixture/replay checks; details and raw timings are in
[results/phase0/summary.json](results/phase0/summary.json). Proximity event counts:
approach 40, retreat 21, empty 0, multiple 61, dropout 0, noisy 41 and replay 61.
Dropout generated one health event and eight logical pulses. Replay matched the
multiple-scene input hash and complete alert/status/pulse lists.

Scheduler-only timings are archived as raw nanosecond samples and descriptive
median/p95. These are short local software timings; no end-to-end deadline, device
speed, hazard recall, recognition accuracy or power was measured. Noise produced
an extra early threshold event in this fixture, illustrating the minimum-depth
baseline's outlier sensitivity, not a validated robustness finding.

## Evidence and open gates

Official Arduino documentation establishes board size, active cooling, power inputs
and documented Bluetooth. It does not establish EchoTouch BLE/model compatibility,
battery life or acceptable chest mounting. OAK depth range/power is documented;
exact assembled geometry remains unverified. No electronics or enclosure is finalized.

The initial review found direct prior work on overload, obstacle filtering and priority.
The novelty claim must be narrowed and checked further. No experimental contribution
or user benefit is established by the current work.

Everything executed is software simulation or replay of synthetic data. Camera
integration, metric tracking, physical wristband/transport, real-time failure handling,
power and thermals require later implementation and device validation. Human study
design requires collaborators and appropriate institutional ethics/IRB determination.

## Next phase

Follow [docs/PHASE1_PLAN.md](docs/PHASE1_PLAN.md), starting with independently defined
hazard annotations, frozen replay/metric contracts, fixed-priority/literature-derived
comparators and a tested interpretable candidate scheduler. Keep hardware bench
feasibility and expanded literature review as explicit gates before wearable claims.


## Phase 4 software preparation — 2026-11-03

- Baseline 207 tests verified; final suite 245 passed, including portable C++ core.
- 1,170 prior runs exactly reproduced; 936 per-event records and 574 non-timely
  event/system/budget records attributed without pretending upstream CV was measured.
- 1,560 calibration-candidate runs preserve adverse outcomes; no new policy enabled.
- Final recorded v7: 30 frames, 29 geometrically supported transforms (not validated
  motion accuracy), all guidance unavailable; three explicit wrist duty refusals.
- Injected DepthAI/driver/BLE tests; isolated SDK3.11 API/timestamp probe only.
- Native patterns, bounded queue, stale/fault/disconnect/late-ACK checks and figures.
- Manuscript supplement and historical-main preservation; source/result hashes frozen.
- Target execution, wrist controller/security/timers, real motor profiles/EN circuit,
  camera calibration, independent labels, CAD/thermal/power and >=20cm separation
  remain gates. No Phase4 commit or push authorized or performed.

## Phase 5 software completion / hardware handoff (2026-11-03)

Implemented exact Astra Pro acquisition interfaces, calibration-gated fusion,
bounded live/replay processing, shared dashboard, hashed raw recording, source
archives and virtual-only UNO Q USB protocol. Recorded RGB-D smoke:30 frames and
198 detections; actual UNO100 USB ACKs median1.1543ms. Native RGB79-frame probe
succeeded; later live EOF and other failures retained. No Astra depth, motor
activation or safe-navigation claim. Final suite269 tests includes deployment
tests; default pytest discovery now covers both directories. Lint/format, loopback
HTTP/pixel/recording and vendor-header syntax checks pass; manuscript compiles.
Hardware integration, sustained actual streams/registration, MCU bridge/electrical
cutoff, independent labels and power/thermal/mechanical work remain. Full handoff:
docs/phase5/SOFTWARE_HANDOFF.md. Latest AGENTS instructions authorize commits/sync
using the configured human identity; earlier no-commit notes are historical.

## Phase 5A inventory refresh and lab preparation (2026-11-03)

Rechecked Phase4 artifacts against the new directive. Their reported counts are
supported, but the no-commit status is historical: d9b1906 already synchronized
the software/evidence. New HARDWARE_INVENTORY, COMPATIBILITY_MATRIX and
BRINGUP_CHECKLIST distinguish prior device tests from current access. Fresh
unsandboxed USB scan and ADB list contain no test devices; user will reconnect in
the lab tomorrow. Exact PCB revisions, firmware, complete driver quantity and
physical power remain unverified. New directive text stops during Phase5B; remaining
sections requested. No circuit, image, MCU firmware or physical output changed.

## Phase 6 — connected-board live Astra RGB (2026-11-27 local session)

Extended the existing UVC/Observation/LivePipeline/recorder/dashboard boundaries;
no replacement app. Strict Astra index0 identity, isolated OpenCV deadlines,
acknowledged shared-memory RGB transport, bounded latest queue, seven-state
recovery, structured CPU/RSS/FPS diagnostics and explicit recording retention.
RGB-only distance decisions abstain and never arm/send UNO patterns.

Measured baseline269 local /267+2 optional board skips. Final295 local tests pass
with2 explicit hardware skips; board293 pass with4 hardware/optional-TUM skips.
Both separately opted-in real-camera tests pass. Ruff/format and JS syntax pass;
Phase0 and all1170 historical runs reproduce. The original board checkout remains
clean and no UVC worker remains after shutdown.

Actual final uninterrupted capture:5353 RGB frames/180.12s,30.052 streaming FPS,
zero failures/application drops, bounded memory plateau in the final30 samples.
The user physically unplugged/reconnected Astra during a separate180s diagnostic;
missing-path/unavailable states and14.524s fault-to-fresh recovery were measured.
Real CPU perception:213 frames/20.14s,10.57 pipeline FPS,331 application drops;
45 privately recorded frames replayed with exact timing/order/hash checks. Final
source-matched live smoke:37 frames, zero errors. No accuracy or exposure-latency
claim. Initial19.19 FPS implementation and intermediate19.22 FPS run retained.

Full evidence, PASS/NOT TESTED gates and limitations:
docs/phase6/IMPLEMENTATION_REPORT.md; reproduction:docs/phase6/BRINGUP.md.
Actual depth/registration, MCU/electrical/physical motors/BLE, accelerator,
power/thermal/endurance/CAD and participant evaluation remain open. Phase6
validates the RGB acquisition/virtual-processing scope, not the complete wearable.

## Phase 7 — real RGB inference, image tracking and faults (2026-11-27–28)

Local295-test baseline rerun. Extended existing YOLOX adapter, Tracker/BoxObservation,
LivePipeline/run and dashboard; retained metric scene/schedulers and Phase6 capture.
Added explicit provider/config/checksum/contracts, bounded persistent inference
process, replay output alignment, RGB v1 schema, conservative image tracking and
separate relative image-flow diagnostics. RGB metrics remain null; physical output
is disabled. Model failure degrades perception while camera acquisition continues.

Final315 local tests pass (3 real-device skips);313 board tests pass (5 hardware/
optional-TUM skips). Two actual camera tests and one actual inference-worker-loss
test pass separately. Lint/format/JS syntax, Phase0 and1170 historical runs pass.
No models, private RGB or private detection traces are committed.

Actual board CPU/Azure providers only, no QNN. Matched45-frame Nano/Tiny tests:
Nano1/2 inference median65.68/38.84ms; Tiny1/2 median239.05/133.37ms. Actual
Nano2 live180s:2199 observations,12.207/s; inference P50/P9939.16/50.25ms,
no camera/inference faults, bounded queue with3152 application drops. One real
recorded identity spans37 estimated detections, but live run has zero confirmed
tracks and no independent accuracy labels. Interim105-frame live
smoke passes; final persistent release processes81 frames after compatibility fixes. Tiny1 deadline failure preserved and corrected CLI now exits2 with
perception_success false; capture continues. Unavailable QNN request fails explicitly.
27 actual-model transformed-recording stress frames keep safety gates; not natural
condition accuracy tests. Memory/thermal telemetry is finite and unqualified.

Implementation, source/evidence manifests, acceptance gates, limitations and exact
commands:docs/phase7/IMPLEMENTATION_REPORT.md, MODELS.md and REPRODUCE.md.
Depth/registration, physical electronics, QNN/quantization, independent annotations,
endurance and participant validation remain open. Original board checkout untouched;
no owned inference/camera processes remain.

Phase7 final compatibility review restores detector-free registered preview and
omits stale inference timing on failed rows. Final315 local /313 board tests pass.
Persistent release: /home/arduino/projects/EchoTouch-phase7-1700924dce20, source
digest1700924dce208376367d07ae6bab400663e20681ada5e7c0c9f1c8e523649346.
Its81-frame real RGB smoke passes; startup remains manual, physical output disabled.

## Phase 8 — hazard evidence and virtual delivery (2026-11-28)

Extended existing A/B/C, risk assessor and virtual wrist rather than rebuilding them.
Added bounded temporal evidence, explicit measurement/availability gates, versioned
weights, distinct intent priorities, virtual ACK/expiry/cancellation/duty and complete
input-to-decision traces; additive live/dashboard diagnostics preserve legacy paths.
RGB never obtains scale or physical output.

Local315-test baseline and final338 passed/3 hardware skips; board336 passed/5
hardware/optional-asset skips. Phase0 and1,170 historical outcomes/936 event records
reproduce. Nine settings on80 synthetic sequences produce720 unique configuration
runs. The original640 are a subset, not extra independent trials. Post-hoc same-score
control disclosed; no policy tuning. Gating changes four late episodes into complete
misses (same23 composite total), while false cues fall15→9. No safety benefit claimed.

Actual board81-frame RGB live +45-frame replay abstain throughout; final persistent
release76-frame smoke passes. Source-matched128-candidate CPU P50/P9919.314/29.981ms.
Host/board labels/events/non-timing outcomes match; regenerated input hashes FAIL
bitwise portability (max difference4.44e-16). Do not hide that qualification.

Persistent release /home/arduino/projects/EchoTouch-phase8-80267aeb7685; manual start,
physical output false, original checkout clean, no owned camera/inference jobs remain.
Docs: docs/phase8/IMPLEMENTATION_REPORT.md, AUDIT.md, METHODS.md, REPRODUCE.md and
machine-readable acceptance. Real depth/registration, physical delivery/electronics,
independent labels, fairness guarantees, serialized cross-platform inputs, power/
thermal/endurance and participant evidence remain open.

## Phase 9 — wearable software and compile validation (2026-11-28)

User explicitly deferred wearable hardware; no connection, flashing, pairing or
motor power claimed/performed. Audited/reused existing native Wrist/v2 timing/duty,
kept v1/v2/UNO virtual support and Phase8 unchanged. New v3 CRC40-byte record,
boot/session/freshness/ACK/fault/buttons, bounded host and MCU queues, explicit enable,
startup/duty/cooldown/STOP and two-button long/both/stuck lockout. Added native/USB CDC/
secured-BLE adapters and read-only/operator-gated diagnostic CLI.

Baseline338+3 rerun; final371 passed/3 actual-camera skips. Ruff/format,Phase0,
1170 historical outcomes/936 rows and30-frame recorded native-v2/mock-BLE replay
pass;3 duty refusals retained. Actual XIAO target compilation passes USB/BLE dry-run
and no-actuation HAL fixture; unapproved physical build fails as required. Core1.1.12,
CLI1.6.0, C++17 pinned; no binary uploaded. Software RTT:200 measured exchanges/path,
native median0.015792ms, PTY serial2.547417ms; no actual USB/BLE/motor timing.

Exact report/acceptance:docs/phase9/IMPLEMENTATION_REPORT.md and evidence/acceptance.json.
Source digestcea3a018f36def642edbe3414c540b8b2813088b37e4900db43771e8718335b0.
Main hardware blocker: actual DRV2605L EN/cutoff access, four-driver inventory and
approved motor profile/power remain unresolved. Software is ready for qualified
bench bring-up, not physical wearable validation. Add hardware and obtain explicit
operator authorization before flash/one-motor tests. No automatic hazard-to-motor route.

## Phase 10 — unified diagnostic coordinator (2026-11-28)

Started48c2895, clean;371+3 baseline rerun. Added config-selected coordination behind
existing echotouch.run, strict typed modes/metadata/config, central health/safety,
explicit activation, native v3 ACK feedback, bounded process logging/drop identities,
loopback read-only diagnostics, canonical replay and fault harness. Reused existing
capture/inference/tracking/risk/scheduler/firmware. Physical guidance is unreachable.
Fixed native post-close use-after-free exposed by cleanup tests; shutdown continues
through individual close errors and preserves existing output directories.

Final410 pass/4 hardware skips, loopback actually tested; Ruff/format/JS/Phase0 and
1170 historical outcomes/936 records pass. Synthetic40-frame baseline has3 native
ACKs; exact serialized replay matches input/logical digests. Twelve fault cases have
explicit outcomes, no physical guidance. These14 configurations reuse one input
template/seed and are not560 independent recordings. Actual prior TUM/model30-frame
CPU replay succeeds; no native/physical commands. Peak RSS is not a stability study.

Source digest3d1b4e873f7a82cf05ba53206cb0306d0bb151daeb6dfabb833db8eac9120a40.
Fresh ADB scan0 targets: Phase10 live board/camera smoke NOT TESTED; opt-in test and
commands supplied. Wearables/electrical/physical timing and long-duration qualification
remain open. Exact evidence:docs/phase10/IMPLEMENTATION_REPORT.md and acceptance.json.
No flash, physical motor output, new labels or claimed safety/scientific improvement.

## Phase 11 — depth API, calibration and offline fusion (2026-11-28)

Started d1b3189, clean;410+4 baseline. Added strict raw-unit/frame metadata, owned stride
validation, lifecycle/source protocol and unavailable/synthetic/recorded/existing Astra
adapters. OpenNI initialization/read isolated with deadlines. One-use bounded pairing
preserves named clocks, offsets/uncertainty/expiry and approximate/unpaired states.
Calibration supports distortion/extrinsics/version/domain/mount checks and candidate
checkerboard/stereo/range/held-out reports. Robust ROI uncertainty and bounded distance
filtering feed existing tracks/evidence offline; no monocular scale or ground/cane pose.

24 added depth tests;434 full pass/4 hardware skips, Ruff/format,Phase0 and1170 historical
comparisons/936 records reproduce. Existing native/fault/frozen replay and30-frame CPU
perception pass. New6-plane/16-frame analytic controls pass; doubled-scale control fails.
Actual prior30 TUM pairs all approximately synchronized,0 qualified metric hazards.
Preserve negative ROI outcomes and initial/final source snapshots. No independent labels,
statistical superiority, live-depth/physical accuracy, hardware output or participant claim.

Final source digestb845b2be7bc26daa890dfbd4a21fb048560d068ea33ecc6d6cce363f48eb1d80.
Docs:docs/phase11/IMPLEMENTATION_REPORT.md, DEPTH_API.md, CALIBRATION_AND_METHODS.md,
DATASETS_AND_REPRODUCE.md and BRINGUP.md. Live qualification intentionally unavailable,
existing runtime untouched; Astra driver timeout and genuine physical gates remain open.
No flash or motors. Next step is actual sensor-driver resolution and independent
units/alignment/clock/mount/latency evidence, then reviewed runtime qualification.

## Phase12 — verified experimental software release (2026-11-28)

Base d7ef0b4. Baseline433+5 (sandbox loopback skip); final452+4 with loopback exercised,
Ruff/format/dependency compatibility pass. Audited83 upstream entries; final116-entry
matrix keeps63 PASS/35 NOT TESTED/4 FAIL/14 BLOCKED with scope/evidence/owner. Strict
shared JSON parsing, bounded replay reads and private0700 runtime outputs preserve
interfaces. Manual annotation/reference/review/disagreement and session-leakage tools
added, no real labels invented. Public frozen study/metrics/trace/dashboard, stage
profiles, headless preflight/launcher and uninstalled least-privilege service template.

Ten methods/90 same-input synthetic sequences=900 configurations,40 held-out hazards
per method over5 reused-template blocks. Gated6 misses/26 late vs fixed-risk4/22; no
safety improvement. NumPy/Python scalar replay mismatch fixed by primitive decoding
without rounding; final exact replay passes, previous versions/failures retained.
1170 historical comparisons/936 records, Phase0,12 native runtime faults and30 real
recorded-model pairs reproduce. Four pinned MCU compile cases pass incl expected
physical-build refusal, no upload. UBSan100 software boots/10000 malformed packets
pass; ASan runtime stalled, NOT TESTED. ADB0 devices, target/service/HIL not tested.

Host128-candidate CPU P50/P994.908/7.676ms; physical quantities null.20-page manuscript
supplement builds and final page visually checked. Release source snapshot
7f022622e9af75dcdc448427b9aa38fa2c524c5ed285bcc966e86315d72cc96f; experiment
archives bind their actual differing source snapshots/Git dirty states. Hardware depth,
registration, motor cutoff, radio, power/thermal/endurance, independent real labels,
unknown vulnerability/target-security assurance and human/ethics gates remain open. No service installation,
flash, motor power or participant validation. See docs/phase12/IMPLEMENTATION_REPORT.md.

Phase12 final security review found42 advisory reports for Pillow12.3.0. Updated
only Pillow constraint/lock to13.0.0;452+4 tests and actual recorded/model/depth replay
pass. Repeated pip-audit2.10.1 on25 third-party packages finds0 known advisories/0 skips.
V5 logical outcomes match pre-patch V4 exactly. Historical vulnerable snapshots/scan
are retained for research, not deployment. Current release source
7f022622e9af75dcdc448427b9aa38fa2c524c5ed285bcc966e86315d72cc96f.

Phase12 CI follow-up e840c24 fixes inherited shallow-history integrity failure and
false matrix labeling from .python-version overriding later uv runs. Full checkout,
job-wide UV_PYTHON and actual-version assertion now pass all four Linux interpreter
jobs (3.11.14/3.12.12/3.13.12/3.14.3),450 tests/6 skips each. Separate deployment CI
passes. Six skips=4 physical-camera+2 deliberately private assets; local452+4 remains
separate evidence. Final116-row matrix keeps63 PASS/35 NOT TESTED/4 FAIL/14 BLOCKED,
including the historical failed workflow. Exact receipt:docs/phase12/evidence/remote-ci.json.

## Phase13 — actual Astra driver investigation

Added isolated stage-reporting native diagnostic, static USB/ELF inventory and bounded
Python supervisor with retry ledger. Actual target ARM64 compile/SDK initialization/
enumeration pass; privileged Device::open times out after~17.5s on kernel1089. No depth
stream/frame. Two operator invocations retained. Missing OUT01 is not proven causal.
480 unique software tests pass,4 physical skips (479+5 sandbox plus dashboard retry),
Ruff/format,Phase0,1170 historical runs/936 rows,30-pair depth/model replay and native
40-frame/12-fault simulation pass. These do not validate physical metrology. No target
checkout/global driver/firmware/motor changes. Vendor package prepared, not sent;
alternatives only screened, none substituted. See docs/phase13/IMPLEMENTATION_REPORT.md.

## Phase14 — moving-cane metrology software

Built versioned traceable sensor/geometry/cane/timing profile bundles, masked surface
statistics/error envelopes, latched invalidation, offline target capture processing and
intrinsic/stereo/mount/clock/range/drift CLI reports. Reused Phase11 contracts/pairing and
kept production runtime unchanged.29 new tests; full509 pass/4 hardware skips, affected31
rerun, Ruff/format/dependency checks and Phase0/historical/recorded/native/frozen replay
verification. Public20-plane-observation/9-rejection analytic controls show correctness
only. Physical dataset empty, all metric accuracy/alignment/synchronization/mount/motion
acceptance BLOCKED. Actual camera device_open still fails; no guessed matrices, live
qualification, compensation, hardware actuation or participant evidence. Lab protocol,
evidence matrix and next actions:docs/phase14/IMPLEMENTATION_REPORT.md.

## Phase15 — independent wearable firmware and wired/BLE bench software

Added actual XIAO v4 MCU/host endpoint, four independent patterns/amplitudes/source
expiries, safety/duty/watchdogs, button FIFO and persistent one-boot emergency gate.
Reused v3 host/framing/serial/BLE via default-preserving hooks; old firmware/results
retained, no live hazard route.39 new tests; full548 pass/4 hardware skips;72 focused
v4+v3 cases pass. Ruff/format/dependencies, Phase0,1170 historical comparisons/936 rows,
40-frame native12-fault and30-frame recorded model replay pass. Five actual pinned-XIAO
compile cases pass incl expected physical refusal and storage APIs. Actual core1.1.12
verified; no automatic toolchain update. Native/PTY200 status timings/path, outputs off,
are software only. Earlier ctypes/import/test-assumption failures and invalidated source-
changing build retained; no hardware success invented. MCU/full4-driver set/power/cutoff
unconfirmed, electrical review and all physical motor/USB/BLE/battery/persistence/thermal/
user-recognition gates open. No flash, pairing, motor energy or user study. Details and
exact next unpowered/operator actions:docs/phase15/IMPLEMENTATION_REPORT.md.

## Phase16 — unified runtime integration (software scope)

Extended existing Coordinator, preserved schema1/history, added strict schema2 modes,
v4 bounded delivery, independent supervision, causal T0–T8 telemetry/scopes, depth
abstention and operator bench workflow. No competing runtime or new detector/tracker/
risk model.44 tests added; full592 pass/4 hardware skips, Ruff/format/dependencies.
40-frame/3-native-pattern-ACK replay equivalence and17 fault/config controls pass;
real CPU recorded30 pairs yield198 detection/351 track observations,0 qualified metric
commands. No actual hardware latency/benefit claims. Startup/readiness/export/service
template supplied, not installed. Source-loss authorization/lease bugs and test-stub
failures retained/corrected. Initial ADB daemon permission failure was not enumeration;
user deferred all hardware checks, no retry/deploy/flash/pairing/actuation. Guidance
remains impossible until independent physical prerequisites and reviewed implementation.
See docs/phase16/IMPLEMENTATION_REPORT.md and HARDWARE_ACCEPTANCE.md.

## Phase17 — physical reliability preparation and optional health instrumentation

Latest layout: camera near cane handle, VENTUNO Q carried separately, cabled camera
and wireless wristband. Added exact-label bounded Linux health collection and existing
supervisor feed, diagnostic endurance wrapper, mass/power/ACK analysis and six synthetic
controls.24 new tests; full616 pass/4 hardware skips, Ruff/format/dependencies;40-frame/
3-native-ACK replay and17 controls,30 recorded pairs198/351 observations/zero qualified
metric commands, legacy/Phase0 and1170 historical comparisons/936 rows pass. Corrected
short-recording rehearsal succeeds as runtime but fails60s duration, as required.
Normal-shutdown sampler race discovered in actual host rehearsal, retained and fixed
with regression test; earlier613/615 suites are separate receipts. Hardware checks
deferred; no new target/geometry/CAD-fit/power/thermal/BLE/motor/participant validation.
Mechanical/BOM/mount/power/thermal/cable/BLE/endurance/build/maintenance/risk protocols
and BLOCKED physical acceptance:docs/phase17/IMPLEMENTATION_REPORT.md.

## Phase18A — prospective evaluation design

Audited Phase8/12 baselines, manual reviews, simulator labels, calibration and negative
results. Frozen protocol/config before new heldout generation: same ten algorithms,
2 development/2 validation/20 heldout seed blocks across ten existing families; no
policy tuning. Primary failure rates, separate miss/late guards, block-level paired
intervals and nominal/deadline sensitivity are specified. Same-template exploratory
replication only; no real labels/physical/user effectiveness assumed. Dataset/coverage
gaps and prior23-versus20 finding retained. See docs/phase18/PROTOCOL.md.

## Phase18B — evaluation infrastructure, before new heldout execution

Extended existing Phase12 annotations with independent object/obstacle/hazard/instrument
facts, full-pack review hashes, agreement/adjudication and group leakage checks. Added
opt-in detailed trace to existing matched runner, explicit episode denominators, paired
seed-block effects, named-target calibration/abstention, deadline sensitivity, inferred
case database, measured figures/report generation and manuscript methods supplement.
Default runner logical output is tested identical with frozen inputs. No new primary
heldout outcome has been generated or inspected at this infrastructure checkpoint.
Source/policy/label privilege and real-data gaps remain explicit. Full632 tests pass
with4 hardware skips;16 new research cases, Ruff/format/dependency checks pass.
Tests/source freeze precede execution; final measurements will be reported separately.

## Phase18C — measured known-template replication

Executed2400 configurations/240 sequences using frozen9a5fad8 design and f94512b
infrastructure;200 heldout sequences/20 seed blocks/160 hazards per method. Exact
serialized replay passes all logical/input/label/event checks. Fixed risk97 combined
miss/late versus fixed priority137; same-score gate reduces false95→63 but raises
complete misses8→24 and combined109→113. No favorable conclusion forced. Pooled
calibration ECE0.00376 hides≈0.719 in poor-depth/motion.1359 all-split missed/late
cases retained with inferred, unreviewed causes.17 new tests; full633 pass/4 hardware
skips, Ruff/format/dependencies; recorded/native/historical regressions pass. Post-result
illustration/secondary exports disclosed; primary numeric tables unchanged. Protocol,
annotation tools, manifests, raw synthetic traces, conditional statistics, figures,
reports and manuscript updated; real hazard/physical/user outcomes BLOCKED. See
docs/phase18/IMPLEMENTATION_REPORT.md and evidence/checks.json.

## Phase19 — final research release and NO-GO preparation

Prepared29 capability evidence rows,18-mode FMEA,17 unperformed bench cards, accessible
stationary/future-mobility/consent/data/office drafts (institution/office/PI=TBD),
technical guide and integrity-checked software release bundle. Five release names use
the existing Coordinator; diagnostic default, native-only explicit enable, no executable
participant/public guidance.52 new tests; full685 pass/4 hardware skips, Ruff/format/
dependencies;503 supervisor cases/6 native checks/4 release runs and existing17 fault/
recorded/native/historical regressions pass. No hardware, recruitment, office contact
or human data. Scoped software demonstration GO; all five physical/institutional/
participant gates NO-GO. No formal certification, clearance or efficacy claim. Details:
docs/phase19/IMPLEMENTATION_REPORT.md and results/phase19_assurance/GO_NO_GO.md.

## Phase20 — master integration audit and software hygiene

Audited23 handoff/acceptance documents and history;29-subsystem A–G traceability,
remaining-work register, physical checklist, research plan, test summary, next read-only
lab commands and explicit readiness decision. None of seven physical/research tracks
is complete. Current read-only ADB lists0 targets; Mac USB inventory empty. Historical
privileged Astra depth open FAIL retained; no new physical/participant trial.
Modernized SHA-pinned CI/explicit deployment Python/least privilege/triggers/timeouts;
added bounded host sanitizer+negative control, service contract/Linux structural check,
300s actual-wall lifecycle resource screen and structured fault receipts. Existing
algorithms/results untouched. Full689 pass/4 hardware skips; Ruff/format/lock/dependencies,
1170 historical comparisons/936 rows,2400-run frozen replay,40-frame/17-fault native
integration,30 recorded pairs and503/6/4 release checks pass. Five pinned target compile
cases pass;51 unactivated software sessions in300s,7MiB RSS growth/0 FD growth. macOS
ASan binaries incl negative control time out even unrestricted: INCOMPLETE, not PASS.
Linux CI/service syntax outcome recorded separately. Physical/participant NO-GO remains.
See docs/phase20/IMPLEMENTATION_REPORT.md.

Phase20 remote receipt: dc065d2 research Python3.11–3.14 and deployment CI all PASS,
687 tests/6 skips per hosted job (four hardware plus two absent optional private assets).
Linux ASan/UBSan v3/v4 host harnesses pass and intentional heap overflow is detected;
Linux systemd structural fixture passes. macOS timeouts retained; actual service/device/
SDK/actuator/assembly/research/participant gates unchanged. Receipt-only follow-up adds
no tested-code changes; docs/phase20/evidence/ci-results.json binds exact source and jobs.

## Phase21 — focused initial research paper

Prepared a separate ten-page initial paper from the frozen Phase18 study, using the
requested academic-paper skill pinned2ca37dc0. Source-accurate mathematical method,
ten-method table/two grayscale figures, six verified references with access boundaries,
claim/source hashes and scoped assistant methods/citation review. User confirmed Aditya
Punjani / University of Wisconsin–Madison and requested removal of four declaration
sections shown in a screenshot; PDF/Markdown/LaTeX reflect both instructions. Companion
provenance remains truthful; no formal ARS approval/peer-review/submission claim or AI
contributor. Existing manuscript/results preserved;689 tests/four hardware skips,
Ruff/format and2400-run frozen replay comparison pass; final ten pages visually checked.
No new experiment/hardware/participant evidence. See manuscript/initial-paper/README.md
and docs/phase21/IMPLEMENTATION_REPORT.md. Physical/research readiness gates unchanged.
