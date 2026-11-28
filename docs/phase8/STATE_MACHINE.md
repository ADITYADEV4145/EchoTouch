# Evidence, intent and delivery state machine

A/B/C remain algorithm identifiers: threshold, fixed priority and candidate risk.
They are **not** the three urgency levels. Haptic intents use separate `urgent`,
`awareness` and `context` priorities. No historical baseline or tracker is replaced.

| Stage | Evidence / transition | What it does not establish |
|---|---|---|
| object_detected | New source/epoch-scoped track ID | Relevance, spatial danger or correct classification |
| potentially_relevant | Repeated observations / semantic evidence | Metric position or alert eligibility |
| evidence_supported_spatial_hazard | Explicit metric provenance and policy support | Independent hazard ground truth |
| alert_eligible | Evidence gates pass; existing scheduler proposes cue | Delivery: spacing, arbitration, burden and duty can still refuse |
| virtual_accepted | Existing virtual wrist accepted the pattern | Physical motor onset or user recognition |
| acknowledged | Explicit virtual ACK, automatic only in simulation mode | Real BLE or human acknowledgment |
| expired / cancelled / resolved | ACK TTL, source/controller fault, shutdown or track expiry | A verified hardware cutoff deadline |

`state`, `alert_state` and `last_delivery_state` are separate axes; the trace retains
input frame/candidates, geometry provenance, sensor/controller/timing flags,
observation age, evidence history, score terms, missing evidence, scheduler reason,
priority, intent/pattern, delivery/refusal and CPU processing time. A normalized
heuristic score is never a calibrated risk probability. That probability field is
null. Confidence means raw detector score or an explicitly named history heuristic.

## Temporal and geometric contract

Inputs are serialized in one monotonic clock domain. Duplicate/out-of-order frames
cancel active virtual output, clear temporal/scheduler state and retain the last
accepted watermark. ACK timestamps must follow that watermark; callers must serialize
ACK and frame events. Future/regressing per-track observations do not accumulate
valid support. A repeated timestamp is not a second independent observation.

Candidates are capped128, histories32 samples, unmatched retention0.6s. Distinct
observations and elapsed time determine persistence, not an upstream assertion of
object age. Exponentially weighted confidence/time decay is diagnostic, not a
trained reliability estimate or an additional hidden eligibility weight. The
calculation is anchored at the latest observation to avoid numerical underflow.

Source, calibration or epoch change cancels old pending output and resets scene
state. IDs encode source/calibration/epoch/track; they are scoped to the engine/run,
not globally unique identities across independent recordings. Budget, delivery
history, duty reservations and global spacing survive scene resets. Category changes
and explicit inconsistency flags clear support. Occluded objects retain history but
cannot generate a current warning. Missing tracks resolve after retention expiry.

RGB adapters always set geometry unavailable, ignore any injected monocular metric
fields and abstain, including empty RGB scenes. Only explicit `synthetic_metric` or
`recorded_validated` geometry with provenance can reach metric scheduling. The
recorded_validated tag is an upstream attestation requiring calibration/timing QA;
no real recorded-depth adapter or calibration was qualified in Phase8.

## Default gates and configurable scores

Default operational/research wrapper: risk_gated. Require available source,
controller and timing, usable metric geometry, current visible noncontradictory
measurement≤0.25s old,≥3 distinct observations over≥0.4s, confidence≥0.6,
depth-standard-deviation proxy≤0.35m, and no camera_motion context. Suppress repeats
for1.2s after actual virtual acceptance. These are unvalidated design thresholds,
not clinical or navigation safety margins. Risk weights are versioned/configurable;
probability calibration is absent. Image motion remains a diagnostic field and never
fills distance, metric velocity or TTC.

The existing risk assessor supplies distance/motion/direction/persistence/class
terms, context adjustment, score hysteresis and urgency. Its original defaults are
preserved. Stage1/2/3 differences are documented in the methods; “without uncertainty”
Stage2 is a compound comparison. The added same-score ablation isolates the stricter
outer uncertainty gate while retaining Stage3 scoring and camera handling.

## Arbitration, timeouts and bounds

Existing EventScheduler owns pending candidates, grouping and ordering. Capacity2
sector cues, at most one accepted pattern per tick, minimum spacing0.2s (B also keeps
its historical0.6s refresh). Existing C cooldown/hysteresis remain. Within equal
urgency, waiting≥0.8s gains precedence over score; higher urgency still wins. Pending
age>1.2s is explicitly expired before reassessment of fresh evidence. There is **no
unconditional lower-priority delivery guarantee** under sustained urgent traffic,
source faults or a finite burden budget. Expiration makes starvation observable;
it does not turn it into successful delivery.

Controller input is explicitly virtual, with required virtual_patterns_v1,
bounded_duration and cancellation capabilities. It is not discovery of actual
hardware. Spatial vocabulary reuses left_obstacle, ahead_obstruction and
right_obstacle; two image sectors share the center pattern. Each is150ms, with
intent deadline/expiry400ms. No new motor/intensity combinations or validated
pattern-recognition claims are introduced. Phase8 does not enable a system-status
motor pattern; truthful unavailability is exported as diagnostics. Existing legacy
virtual health outputs remain separate.

Default burden4 notifications per rolling60s; each independent8s study starts a
fresh engine, so this implements a ceiling of4 patterns per sequence there. Default
per-motor duration reservation≤0.5s in a2s window. Full prospective pulses are counted
conservatively, including reservations later interrupted: these are logical duration
limits, not electrical, thermal, energy or human-comfort limits. All variants share
these limits. Refusals are logged and never credited as delivered alerts.

Existing virtual-wrist pattern preemption/duplicate rules remain. Normal spatial
patterns150ms finish before the200ms minimum spacing; urgency does not bypass that
spacing. Emergency/source/controller cancellation interrupts immediately in virtual
time. This is not proof of firmware or motor stop latency.

Accepted intents await ACK at most400ms. Negative/late ACK cancels virtual output;
expired ACK forces an explicit unavailable decision. Duplicate/terminal ACK never
replays a pattern. ACK history is capped128; terminal history can be evicted with a
trace event. No failed physical link can be interpreted as successful delivery.
There is no Phase8 physical transport at all: physical_output is always false.
