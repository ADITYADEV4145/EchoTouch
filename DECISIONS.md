# Decisions

Phase 3, 2026-11-03:

- Respect the new prohibition on commits and pushes; preserve measured source
  snapshots locally in versioned runs instead of modifying Git history.
- Resolve real detector/recording prerequisites before scene claims. Keep real smoke,
  synthetic label experiments and hardware evidence separate.
- Use current camera epochs and unknown space, never an unverified world/ground map.
- Include detector-independent depth surfaces as distinct view evidence; disclose
  potential duplication and camera-motion identity/cooldown limitations.
- Dispatch at most one pattern per tick; account for health in the common ceiling.
  Explicit failure interrupts obstacle output even when the health pattern is muted.
- Keep preferences explicit and bounded. Do not train a learned priority policy or
  silently personalize without defensible independent relevance labels.
Phase 2B increment 1, 2026-11-03:

- Add a separate post-detection `vision` package; do not replace the event experiment
  generator or reinterpret its oracle inputs as measured perception.
- Require registered axial depth and provenance-bearing intrinsics. Unknown and
  mixed-depth boxes do not get confident metric positions.
- Bound identity state, prefer new IDs over ambiguous association, and never coast
  missing tracks into hazard output. IoU tracking remains a limited first method.
- Default camera motion to unknown. No inferred IMU, ego-motion compensation or
  implicit stationary cane is introduced. Do not mark 2B/2C complete from unit tests.

Phase 2A, 2026-11-03:

- Preserve historical experiments/manuscript exports; verify their measured source
  by full Git SHA after implementation changes. Replay checks now require fresh
  output paths. New results are versioned separately.
- Reject nonboolean motion flags and nonstring IDs/categories at the boundary.
- Latch unknown health until independently asserted recovery; omitted health is None.
- Require local depth support before using a sector minimum; document thin-object loss.
- Check source/ACK expiry inside ACK callbacks and retain one pending STOP on closure.
- Treat upper-cane mounting as the new proposal, retain the submitted hardware, and
  make no unapproved controller substitution or assumed IMU addition.
- The new Phase 2 directive overrides automatic push instructions. Commit completed
  phases locally under the configured user identity; do not push without approval.

Research-engine extension, 2026-11-02:

11. Preserve Phase 0 and add typed metric-event A/B/C. No claim of real perception,
    tracking or context classification; the generator supplies these fields.
12. Define hazard labels independently from noisy inputs and alert thresholds;
    match by ID plus true direction. Distinguish physical cues from hazard events.
13. Freeze weights/protocol before full evaluation. Select A/B sweep alternatives
    using development only; retain adverse held-out results and simpler-stage outcomes.
14. Fit only a development-only synthetic correctness histogram. Available labels
    do not justify learned prioritization or personalized/on-device parameter updates.
15. Average paired differences within templates and resample template means, not
    frames or seeds interpreted as independent environments. Report no p-values.
16. Add optional locked Matplotlib, CSV outputs, raw compressed JSONL and PNG/PDF
    figures with separate analysis provenance. No Parquet dependency is needed here.
17. Use primary dataset terms: current TUM page states CC BY 4.0. Missing terms
    for other candidates remain unresolved; download availability is not permission.

2026-11-02 — Phase 0 foundation.

1. Start from the empty workspace; initialize Git, but do not invent an upstream,
   publish a repository or create a commit on the user's behalf.
2. Use Python 3.12 for local verification because it is installed; declare 3.11–3.14
   and define a CI matrix. Cross-version CI remains unexecuted locally.
3. Use NumPy for array contracts, dataclasses with runtime checks for small messages,
   pytest and Ruff for development. Avoid installing PyTorch, ONNX, OpenCV or BLE
   dependencies until there is a tested adapter/model need. Pydantic can be revisited
   when wire schemas and richer configuration warrant it.
4. Lock dependencies with uv and keep the environment local. Network sandbox failure
   required an authorized dependency download; no global package installation.
5. Keep synthetic truth outside Frame so runtime scheduling cannot accidentally use it.
   Toy sectors provide exact test oracles but do not simulate stereo physics.
6. Use per-frame threshold events for transparent system A. Report merged motor duty
   in future evaluations because event reduction alone need not reduce vibration.
7. Keep health events separate from proximity alerts. Unknown is not clear; reject
   reversed/duplicate timestamps. No real-time stale-source watchdog is implemented.
8. Do not select an accelerator or enclosure until board runtime, thermal, power,
   geometry and BLE tests pass. UNO Q stays out of the planned wearable enclosure.
9. Treat alert filtering as established prior work. Investigate a narrower uncertainty/
   motion-aware hypothesis with a literature-derived comparator and matched alert budget.
10. Maintain a Markdown manuscript now; choose publication venue and typesetting later.
    Do not populate results with fabricated or extrapolated numbers.

