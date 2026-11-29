# Current limitations

Phase 3 now includes real pretrained CPU inference, PNG RGB-D ingestion, current-view
scene/history, event estimation and virtual haptic integration. The 30-frame real
smoke has no independent box, depth, ID or hazard annotations and cannot establish
accuracy. ROS-default intrinsics are approximate. Motion compensation, stable world
geometry, ground support and body alignment remain unavailable, so the recorded
demo suppresses guidance throughout. Depth prefixes are sampled-ray evidence, not
verified empty space or accessible routes. Patterns refer to the camera view and
need orientation/recognition testing before use during cane sweeps.

The Phase 3 synthetic common-budget study uses known templates and new seeds, not
independent real environments. Stage 2 still has better missed-or-late results than
Stage 3; development calibration degrades on withheld depth/motion families. Common
allowed budgets are not exactly equal delivered counts. Health, arbitration and
budget suppression can create additional misses. No learned prioritizer, online
learning, approved participant study, live watchdog or physical stop is established.

Phase 2A corrects the audited motion-flag, ACK-admission, recovery-evidence and
isolated-depth defects in software. Historical results describe the earlier source;
see [behavioral changes](docs/phase2/PHASE2A_REPORT.md). Spatial support can miss
one/two-pixel obstacles and cannot reject every depth cluster. Explicit source-health
assertions still require a trustworthy acquisition implementation. Queued STOP is
not physical delivery or actuation evidence. The proposed upper-cane mount needs
radio separation, motion, optical, weight, thermal and mobility verification; it
does not inherit validation from a chest-mounted concept.

- Historical hazard evaluation is synthetic; subsequent real data is integration
  smoke only. No user study, measured
  hardware power, actual tactile recognition or assistive benefit is established.
- The event engine receives oracle IDs/categories/context and noisy velocities
  derived from true constant-velocity trajectories. It does not detect objects,
  track video, estimate ego-motion or classify real contexts. The Phase 0 pixel
  fixtures remain a separate path. Phase 2's new post-detection adapter projects
  provided boxes to metric tracks. Phase 3 adds actual pretrained detection and
  real-recording integration; moving-camera compensation and accuracy validation
  remain unimplemented/unperformed.
- Split seeds are disjoint but the same ten hand-designed families occur in every
  split. Template bootstrap intervals describe synthetic-mixture sensitivity, not
  generalization to unseen environments or population inference.
- Hazard geometry, 3s horizon and .8s deadline are protocol assumptions. Real body
  height/motion, warning needs and annotation uncertainty require co-design and
  adjudication. No noninferiority margin or safety preservation has been validated.
- C reduces burden relative to defaults, but a larger distance threshold yields
  fewer deadline misses. Simpler Stage 2 has better deadline outcomes than Stage 3.
  All adverse results remain in the report; greater complexity is not proof of benefit.
- Risk scores are heuristic priorities, not probabilities. The 2-sigma margin is
  not a calibrated interval. Histogram calibration concerns synthetic observation
  correctness, not hazards or human relevance. Aggregate Brier can hide scenario shift.
- Ablations remove specified terms, not every use of a concept: distance-score
  ablation retains emergency guards; direction-score ablation retains cue sectors.
  Coupled inputs and overrides can hide effects.
- Deferral aging only promotes within equal urgency. No hard fairness guarantee
  exists under sustained overload. There is no source-silence watchdog, physical
  stop/mute, BLE TTL, acknowledgment/reconnection or firmware motor watchdog.
- Cue metrics use known IDs/true direction. A combined cue can match several hazards
  without evidence a user distinguishes multiple objects. Precision counts cues;
  recall counts events. Conditional latency excludes misses; inspect both deadlines
  and misses. No user recognition or cognitive burden was measured.
- Real unknown/incomplete annotation intervals are unsupported. No public dataset
  was downloaded; several candidates' terms remain unresolved. Check archive rights,
  splits, registration and depth quality before acquisition or training.
- No learned prioritizer, personalization, online update, drift detector or rollback
  implementation exists. Stage 4/5 remain gated by appropriate labels and validation.
- Cues are logical pulses. Phase 0's HapticSimulator uses max-overlap intensity and
  experimental status patterns. No DRV2605L waveform emulation or actual transport
  exists. Wrist placement and vocabulary require collaborator recognition tests.
- VENTUNO chest suitability, complete CAD geometry, battery life, skin temperature,
  DepthAI/runtime support and application-level BLE compatibility remain unverified.
- Local verification is macOS arm64/Python 3.12. Remote matrix CI has not run. Timing
  is descriptive host wall time, not a target-device speed or real-time guarantee.
- The literature review is targeted and novelty unproven. Obtain institutional
  ethics/IRB determination before formal human research. This is not a certified
  mobility system or a replacement for established mobility aids.

## Separate deployment prototype

