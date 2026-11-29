# Master integration status — Phase20

**Decision: scoped offline/native demonstrations GO; physical spatial guidance and
participant evaluation NO-GO. None of the seven A–G integration tracks is complete.**
Audit base b8540e85e7d3880669efd60c4bac00dc56b567be, initially clean main. History and
23 handoff/acceptance documents are indexed with SHA-256 in
[evidence/handoffs.json](evidence/handoffs.json); recent commits in
[evidence/history.txt](evidence/history.txt). Historical “uncommitted” statements in
old reports describe their original session, not today's Git tree. No historical
result, policy, label or manuscript finding was altered.

The seven tracks below are the user's acceptance priorities, not a renumbering of
historical Phases0–19. [Requirements CSV](evidence/requirements.csv) and
[JSON](evidence/requirements.json) cover **29 subsystems**, each with implementation,
verified scope, dependencies, automated and physical evidence, risks, reproducibility,
remaining action and closure test. Historical receipts remain historical; fresh test
results are in [TEST_RESULTS.md](TEST_RESULTS.md).

## Highest-impact risks, in dependency order

| Priority | Actual finding and evidence class | Minimal correction and verification |
|---|---|---|
| A | **Verified historical FAIL:** privileged Astra OpenNI Device::open times out after ~17.5s; zero depth frames. Enumeration/USB claim succeeded. | Obtain supported legacy0403 ARM64 pairing or causal diagnosis; fingerprint and bound a changed-profile probe. See Phase13 report/target-trial.json. |
| B | **Blocked:** no independently measured Astra units/range/registration/clock/mount qualification. Physical metrology dataset has zero rows. | Independent surveyed fit/held-out sessions, separate alignment/time/range tests; no profile qualification from analytical planes. |
| C | **Blocked/unverified:** complete wearable BOM, cutoff/power and actual motor/radio behavior absent. | Confirm exact parts, electrical review, off-body one-channel current/waveform/cutoff tests before four-channel/radio trials. |
| D | **Simulation/native only:** source-to-command logic works; no source-to-vibration T8 measurement or qualified live metric route. | Qualify A–C, then separately review integration implementation and instrument exposure→vibration, loss/recovery and no-auto-restart. |
| E | **Unverified:** cane fit, mass, cable strain, battery protection, power/thermal/assembly endurance. | Measured assembly/CAD, instrumented power/thermal/cable tests, approved limits before handling. No upper-cane processor fit asserted. |

F independent real-data research and G institutional/participant acceptance are also
blocked and do not become complete when A–E pass. Their work is detailed in
[RESEARCH_PLAN.md](RESEARCH_PLAN.md) and the [remaining register](REMAINING_WORK.md).

## What genuinely works

- **Verified historically on physical devices:** Mac Astra RGB and UNO Q Linux USB
  command ACKs; later user-identified VENTUNO Q Linux Astra RGB acquisition, CPU
  inference and operator-confirmed camera unplug/reconnect recovery (Phase6).
  These measurements concern their specific sessions and source snapshots. Device-tree
  “Qualcomm Technologies, Inc. Monaco Monza addons” is not an exact Arduino SKU/revision.
- **Fresh verified software:** locked full suite, native controller/release checks,
  same-input fault/replay comparisons, recorded CPU model/depth diagnostics and historical
  outcome reproduction. Exact fresh counts/limits are in TEST_RESULTS.md.
- **Implemented:** conservative typed RGB/depth/clock/source contracts, isolated capture
  and inference, bounded queues/tracks/history, interpretable risk/schedulers, uncertainty
  abstention, causal telemetry, versioned configuration, annotation and research tooling.
- **Compile/native only:** XIAO v4 firmware, USB/optional secured BLE, independent requested
  motor channels, watchdog/lease/expiry/duty/STOP/button/persistence logic. Native callbacks
  request nonphysical outputs. Cross-compilation does not validate the HAL or circuitry.
