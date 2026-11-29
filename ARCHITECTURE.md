# Architecture and contracts

## Phase 3 current integration

`vision.recording.PNGRecording` streams hash-checked registered PNG pairs;
`vision.detector.YoloXNano` performs actual pinned CPU inference; `vision.pipeline`
estimates box geometry/tracks; `vision.scene` builds typed current-view depth evidence
and explicitly framed history. `vision.navigation` separates observed, predicted,
uncertain and source-failure events and conservative unavailable guidance.
`spatial_runtime` adapts object and depth-surface observations to identical A/B/C
Snapshots. `tactile` adds versioned explicit preferences, shared budget, priority
interruption and five virtual patterns. `phase3.demo` writes decision traces and a
developer dashboard; `phase3.experiments` remains a separate synthetic event study.

No offline real frame supplies ground-truth hazard labels. Unknown camera motion
inhibits predictions and world accumulation. Camera-left/right is not stable user-
or world-left/right while a cane sweeps. Conditional guidance needs independent
motion/body/ground evidence unavailable in the recording. File/model errors abort
with unavailable output and partial evidence. No live acquisition supervisor,
physical radio, actuation or target accelerator is validated by this integration.

Phase 2 starts from the audited implementation. The proposed physical mounting is
now an upper-cane removable enclosure, not a validated chest badge. Hardware quantities
and submitted boards remain fixed; no motion sensor or wrist controller is assumed.
See [Phase 2 acceptance](docs/PHASE2_PLAN.md) and [correctness report](docs/phase2/PHASE2A_REPORT.md).

The separate [deployment architecture](docs/deployment/ARCHITECTURE.md) allocates
OAK, Linux CPU, optional Qualcomm inference and wrist firmware responsibilities.
It is a gated bench design; no adapter changes the working research path.

Target: Input → Perception → Spatial Tracking → Risk Assessment → Alert Scheduling
→ Haptic Encoding → Output. Phase 0 supplies the depth-only path described below.

## Current event-level research path

`research.events` validates metric Track/Snapshot/Cue messages, separately from RGB-D
Frame. `research.risk.assess` returns inspectable terms, urgency, reliability and motion
diagnostics. `research.scheduling.EventScheduler` implements A/B/C with shared output
limits and logged reasons. `research.calibration` holds a frozen development-fitted
reliability table; `research.io.read_events` replays normalized JSONL.

`research.scenarios` generates observations and separate truth-only Hazard labels.
`research.metrics` matches cues by true actor/direction. `research.study` replays every
variant on identical inputs and exports raw records/provenance. Analysis is separate.
Risk/scheduling modules do not import or accept Hazard labels. The Phase 2B increment
adds `vision` for provided image detections plus registered RGB-D to metric tracks;
it has no pretrained inference or validated physical transport. Exact historical
formulas: docs/RESEARCH_ENGINE_METHODS.md.

## Phase 2 perception increment

`vision.contracts` validates camera intrinsics/calibration provenance and detections;
`vision.depth` projects robust box-depth summaries or explicit unknowns;
`vision.tracking` performs bounded overlap association; `vision.pipeline` emits
Snapshot plus per-box observations and measured processing time. Runtime labels
never come from scenario Hazard truth. Camera motion defaults unknown; verified
stationarity is an upstream evidence requirement, not an estimate made by this code.
See [increment specification and limitations](docs/phase2/PERCEPTION_INCREMENT.md).

## Phase 0 pixel path

| Stage | Phase 0 contract | Future work |
|---|---|---|
| Input | `RGBDSource.__iter__() -> Iterator[Frame]`; synthetic or NPZ | Video, laptop RGB, OAK adapters |
| Perception | `observe(Frame, Config) -> tuple[Observation, ...]` | Detector, calibration, segmentation |
| Spatial tracking | Absent; image sectors have no object identities | Metric tracks, ego-motion, covariance |
| Risk | Distance test only; no probabilistic risk model | Interpretable candidates and motion prediction |
| Scheduler | `ThresholdScheduler.schedule(observations, timestamp) -> list[Alert]` | Fixed-priority and adaptive schedulers |
| Encoding | `encode(Alert, Config) -> Pulse` | Co-designed vocabulary, priorities, arbitration |
| Output | `HapticOutput.send(Pulse)`; `HapticSimulator.state_at(t)` | Mock transport, real BLE and firmware |