11. Expand the rapid review to 21 records and narrow the contribution to reproducible
    timing/burden and failure analysis. Do not claim a novel uncertainty-aware haptic
    family; preference-learning and spatial-filtering precedents are explicit.
12. Use a venue-neutral LaTeX draft with generated tables/references and supplementary
    methods. Keep historical Markdown drafts labelled; verify venue templates only
    when an actual submission is selected. No publication or acceptance claim.
13. Report the evaluated stale-check implementation as quadratic in track count.
    Optimizing it would change measured source; preserve the evidence snapshot and
    treat optimization as a future separately measured change.

14. Keep deployment prototypes under deployment/, outside measured src/ and scripts/.
    First prove OAK stereo/USB and one CPU reference; compare one detector backend
    at a time. Do not infer Ubuntu QNN wheels from Windows or other Qualcomm boards.
15. Treat the current Arduino datasheet 20 cm body-separation instruction as a real
    chest-integration gate. Preserve document contradictions rather than choosing
    the most convenient Bluetooth/OS/power specification.

## Phase 5 software scope (2026-11-03)

Use the observed legacy Astra Pro UVC/OpenNI interfaces and exact UNO Q identity,
not earlier OAK/VENTUNO assumptions. Preserve independent clock domains; no fusion
from equal image sizes. Use documented duplex ADB shell -T after an exec-out
timeout. Reuse A/B/C without training a new model. Physical mode fails explicitly
until MCU/electrical/independent-timeout verification. New user AGENTS instructions
authorize meaningful checked phase commits and GitHub sync, superseding prior
phase-local commit restrictions; historical results and disclosures stay intact.

## Phase 6 measured RGB transport (2026-11-27)

Keep strict Astra UVC index-0 identity, host-receive timestamps and process-isolated
OpenCV deadlines. Use one acknowledged shared-memory slot and the existing bounded
latest queue. A board experiment with 90 frames per driver-buffer setting found
one buffer delivered about19.2 FPS, versus about30.1 with two and30.1 with four;
request two. Property setters remain advisory. Preserve the unsuccessful bulk-pipe
run and do not attribute its FPS shortfall to IPC alone. Explicit recording has
frame/byte bounds and no default image retention. RGB-only never arms the UNO.

## Phase 7 provider, tracking and failure evidence

Use explicit installed provider discovery, checksum/tensor verification and no
implicit accelerator claim. Actual target has CPU/Azure, no QNN. Keep Nano1 as
reference; expose Nano2 as a measured profile after matched-input comparison with
Nano/Tiny. Do not enable quantization without compatible weights and independent
accuracy/calibration data. Reuse Tracker through depth-unavailable observations
rather than replace metric tracking. Treat flow, association and confirmation as
uncalibrated diagnostics. Actual Tiny deadline failure revealed capture-success
CLI reporting; final status now distinguishes unavailable inference and exits
nonzero while capture can continue. Preserve zero-confirmation live results.

## Phase 8 — reuse, abstention and adverse results

Retain A/B/C as algorithm names and use context/awareness/urgent for intent priority.
Keep existing tracking/scoring/scheduling/patterns; expose weights without changing
default math. Gate unsupported measurements explicitly and never infer RGB scale.
Keep physical output disabled. Accept that virtual acceptance and ACK are distinct
from physical delivery. Preserve proposal-based scheduler cooldown for historical
compatibility and document its refused-delivery retry limitation.

Freeze the policy before experimentation. Preserve original eight configurations;
add a disclosed exploratory same-score control after identifying scoring/gating
confounding. Separate misses from lateness; four newly complete misses prevent a
safety-improvement claim despite fewer false cues. Record input-hash portability
failure alongside reproduced outcomes. Never round inputs to make hashes agree.

## Phase 9 — software first, exact MCU and physical lockout

Honor the user's request to add wearable hardware later. Select and cross-compile
XIAO nRF52840 Sense/Seeed nRF52 core1.1.12; do not substitute UNO/VENTUNO pins.
Keep v1/v2 and native pattern clock/duty; negotiate v3 for missing identity/CRC/
button fields. Use conservative source/deadline and explicit enable, no automatic
START retry/reconnect. Fit BLE default MTU with bounded three-fragment records.
Implement Bluefruit MITM/bond controls and fail-closed BlueZ host verifier; no claim
of actual pairing/security validation. Hold physical mode behind electrical gates,
including unverified EN access and motor profiles, and explicit operator consent.
PTY/native timing is software-only; never reuse it as physical transport latency.

## Phase 10 — qualify integration without qualifying guidance