- **Draft/tooling only:** calibration collection/analysis, physical bench cards, measured
  assembly/health protocols, accessible study materials and institutional review package.

Fresh read-only discovery: official cached ADB command successfully listed **zero
connected devices**; macOS system_profiler returned an empty SPUSBDataType inventory.
No current target filesystem/deployment/firmware identity or installed service was
inspected. This is not a declaration that owned hardware has disappeared. No SDK retry,
USB reset, firmware flash, radio pairing, motor power, service installation or human
trial was performed. Historical deployed snapshots (including Phase8) are not evidence
that current main is installed or running on the target.

## Inventory and measurement gaps

User photos/history support an Astra Pro, UNO Q, four PID1201 coin motors, at least two
PID2305 DRV2605L boards, one PID2717 TCA9548A and two buttons. The multiplexer is not a
third motor driver. Later VENTUNO Q access is recorded historically; exact current
revision/firmware and assembly require a new lab inventory. OAK-D S2 is not confirmed
and is not substituted. XIAO Sense, all four driver boards, protected battery/charger,
regulation, independent cutoff and assembled wiring remain unconfirmed/unqualified.

Unverified sensor measurements: current firmware query, depth frames/units/sentinels/
range/repeatability, RGB-depth registration/occlusion, exposure timestamps/drift,
mount transform/stability, moving-cane ego-motion and metric TTC, target thermal labels,
external current/voltage/temperature, assembled mass and cable forces. Actual RGB host
receive clocks are not exposure clocks. Historical FW5.8.22 log is not a fresh query.
Unverified actuator measurements: actual installed firmware, driver register behavior,
motor voltage/current/polarity, channel mapping and waveforms, vibration onset/offset,
independent cutoff/back-power, MCU lockup stop, emergency persistence across interrupted
writes, real RF authentication/latency/body effects and user pattern comprehension.

## Other high-priority and medium-priority findings

**High — perception coverage is unvalidated.** The Phase7 physical180s run recorded
337 detections across45 local IDs but **zero confirmed observations**. Conservative
tracking functions, but that result does not establish usable persistent hazard coverage.
The detector uses COCO80; stairs/drop-offs/thin obstacles and mobility-specific failure
coverage have no independent evaluation. Keep thresholds fixed until representative
recordings/identity labels and class/size/distance failure strata support a change.
Verify per-recording tracking/association/hazard errors, not detection totals.

**High — moving-cane geometry is unresolved.** Image translation/expansion is not metric
velocity/TTC or full ego-motion. Camera-to-body/ground axes, occlusion and motion-induced
invalidity require B4. Four image sectors/pattern IDs have no established perceptual
or maneuver meaning. Withhold guidance rather than reinterpret a camera bearing as an
instruction to turn. Verify actual reference trajectories and accessible cue meaning
under separately approved protocols.

**High — runtime and data reproducibility have boundaries.** Historical Phase7 live
processing intentionally dropped58.88% of application frames using bounded latest-frame
backpressure; hardware drops/exposure timing were unknown. This is not itself a queue
bug, but its effect on brief hazards is unmeasured. Seed regeneration was not bitwise
portable across prior host/board runs; frozen serialized input is required for exact
comparisons. Public source bundles omit private models/recordings/SDK and are not a
complete deployable board image. Verify capture-to-decision coverage and asset/target
versions separately from unit tests.

**Medium — novelty and manuscript completeness remain conditional.** Existing literature
register/comparison matrix/gap documents distinguish established sensory substitution,
filtering/prioritization and uncertainty concepts from a potentially defensible matched
scheduling evaluation. The rapid, singly extracted/access-limited review is not an
exhaustive novelty search. Current manuscript explicitly avoids first/superiority/benefit
claims and retains not-performed placeholders. This audit checked historical source/table
exports; it did not establish a new literature search, DOI, author affiliation, artifact
DOI, submission deadline or publication readiness. Complete F5/F6 before broader claims.

## Safety audit and defects