## Frame semantics

`Frame(timestamp_s, rgb, depth_m, confidence)` uses sequence-relative, nonnegative,
finite seconds. Pipeline and replay require strictly increasing time. RGB is uint8
H×W×3; depth is floating point H×W in meters; confidence is H×W in [0,1]. Synthetic
RGB/depth share pixel coordinates. Input adapters must perform registration and unit
conversion, declare intrinsics/extrinsics and timestamp alignment before deployment.
NPZ schema 1 stores `schema_version`, `timestamps`, `rgb`, `depth_m`, `confidence`;
pickle loading is disabled. Replay is eager within the archive, not streaming at scale.

NaN, infinite, zero and negative depth are invalid observations. Confidence is a
provided quality score, **not a calibrated probability**. A source with no metric
depth must explicitly mark it missing; RGB alone cannot promise a metric distance.
The frozen Frame wrapper does not freeze the NumPy arrays: callers must treat them
as read-only while processing. No implicit cross-thread ownership is provided.

## Baseline behavior

Four contiguous horizontal column groups have nearly equal width. In each group,
finite positive depth with confidence ≥0.5 is eligible. At least 50% eligible pixels
are required by default. Since Phase 2A the minimum must also have three
depth-consistent pixels in a same-sector 3×3 neighborhood. Tolerance is max(0.05 m,
5% of depth). This rejects isolated near pixels but can miss sub-support obstacles.
The archived Phase 0 used the unrestricted minimum. This reduces each sector to `Observation(sector,
distance_m|None, valid_fraction)`. It is not an object detector or a bearing estimator.

Every valid sector at distance ≤2m produces a proximity event on every input frame.
No hysteresis or cooldown is silently added to system A. A separate health monitor
emits `sensor_unknown` on changes to the set of unknown sectors and `sensor_recovered`
when it becomes empty. Unknown feedback is two 80ms all-motor pulses separated by
80ms; proximity is a configurable 200ms single-motor pulse. Defaults are experimental.
Health events are excluded from proximity alert counts but retained in pulse output.

The simulator uses half-open pulse intervals [start, end) and maximum intensity when
pulses overlap on the same motor. Repeated alerts can therefore become sustained
activation. It keeps an offline event list and has no real-time deadline guarantees.
Status patterns can overlap proximity patterns; they have no arbitration, acknowledgment,
or recognition evidence. Already emitted pulses finish even when a sensor recovers.

## Future boundaries (design only)

Since Phase 2A, `Snapshot.sensor_ok=None` means no independent source assertion.
An unknown health state only recovers on explicit true health plus usable fresh
observations when present. Detection disappearance alone never establishes recovery.
The virtual host checks ACK and source deadlines at ACK admission and queues a STOP
on closure; physical stop delivery remains unimplemented and unverified.

Track message: ID, timestamp, position/bearing convention, velocity, covariance,
depth validity, confidence and last-seen time. Risk candidate: track ID, urgency,
score with units/interpretation, expiration and reason. Scheduled cue: stable ID,
priority, expiry, encoding and suppression reason. BLE envelope: schema version,
sequence ID, TTL, payload and integrity fields; acknowledge delivery separately
from actual motor motion. These are planned interfaces, not implemented classes.

Tests exercise input validation/replay, depth reduction, scheduler boundaries,
synthetic reproducibility, encoding, motor expiry and end-to-end timing. Future
stages must add independent contract tests before integration.

## Phase 5 Astra Pro and UNO Q boundary

