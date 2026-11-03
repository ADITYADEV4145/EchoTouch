# Architecture and contracts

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
