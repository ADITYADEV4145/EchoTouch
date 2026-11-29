# Phase19 — final research release preparation

Completed feasible software assurance, audit/reproducibility tooling and draft study
materials. **This is not completed physical validation or institutional approval.**
Institution, responsible research office and PI remain TBD by user confirmation. No
hardware access/flash/pairing/charging/motor output, office contact, recruitment,
participant data collection or mobility trial was performed.

## Changes and measured software checks

- Five release names map to the existing Coordinator. Inspection/diagnostic default;
  explicit native-only enable/pulse; mismatched/real output transport denied before
  resources; SUPERVISED_RESEARCH/public guidance cannot execute or be unlocked by
  editing PASS/approval fields. Existing lower-level bench code stays separately
  guarded and unqualified; wrapper is not an OS-wide security or safety certification.
- Hash-bound29-capability matrix separates implementation, automated test, hardware
  evidence, measured scope, failures, residual risk, status and next action.
-503 supervisor state/fault cases pass, including critical flags, role-required
  health loss, restoration with operator revoked and terminal shutdown. This matrix
  assumes revocation at the supervisor boundary; existing Coordinator fault tests
  independently exercise actual revocation/recovery. No motor stop time inferred.
- Six actual compiled native decision-core checks pass: startup off, command expiry/
  source lease, priority STOP, loop watchdog, disconnect and emergency/reboot locking.
  Four release software demonstrations pass; default has zero accepted pattern ACKs,
  explicit virtual enable/integrated runs use native callbacks, not powered motors.
- Full locked suite: **685 passed, four hardware skips** (52 new release cases).
  Ruff/format/dependency checks pass. Existing40-frame/3-native-pattern-ACK runtime
  replay and17 fault/config controls pass;30 recorded pairs produce198 detection/
  351 track observations, zero qualified metric commands. Historical1170 comparisons/
  936 event rows reproduce. These are scoped software/recorded regressions.
- Structured18-mode FMEA,17 unperformed bench cards and completeness validator.
  Qualitative risk triage only; occurrence/detection probabilities and RPN stay null.
- Static accessible information/consent/instructions, candidate stationary study,
  future mobility proposal, institutional questions and data/withdrawal plan. Drafts,
  not approved participant materials, actual accommodations, enrollment or user results.
- Release package verifies file/source/nested checksums, exact members and size limits,
  rejects tampered/duplicate members and includes explicit external synthetic data
  references. No models, SDK/compiled firmware, secrets, identifiable recordings or
  human records. Hashes provide integrity/provenance, not authenticated approval.

Exact receipts: [evidence/checks.json](evidence/checks.json).
Public software data: [results/phase19_verification](../../results/phase19_verification/README.md).
Generated capability and gate report: [results/phase19_assurance](../../results/phase19_assurance/GO_NO_GO.md).
Bundle/version/source manifest: [results/phase19_release](../../results/phase19_release/README.md).
Source scopes retain measured verification snapshot versus later evidence-reference
updates/publication snapshot; no pre-commit run is relabeled as a future clean commit.

## Required deliverables and remaining acceptance

| Deliverable | Prepared now | Not established |
|---|---|---|
|Final technical audit|29 explicit evidence rows, highest-impact risks and next actions|Fresh actual device qualification|
|Failure mode analysis|18 conditions/consequences/detections/mitigations/tests/responses|Accepted quantified physical residual risk|
|Bench-validation protocol|17 progressive cards, instruments/criteria/raw/time fields|Any new physical PASS or approved setup|
|Hardware reliability report|Prior evidence/failures kept separate from current unknowns|Depth/cutoff/motor/BLE/power/thermal/mount/endurance|
|Accessible study materials|Text/semantic HTML and accommodations/stop drafts|Actual recognition/comfort/accessibility/usability benefit|
|Institutional preparation|Objectives/population/recruitment/consent/risks/data/questions|Office determination, exemption or clearance|
|Participant protocol|Candidate stationary tasks and future supported mobility documentation|Enrollment or trial authorization|
|Data management|Draft minimization/storage/access/retention/withdrawal rules|Confirmed institutional custodian/service/retention policy|
|Technical research release|Install/assembly/manual-flash/calibration/diagnostic/recovery/version/reproduction guide and bundle|Public mobility product or physical firmware deployment|
|GO/NO-GO|Scoped software GO; five distinct physical/institutional/participant NO-GO gates|Formal certification or approval|

## Explicit decisions

**GO:** offline/native software demonstration with ordinary diagnostic default,
explicit simulation labeling, negative results and no reliance for navigation.

**NOT TESTED:** fresh exact-device live RGB diagnostics; code exists but actual target
must be checked read-only in the lab. No actual depth or haptic transport is substituted.

**NO-GO:** Gate1 individual physical subsystems (depth FAIL), Gate2 integrated bench
reliability, Gate3 physical safety/fault qualification, Gate4 institutional clearance,
Gate5 participant readiness. A software PASS or forged/edited JSON cannot satisfy them.

Prior same-score gate result remains visible: false cues95→63, complete misses8→24;
pooled synthetic correctness calibration hides poor-depth/motion failure. No claim of
improved safety, real hazard accuracy, comfort, user effectiveness, clinical efficacy,
accessibility benefit, thesis acceptance or publication acceptance follows.

Next: resolve genuine depth and independent metrology; confirm/review actual wrist
power/cutoff/inventory and instrumented off-body behavior; qualify mount/cable/power/
thermal/endurance; complete PI/office/protocol/access/compensation/data details and obtain
appropriate written determinations before any recruitment or person-facing work.
See [final audit](FINAL_AUDIT.md), [FMEA](FMEA.md), [bench protocol](BENCH_PROTOCOL.md),
[release guide](RELEASE_GUIDE.md), and [study drafts](study/PROTOCOL_DRAFT.md).