Separate UVC RGB/OpenNI depth samples → explicit calibration/timing gate → existing
spatial runtime and A/B/C → virtual wrist and optional USB/ADB UNO Linux service.
The bounded latest queue, inference/source deadlines and session/ACK checks prevent
stale virtual output. Missing registration yields 2D-only detections with unknown
object distances. A shared loopback dashboard exposes state and private recording;
no physical actuation endpoint exists. The future Linux-to-MCU RouterBridge and
electrical watchdog remain hardware work. See docs/phase5/PROTOCOL.md.

## Phase 6 live Astra RGB path

The exact Linux Astra UVC adapter uses a disposable OpenCV worker with bounded
open/read deadlines. One acknowledged shared RGB slot transfers pixels; the parent
makes one owned read-only copy before ACK. RGBStream owns acquisition, a bounded
latest-frame queue and the seven-state fault/recovery machine. The existing run
entrypoint consumes that queue directly and retains LivePipeline, A/B/C and the
shared dashboard. Faults discard queued frames and invalidate stale display state.
No parallel application or additional acquisition queue is introduced. Observation
input_kind distinguishes live and recorded RGB; missing depth forces distance
abstention and suppresses all UNO arm/pattern commands from RGB-only processing.

## Phase 7 RGB perception boundary

The existing YOLOX416 decoder and conservative Tracker are reused. A persistent
inference process owns its model session, with a bounded shared pixel slot and
one request in flight. Runtime faults terminate that worker, export unavailable
perception and leave Phase6 acquisition independent. The new RGB v1 diagnostic
observation is additive to LivePipeline rows. Its Tracker receives BoxObservation
with no metric position, so image-space identities never enter the metric hazard
scene. A separate background-flow diagnostic exposes uncertain pixel motion;
distance/metric velocity/TTC remain null. Existing registered RGB-D tracking,
scene memory and A/B/C scheduling are preserved. The optional shared dashboard
shows diagnostics; headless mode performs no image encoding.

## Phase 8 evidence and intent boundary

research.intelligence.HazardEngine wraps existing EventScheduler and VirtualWrist.
EvidenceFrame → bounded per-source histories → measurement eligibility → existing
risk/scheduler → HapticIntent → virtual acceptance → ACK/expiry. Probability stays
null; raw scores, availability and heuristic score remain separate. Source changes
reset evidence but preserve output budgets. No physical transport exists here.
LivePipeline emits additive hazard_intelligence diagnostics; it preserves legacy
A/B/C output paths. RGB geometry is always unavailable. See docs/phase8/STATE_MACHINE.md
for temporal/cancellation/queue invariants and limits, including lack of unconditional
lower-priority fairness and legacy proposal-based cooldown.

## Phase 9 wearable transport boundary

wearable.protocol v3 is explicitly distinct from legacy v1/v2. Host → shared Client
→ NativeLink / POSIX SerialLink / optional BleLink → MCU Controller → existing Wrist
pattern/duty core → gated mux/DRV HAL. Core overrides default zero, preserving v2.
The XIAO project owns USB framing, deferred BLE fragments, GPIO buttons, timer EN
cutoff and independent MCU watchdog. Compile-only images remain motor-disabled.
Phase8 is not automatically connected to this boundary. No RGB perception can
implicitly enable physical output. See docs/phase9/PROTOCOL.md and SAFETY_AND_BUTTONS.md.

## Phase 10 unified diagnostic runtime

Existing run.py selects runtime.Coordinator via --runtime-config; legacy paths stay
compatible. It owns startup/validation, existing RGBStream/IsolatedDetector/LivePipeline,
Phase8 evidence, v3 Client/native firmware, supervisor and cleanup. Native local
acceptance is separate from firmware ACK/refusal and feeds explicit feedback.
Serialized source clocks and host emission timings are labeled; physical latency null.

The capture queue retains latest-frame backpressure and now supports bounded
nonblocking drop metadata callbacks. A process-owned trace sink isolates filesystem
I/O, enforces queue/event/file limits, and terminates on stall. Source/input/config
snapshots and run-scoped causal metadata support replay. Optional loopback dashboard
is read-only. Physical guidance is refused regardless of config/healthy mocks.
See docs/phase10/STATE_MACHINE.md for exact transitions and evidence limits.

## Phase 11 modular depth boundary