Use one existing application entry point with a strict config selector. Preserve
legacy commands and Phase6–9 components; distinguish model inference from synthetic
measurement bypass, local virtual acceptance from native ACK, and both from motors.
Require explicit activation only for native diagnostic output; real adapters are
read-only bench here and physical guidance has no bypass flag. Freeze noisy inputs
rather than assume cross-platform seed regeneration is byte-identical. Isolate trace
I/O in a bounded terminable process and fail visibly when evidence cannot be stored.
Cleanup-error tests exposed native use-after-free; guard handles rather than hide
the crash by weakening the test. No ADB target means the new board gate stays open.

## Phase 11 — geometry declarations are not qualification

Reuse the exact OpenNI bridge and robust ROI/tracker; extend metadata and temporal
validation rather than replacing perception. Preserve raw sensor timestamps and
documented units; no pixel-alignment or common-clock inference from RGB appearance.
Process-isolate the legacy SDK timeout. Keep publisher/default calibration diagnostic
and uncertainty proxies distinct from probabilities. Return sudden close steps raw,
withhold isolated farther jumps, and document both failure trade-offs. Pin screening
thresholds before replay. Require independent physical receipts and reviewed integration
for a future live qualification path; a JSON flag cannot enable it.

## Phase12 — demonstrate reproducibility without hiding failure

Audit every Phase6–11 acceptance row, preserving original failures/evidence scope.
Add targeted JSON/replay/privacy fixes and regression tests, not sweeping rewrites.
A failed replay revealed NumPy/Python scalar arithmetic differences: decode identical
serialized primitives for all comparisons, never round observations or relabel old
bitwise failures. Keep legacy Phase5 C with matched virtual budget while disclosing
its different health/duty/eligibility gates. Manual label/review tools cannot certify
truth; actual labels and association QA remain required. Keep ASan runtime stalls,
initial harness failure and adverse complete-miss results visible. Do not install
services or promote current-host preflight into real VENTUNO qualification.

## Phase14 — qualify measurements before live integration

Preserve Phase11 geometry/source interfaces; add metrology profiles, independently timed
candidate fits, depth-grid surface support and session analysis. Use unknowns and named
conditional bounds rather than translating heuristic confidence/RMS/MAD into probability.
No live qualification flag or automatic clock/calibration installation. A shifted mount
requires explicit reset/review. Cane frame requires a surveyed fixture, never assumed
gravity or ego-motion. Actual missing depth blocks physical acceptance, not offline tools.

## Phase15 — separate wearable protocol, preserve physical gates

Use v4 for changed independent-channel/cancel/status/persistence semantics rather than
silently modifying v3. Reuse default-safe Host/Framer/link interfaces. All real output
requires a reviewed independent fail-off circuit/profile; do not assume PID2305 INT is
EN. Emergency has no remote clear; consume a one-boot local bench token before output
permission. Compile/source checks and software callbacks cannot qualify power-loss or
cutoff hardware. ACK acknowledges receipt only; physical measurements remain null.

## Phase16 — isolate delivery and require equivalent feedback in replay

Reuse Coordinator and detector/tracker/policy, not another runtime. Default pending
delivery capacity1, fresh-frame heartbeats serialized with commands, independent
supervision during bounded worker calls. Source/calibration/transport faults revoke
operator permission until a new session. Offline processing explicitly drains feedback
for deterministic controls; live timing is not assumed deterministic. Compare inputs/
policy/operator/feedback plus abstract expiry/suppression, not just empty decision hashes.
Guidance remains unavailable in config and supervisor. User deferred all hardware checks.

## Phase17 carried compute and measured reliability

Use the latest requested camera-on-cane / separately carried VENTUNO layout. Geometry,
materials, fasteners, force limits and battery part remain unresolved until measured.
Do not map the manufacturer ambient range to die/contact limits. Optional exact-label
Linux warnings cannot certify physical safety. Manual60/180/300s diagnostic proposals
are not final intended-use endurance; blank thresholds remain BLOCKED.

## Phase18 prospective template replication

Freeze protocol/config and tested source before new heldout execution. Preserve all
negative results and split source/group blocks. Never apply Brier/ECE to heuristic
risk; only development-fitted named correctness estimates qualify. Whole-seed paired
intervals remain conditional exploratory evidence, not safety significance.

## Phase19 scope of assurance

Separate software implementation/tests from physical evidence and formal review.
TBD institution/office/PI stays explicit; no self-exemption or participant execution.
Use29 capability rows,18 unquantified physical risk modes,17 unperformed bench cards
and five distinct NO-GO gates. Hashes are provenance/integrity, not approval.

## Phase20: audit hygiene does not promote physical acceptance

Use the existing runtime/controller/research paths, adding bounded sanitizer/service/
lifecycle audit tools only. Immutable official Node24 CI actions retain uv0.10.2 and
uv.lock. Linux unit syntax uses a declared executable fixture, never claims deployment.
Five-minute unactivated synthetic lifecycle screening has explicit resource thresholds
and cannot stand in for continuous sensor/whole-assembly endurance. Historical failed
depth and adverse gated-scheduler findings remain release blockers for the relevant claims.