The deployment mock is not BLE firmware or electrical validation. Virtual ticks,
injected clocks/battery and software enable gates do not establish physical stop
latency, ERM onset, current/voltage, RF resilience or battery safety. SDK/wheel and
BSP support require the exact physical VENTUNO image. Manufacturer body-separation
instructions currently block a validated chest mounting. See docs/deployment/.

## Phase 5 qualification limits

Actual native Astra color capture and UNO Linux USB acknowledgments do not establish
actual Astra depth, temporal registration, sustained live AI or physical haptics.
OpenNI C++ syntax against real headers is weaker than target ABI linking/streaming.
The diagnostic service cannot actuate GPIO/I²C; source/lease tests are not MCU
watchdog evidence. RGB-only detections have no invented metric depth. Product-pair
calibration binding is not unique-unit binding. Actual camera motion and safe
routes remain unknown. See docs/phase5/SOFTWARE_HANDOFF.md for remaining gates.

## Phase 6 RGB scope

Live RGB tests establish only the measured board/camera acquisition and virtual
processing path. Host receive timestamps cannot establish exposure latency,
physical duplicate frames or V4L2 device losses; those fields remain unknown.
Three-minute runs cannot establish long-duration memory stability, power or thermal
safety. The driver-buffer comparison has one short run per condition and no
randomization; it is engineering diagnosis, not a statistically validated benchmark.
Depth opening/registration, calibrated geometry, physical motors, wearable fit,
accelerator execution and participant benefit remain separate unvalidated gates.

## Phase 7 perception qualification

CPU execution is measured; QNN/NPU and quantized inference are unavailable/untested.
The45-frame model comparison has one fixed-order run per case; no accuracy/identity
labels or independent-subject statistics. Live tracking produced zero confirmed
observations; persistence is not reliable identity validation. Background translation
cannot resolve foreground dominance, rotation, zoom or parallax. Relative image
motion supplies no calibrated metric distance, velocity or TTC. Parent RSS grew
131072bytes in the last30 telemetry samples of the180s run; no leak-free or
long-duration stability claim. Thermal zones are unqualified telemetry, not wearable
thermal safety. Whole-system OOM, participant benefit, depth and physical haptics
remain separate gates. The synthetic overlay is an illustration, not camera proof.

## Phase 8 limitations

The added engine is a virtual research boundary and additive RGB diagnostic, not a
validated physical warning controller. Real depth and registration are unqualified;
RGB always abstains. Four synthetic seed blocks, oracle identities, one-frame false
positives and trajectory-based labels constrain rankings. The same-score control
was post-hoc. Uncertainty gating creates four complete misses; fewer false cues do
not establish safer behavior. Equal-urgency aging does not prevent every starvation
case. Legacy proposal cooldown may delay retries after delivery refusal. Raw detector
confidence/std and smoothed evidence are not calibrated probabilities. Logical motor
duration reservations are not measured electrical duty or human comfort. Tiny
cross-platform generated-input differences break byte hashes even though labels and
outcomes match. No frozen-input interchange loader was implemented. See Phase8 audit.

## Phase 9 wearable limits

No MCU flashed, BLE provisioned, physical button/motor operated or power/thermal/
endurance measured. Driver count/profile and actual cutoff/EN access are unresolved;
current pinout documentation does not establish EN exposure on photographed boards.
Timers/watchdog and mux HAL compile but require actual fault/latency measurements.
Physical safety does not follow from virtual duty or ACK tests. Default firmware
has BLE/actuation off; physical build requires approved profile and operator consent.
BLE host security is qualified in software boundaries only, defaulting to Linux
BlueZ with pinned backend internals; other OS verifiers fail closed. Perceptual
pattern distinction/comfort and accessibility remain untested. Native and PTY RTT
samples are correlated one-host software measures, not physical or population data.

## Phase 10 integration limits

Only synthetic/native risk-to-ACK integration and30 previously recorded CPU pairs
were tested. New board/camera smoke is unavailable (ADB0 targets); old hardware
results do not validate this source. Camera-to-wearable metric guidance remains
unqualified and GUIDANCE_ENABLED is unreachable. BLE/electrical/cutoff/watchdog/
physical onset and human recognition remain unmeasured. Source timestamps, actual
host processing and simulated device time are distinct; no physical E2E latency.

The fault harness mixes semantic health notifications with actual host/native/IPC
faults, explicitly labeled. Its14 configurations reuse one40-frame template and
are not independent subjects. Model/tracking durations nest in pipeline time.
Three baseline ACK timings are descriptive only. Same-host frozen replay passes;
cross-platform replay remains untested. Bounded histories and peak RSS do not prove
long-duration memory/thermal stability. Existing risk/cooldown and scientific
limitations remain, with no claimed adaptive-method safety gain.

## Phase 11 depth qualification