Central supervisor and release wrapper inhibit guidance, default to diagnostics,
revoke operator authorization after source/controller faults, latch critical faults,
and require fresh operator action after recovery. Watchdog/expiry/STOP/duty behavior
has native regression evidence. Synthetic resource flags are not actual exhaustion;
three native pattern ACKs are not physical motor timings. Missing quantities remain
null/unknown. Release-level real transports and participant/public guidance are denied;
the separately guarded low-level one-motor operator bench path remains unqualified.
These gates are application controls, not an OS security boundary, formal safety proof
or protection against a deliberately modified program/physical wiring failure.

Confirmed operational failures/limitations: depth open failure; prior cross-platform
seed-regenerated bitwise input mismatch; gating's synthetic complete-miss increase;
macOS ASan runtime attempts timeout (including deliberate failing control). Do not
attribute the depth failure solely to missing OUT01, nor infer an ASan code defect from
an instrumented program that never completed. Metrology estimation is not yet wired as
qualified production live evidence; safe integration remains future work after measurements.

Feasible corrections in this phase: immutable official CI action pins and current
Node24 actions, fixed Ubuntu24.04 runner family, least-privilege token/checkout,
explicit deployment Python3.12, expanded deployment triggers, bounded jobs, native
sanitizer negative control, diagnostic unit contract/syntax checks, structured evidence
and a real wall-clock software lifecycle resource screen. Stable perception/risk/
scheduler rules and historical outcomes were preserved. Dependency lock/compatibility
checks establish reproducible resolution, not freedom from vulnerabilities or bitwise
OS/toolchain/model portability. Hosted Linux ASan/UBSan and systemd structural checks passed at dc065d2, alongside
deployment and all four research Python jobs. macOS timeout attempts remain incomplete.
See BUILD_AND_CI.md for remaining hygiene gates.

## Research findings that constrain the claim

Phase18's frozen prospective design used2400 runs/240 synthetic sequences, with200
heldout sequences in20 seed blocks and160 hazard episodes per method. Fixed risk had
97 missed-or-late episodes versus fixed priority137. Holding Stage3 score fixed,
uncertainty gating reduced false cues95→63 but increased complete misses8→24 and
combined missed-or-late109→113. The no-increased-miss condition failed. Pooled estimated
measurement-correctness ECE0.00376 concealed poor-depth0.71868 and camera-motion0.71832.
These are not detector/hazard probabilities or real mobility benefits. The camera-motion
family had no hazards, so equal motion-gate ablations do not validate motion handling.
Short8s sequences reset the initial cue allowance and do not establish a sustained4/min
burden.1359 inferred failure records have no independent human root-cause review.

Fresh serialized replay checks logical outcomes, labels and metrics; CPU durations are
excluded. Recorded30-pair CPU output counts198 detections/351 track observations have
no independent real hazard truth and zero qualified metric commands. Earlier adverse
23-versus20 result is retained. No learned prioritizer/personalization is justified yet.
Novelty, generalization, comfort, efficacy and benefit remain unestablished. Manuscript
methods/software results may be used with these explicit limitations; real-data,
physical-system and participant conclusions remain placeholders.

## Readiness

| Use | Assessment |
|---|---|
| Offline/native software demonstration | GO with simulation labels and documented private asset dependencies |
| Hardware integration | Staged diagnostic preparation only; A–E unresolved; not an integrated physical PASS |
| Controlled independent recorded research | Tools ready; eligible independent labels/data and frozen protocol needed |
| Thesis submission | Methods/software results available; complete thesis readiness depends on actual scope/institution/reviewer; hardware/efficacy claims unsupported |
| Peer-reviewed publication | Reproducible software tradeoffs can be described; novelty/independent real evaluation incomplete; no acceptance promise |
| Supervised participant evaluation | NO-GO; PI/institution/office=TBD, no determination/recruitment/approval |
| Unsupervised navigation/general use | NO-GO |