rgbd.DepthSource → owned DepthFrame → Validator → one-use Synchronizer → versioned
calibration/mount checks → robust association → existing Tracker + DistanceFilter
→ offline EvidenceFrame. Astra reuses existing OpenNIDepth in a bounded worker;
recorded and synthetic origins remain explicit. No SDK is substituted or flashed.
The existing RGB/runtime pipeline is unchanged. Live qualification is unreachable;
missing depth clears metric state. API/schema/geometry and limitations are documented
in docs/phase11/DEPTH_API.md and CALIBRATION_AND_METHODS.md.

## Phase12 release/annotation boundary

Shared jsonio supplies strict bounded parsing beneath runtime/model/policy, preserving
old runtime.config import paths. Replay reads bounded binary records; runtime creates
private output leaves. phase12 tools audit receipts, author/review manual annotation
contracts, freeze/replay existing study inputs and export profiles. Labels remain
outside scheduler inputs. Deploy preflight/launcher permits headless live RGB only,
transport none, no physical activation. Systemd template is uninstalled; all actual
qualification gates remain distinct. Existing application entry point is unchanged.

## Phase14 metrology boundary

Additive echotouch.metrology consumes existing DepthFrame/Calibration contracts and
explicit depth-grid support; SurfaceEngine wraps existing Validator and latches source/
clock/mount faults. SurfaceResult exposes distance-or-null, origin, timestamp, calibration/
profile IDs, conditional error envelope, dispersion and reasons. Legacy Synchronizer
remains pairing authority. Live/recorded profiles always abstain; no production hazard/
actuator wiring. Profile bundles pin geometric/evidence companions. See
docs/phase14/METHODS.md and docs/phase14/REPRODUCE.md.

## Phase15 — independent wristband bench endpoint

Version4 echotouch.wristband reuses the bounded host/framing/USB/BlueZ transport via
default-preserving factories. Legacy v3 remains unchanged on wire and firmware. New
phase15 MCU core owns four independent RTP timelines, per-command source expiries,
aggregate duty, fault and persistent emergency gates. Navigation ENABLED is reserved/
unreachable; explicit permission is BENCH_TEST only. No perception-to-physical route
added. Electrical cutoff/driver inventory and actual wearable qualification remain open.

## Phase16 — one coordinated event route

Schema2 extends the existing Coordinator/echotouch.run entrypoint with explicit modes,
a bounded delivery task and separately scheduled Supervisor. One camera read/inference
call is in flight; existing process-owned capture/model/logging remain. Frame/decision/
intent/command IDs link causal v2 ledgers and delivery events. T0 uses host receipt only
for live input; recorded/event clocks stay separate, physical T8 unavailable. Native
simulation uses v4; real RGB/legacy depth stays metric-unqualified. Physical bench is
a separate interactive single-motor action, not guidance. Schema1 and old APIs preserved.

## Phase17 optional reliability diagnostics

The existing schema2 Coordinator optionally owns HealthMonitor through a checksummed
health_profile. Bounded read-only Linux sampling feeds the same supervisor, trace and
summary; critical/unknown-required/stale sensors revoke permission. Sensor labels and
thresholds are explicit and unqualified by default. The diagnostic endurance wrapper
selects the same runtime with no transport; no new perception or safety authority.
Camera stays near cane handle; compute is carried separately. See docs/phase17.

## Phase18 research evaluation boundary

Existing Phase12 runner accepts optional detailed evidence traces without changing
default logical behavior. Phase18 adds independent label/review contracts and offline
metrics/statistics/figures; no production perception/scheduler/transport changed. Labels
remain outside algorithms. Real strata fail closed without eligible independent labels.

## Phase19 research release boundary

Five release names delegate to the existing Coordinator. Inspect/diagnostic default,
native-only explicit enable and pulse, physical-link/mismatch refusal, no executable
supervised/public guidance. Evidence auditing, record completeness and release bundle
integrity grant no hardware/institutional authority. Existing lower-level bench remains
separately guarded/unqualified. All physical/participant gates remain NO-GO.