434 software tests do not establish live depth, physical scale/accuracy/repeatability,
registration, clock/mount stability or sensor latency. Legacy Astra USB initialization
remains blocked. The new module is an offline/diagnostic boundary, not installed live
depth guidance. TUM30-pair replay is development-only, publisher/default calibrated and
approximately synchronized; no metric hazards qualify. Synthetic positives/negatives
only exercise algorithms. Robust ROIs can accept coherent background; temporal near
steps can be false, far steps delayed; uncertainty and slope proxies lack empirical
calibration/covariance. TTC needs explicit stationary/same-ray/constant-velocity evidence.
No ground/cane transform, wearable electronics, human benefit or novelty is validated.

## Phase12 experimental release

452 local tests/4 hardware skips and exact same-host synthetic replay establish
software contracts, not target/physical/human readiness. Five seed blocks over reused
templates lack independent-session power. Gated6 complete misses/26 late versus
fixed-risk4/22 prevents a safety-improvement claim. Legacy health is on-change, unlike
per-tick new availability; its additional duty/eligibility gates differ. Review hashes
do not authenticate humans or prevent omitted disagreements. No new independent real
hazard labels, actual BLE/security/power/thermal/endurance measurements or unknown-vulnerability assurance. ASan runtime stalled; UBSan/randomized tests are not memory-safety
proof. Private permissions do not retroactively secure old archives or exclude admins.
Systemd deployment remains uninstalled and target validation NOT TESTED.

Phase13 privileged Astra open still fails on6.8.0-1089-qcom with pinned2.3.0.86 SDK.
Raw USB handle open is not SDK Device::open or a depth frame. Missing OUT01 alone
cannot establish cause. Live metrology/guidance remains blocked; no alternative qualified.

Phase14 metrology is analytically tested, not a measured camera qualification. Actual
Astra K/distortion, units, alignment, exposure clocks and cane pose/error domains remain
unknown. Public zero/tiny plane residuals are numerical correctness only. Within-mask SD
is not sensor accuracy or temporal repeatability. Conditional bounds require independently
justified components. Session bootstrap needs real independence, not renamed recordings.
Surface estimator is not enabled in the production runtime; no moving-cane guidance.

Phase15 source/compile/native/PTY work does not establish a physical wearable. XIAO/
four-driver inventory, independent cutoff/back-power design, battery/power-path and
actual assembly remain unconfirmed. Real radio security/delivery, flash persistence,
I²C stall cutoff latency, vibration onset/current/thermal/comfort/accessibility remain
unmeasured. RTP counts and candidate pattern names are not calibrated strength or
perceptually validated directions. Only bench permission exists; real hazard routing
and moving-cane guidance remain disabled.

Phase16 is host software/recorded/native validation, not a new VENTUNO or motor result.
Initial ADB daemon listener permission failed; it was not a valid inventory. Python
worker/supervisor scheduling is soft real-time; arbitrary GIL starvation/uncooperative
plugins cannot be guaranteed bounded. Real adapters have their own deadlines, but
actual board/radio/cutoff timing needs measurement. Legacy depth metadata lacks qualified
clock/mask/mount/source bindings; no metric value emitted. Native ACKs and30 recorded
frames do not establish physical latency, user benefit or independent subjects. Power/
thermal warning hardware adapter and physical guidance remain unavailable.

## Phase17 physical reliability limits

No actual mass/balance/dimensions/CAD fit, supply/certification, power waveform, ambient/
case temperature, cable fixture, BLE wearing trial or endurance acceptance was measured.
Read-only sensor tooling and synthetic arithmetic are software evidence. RSS covers
only coordinator; cooling state/frequency do not prove throttling. Linux/sampler timing
is not hard real-time and cannot replace independent motor-energy cutoff.

## Phase18 empirical limits

The gate raises complete misses8→24 while reducing false cues95→63 on160 synthetic
hazards. New seeds reuse known templates/oracle identities and future-trajectory labels.
Global calibration hides severe poor-depth/motion miscalibration. Camera-motion scenes
have no hazards; eight-second resets do not establish sustained4/min cue rates. Causes
are inferred; no independent real annotation, physical latency or user benefit exists.

## Phase19 research release limits

685 software passes do not qualify live depth, physical motor/cutoff/watchdog/reboot,
BLE, power/thermal/mount/cable/endurance or human comprehension. Native outputs are
callbacks; supervisor matrix assumes revoked operator, Coordinator verified separately.
All participant materials are drafts with institution/PI/data/compensation/exposure TBD.
No new hardware or human trial, office contact, certification or approval was performed.

Phase20 fresh audit: no connected ADB target or exposed Mac USB inventory; current
installed deployment/firmware cannot be verified. macOS ASan positive/negative-control
executables time out; Linux verification is separately reported.300s repeated synthetic/
native lifecycles bound only own-process resource regression, not continuous sensor,
worker/system memory, physical power/thermal/endurance or leak freedom. Service contract/
syntax checks do not establish target executable/device/library/output permissions.
Full remaining-work register and physical/research NO-GO: docs/phase20/MASTER_STATUS.md.
