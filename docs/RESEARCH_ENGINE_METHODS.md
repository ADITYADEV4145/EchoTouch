# Spatial risk and tactile scheduling: exact implemented method

This event-level research engine extends Phase 0 without replacing its pixel tests.
Evidence is synthetic only. It does not infer objects, estimate tracks from pixels,
classify real environments or run on the wearable. Protocol v1 constants were recorded
in configs/research_engine.json before the full study. Algorithm A's tests passed
before B/C were added. Weights were not changed after inspecting held-out results.

## Runtime contract and geometry

`Track` contains ID, p=(x,z) in meters (right, forward), optional relative v in m/s,
observation timestamp, confidence, position/depth error scale, persistence, category
and motion-reliability flag. Only z>0 is supported. `Snapshot` adds monotonic seconds,
sensor health and supplied context. `read_events` replays schema-1 JSONL; no annotation
field is accepted by Track or Snapshot. Real adapters must establish metric geometry,
tracking identity, uncertainty meaning and ego-motion handling first.

Range d=||p||. Four sectors use bearing atan2(x,z) boundaries −30°, 0°, 30°.
For reliable constant velocity, closing speed is max(0, −p·v/d). Closest approach
occurs at t*=max(0, −p·v/||v||²), with zero-speed special handling, and miss distance
||p+t*v||. The collision-entry time is the first nonnegative solution of
||p+t*v||²=R², R=0.6m:

    a = v·v; b = p·v; c = p·p − R²
    entry = 0 if c ≤ 0
    entry = (−b − sqrt(b² − a*c)) / a otherwise

No future intersection is reported for zero speed, nonclosing motion or negative
discriminant. An entry time is a model-dependent estimate, not a certified TTC.
Prediction is disabled if motion is unreliable/missing, context is camera_motion,
effective reliability q<0.6 or uncertainty scale σ>0.35m. Closing speed and closest
approach are diagnostic outputs; no separate closing-speed score was assumed useful.
The motion ablation removes the predictive term and its urgency override.

## Algorithms A and B

A accepts fresh tracks with d≤2m, orders by increasing distance/ID and combines
eligible tracks in each direction. Unlike Phase 0's per-frame unbounded output,
this event baseline shares the output-capacity rules below. Sweeps use 1.5, 2.5, 3m.

B uses the same distance eligibility. Priority is 2*class_priority + band, where
class priorities are vehicle=4, person=3, obstacle=2, furniture/unknown=1, and band=2
for d≤1m, otherwise 1. Higher priority first, then distance and ID. It refreshes at
most every 0.6s; sweeps use 0.2 and 1.2s. These category rules are hypotheses, not
validated user preferences. Fixed classes can prioritize irrelevant nearby people.
This is not an exact reproduction of van Erp et al.'s torso display/filter protocol.

## Algorithm C and stages

Five unit-bounded terms:

    P = max(0, 1 − lower_range/4)
    M = max(0, 1 − entry/4) if estimable, otherwise 0
    F = max(0, 1 − |x|/max(z,0.1))
    T = min(persistence_s/1, 1)
    K = class_priority/4 (unknown = 1/4)
    S0 = .45P + .35M + .08F + .07T + .05K

Stage 1 uses this fixed score with q=1 and lower_range=d. It retains the shared
motion-reliability gates; it does not claim learned risk. Stage 2 applies supplied
context: crowded weights P=.35, M=.45; others unchanged. A density penalty subtracts
min(.01*max(n_fresh−3,0), .08). Sparse context changes the eligibility threshold by
−.03; crowded by +.06. Unknown context uses the fixed thresholds. Context is derived
from the generator family here, not predicted by a classifier.

Stage 3 uses lower_range=max(0,d−2σ), multiplies S0 by (.5+.5q), then applies the
context penalty and clips to [0,1]. The lower range is a heuristic caution margin,
not a calibrated confidence interval. Input noise is planar; real depth/covariance
conversion remains unimplemented. q<.2 or σ>1m makes a candidate unusable and emits
an explicit risk-level unknown state. Moderate uncertainty can increase cautious
proximity while disabling motion prediction. Scores are not collision probabilities.

Urgency is 2 for lower_range≤.65m or entry≤1s; otherwise 1 for lower_range≤1m or
entry≤2s; otherwise 0. A usable urgency≥1 track can bypass the score threshold.
Default enter/exit thresholds are .52/.38, adjusted by context. Hysteresis persists
only while observations keep the track active within the 0.5s freshness period.

### Scheduling and common output limits

All algorithms support at most two directional cues per step, a 0.2s minimum output
gap, a 0.15s pulse per sector and stale-observation rejection at age>0.5s. Sensor-failed
snapshots issue no proximity cue. Health-state transitions are recorded separately
and are excluded from hazard detection/burden. C can additionally flag unusable
uncertainty. Empty-but-healthy snapshots are not interpreted as a sensor failure.

C suppresses a repeated track for 1.2s after output unless urgency escalates above
its last reported level. Output gaps/capacity still apply to escalations. Eligible
unserved tracks accumulate waiting age; after .8s they rank ahead of nonoverdue tracks
at equal urgency. Ordering is urgency, overdue flag, risk score, range, ID. There is
no hard starvation guarantee under sustained higher-urgency load. Tracks from one
sector combine into a single cue with maximum score/urgency; internal track IDs are
for evaluation and do not imply the user can distinguish multiple objects from a cue.

There is no stale buffered cue queue: deferred candidates must be present and eligible
again in the next snapshot. Pending entries disappear immediately when absent. Active
state expires after .5s; history expires after cooldown+freshness. Sensor-failed snapshots
clear pending/active state. No wall-clock timeout operates while a source is silent.
This is offline notification logic, not an implemented BLE or motor watchdog.

## Calibration and learning boundary

`ReliabilityCalibrator` is a five-bin empirical observation-reliability table. The
supervision is verified *synthetic* correctness: 2D position error≤.25m for a genuine
actor, false for an injected detection. It does not label collision risk or user
relevance. Fit only on the 50 development sequences. In each confidence bin, output
(correct+1)/(count+2), the Beta(1,1)-smoothed Bernoulli mean (squared-loss posterior
estimate). An unseen bin retains the original confidence. This is not guaranteed
monotonic calibration. The fixed table is serialized with counts and successes;
byte size and descriptive prediction latency are recorded in provenance.json.

Validation and held-out Brier scores compare raw/calibrated observation correctness.
Calibration reports count all correlated observations descriptively; no frame-IID
standard error is calculated. Crowd-heavy bins can hide poor-depth/camera-motion
shift, so per-family calibration is exported. The table is frozen during evaluation;
there is no automatic self-training, online parameter update or personalized policy.

Stage 4 is intentionally untrained: synthetic geometric labels alone do not establish
human relevance or justify a learned prioritizer. A future lightweight model requires
adjudicated hazard/relevance labels, a stated pairwise-ranking or cost-sensitive
objective, session/person-disjoint train/calibration/validation/test partitions,
registered preprocessing, parameter/byte budget, measured latency, calibration,
external shift tests and a validated rollback baseline. Unsafe/unknown inputs must
remain explicit. Stage 5 additionally needs consented preference feedback, drift
monitoring, bounded safety-related changes and reversible state. Neither stage exists.

## Synthetic corpus, labels and split

Ten families cover stationary, approaching, crossing, crowded, sparse, poor depth,
partial occlusion, intermittent detections, camera motion and sensor failure. Each
sequence lasts 8s at 5Hz. Development has 5 seeds/family, validation 5, held-out 10
(200 sequences total). Seed sets are disjoint and validated. The same templates are
reused, so this is held-out stochastic instances, not unseen-family generalization.

Actors have known planar positions/constant velocities. Observations add noise,
spurious tracks, missing detections and fault intervals. Track IDs/classes/context
and approximate velocities come from the generator, not a perception stack. Crowd
actors primarily add noncollision distractions; there is no biomechanical movement
or occlusion rendering. Camera motion is coordinate jitter with unreliable motion,
not a full six-degree-of-freedom camera model. These limits materially simplify the task.

A hazard is a contiguous interval of positive-forward truth satisfying either future
body-circle entry within 3s (truth sampled at 20ms) or |x|≤.6m and 0<z≤1m. Onset/end
are quantized to the observation ticks. Deadline is min(onset+.8s, end). Labels do
not use A's distance threshold or C's risk score. This definition deliberately tests
predictive warnings; it does not establish the correct real-world warning deadline.
True direction is recorded each tick, separately from noisy measured direction.

## Metrics, splits and uncertainty

Replay each sequence unchanged across all 21 variants; verify the input hash. A cue
matches an active hazard only by actor ID **and** true sector at that time. First
matching cue establishes detection; subsequent cues can be redundant. A cue conveys
a new event if any matched hazard has not been seen; otherwise it is redundant when
another matched cue occurred within 1s. This is a declared event-burden proxy, not a
measured annoyance or recognition score. A combined cue counts once physically but
may match multiple same-direction hazards. Identity/direction matching is idealized.

Cue precision=matched physical cues/all physical cues. Event recall=hazards with
any matched cue/all hazards. These denominators differ: no F1 is reported. A hazard
without a cue is missed; one without a cue by its deadline is a deadline miss.
Latency=first cue−onset, conditional on detection; misses remain missing, not zero.
Empty denominators are null. Alerts/min normalizes by the full 8s exposure. Motor duty
is the union of clipped pulse intervals divided by four motors*duration. Health and
physical transport delays are not included. Raw CSV preserves counts and nulls.

Sweeps are evaluated on all splits; choose A/B alternatives using development only,
lexicographically minimizing deadline misses, misses, false cues, cue count and name.
Validation and held-out are not used to choose weights or promote a winner. No formal
noninferiority margin or participant study exists; do not claim safety preservation.

Feature ablations remove confidence, motion, context, cooldown, persistence, class,
direction score, proximity score, depth margin or density penalty one at a time without
retuning. Score ablations do not remove sector encoding or emergency distance guards.
`C_raw` is the calibration ablation. Stage comparisons change several coupled features
and are not isolated single-feature effects. Personalization is not applicable.

For uncertainty, pair runs by sequence, average differences over seeds within each
template, and bootstrap ten template means 4000 times (seed 9841). Export percentile
95% intervals. These are sensitivity intervals for a hand-designed synthetic mixture,
not sampling-based evidence about blind/low-vision users. No frame-IID tests or p-values.
Wall timing includes risk+health+scheduling per step; raw samples and sequence p95s
are saved. Serial execution and host state affect timing. No hardware claim follows.

## Public dataset and annotation specification

The machine-readable dataset_manifest.json records source, terms verification,
depth processing, label coverage, proposed split and acquisition status. No real
dataset has been downloaded or used. TUM's [current official page](https://cvg.cit.tum.de/data/datasets/rgbd-dataset)
states CC BY 4.0 data unless excepted; [file formats](https://cvg.cit.tum.de/data/datasets/rgbd-dataset/file_formats)
specify registered RGB-D, PNG depth/5000m and zero invalid. Ground truth is camera
pose, not complete object/hazard annotations. NYU and Washington terms remain unresolved
from retrieved primary text; JRDB's site links CC BY-NC-SA 3.0 but archive terms/scope
must be checked. Public availability is not assumed to authorize product training.

For acquired recordings, preserve archive/version/checksum, permissions, original
scene/subject split, intrinsics/extrinsics, depth units/invalid masks and timestamp
association. Annotate hazard ID, actor ID, onset/end, deadline, time-varying direction,
severity, visibility, uncertainty intervals and adjudication rationale independently
of scheduler outputs. Double-annotate a subset and report agreement. Unobservable
intervals require an explicit exclusion policy; the present fully observable synthetic
labeler/evaluator is not sufficient for partially annotated real data. Do not silently
score unknown real annotations as negative hazards.

## Artifacts and reproduction

Run the commands in README. The study writes metrics/calibration/error CSV, raw
inputs/annotations/decisions as compressed JSONL, effective configurations, model counts,
and source/lock/input hashes. Analysis adds default/sweep/ablation reports, template
intervals and six PNG/PDF figures. Separate evaluation/analysis provenance hashes
permit integrity checks. Timings and PDF metadata may vary on rerun; decision metrics,
inputs, labels and bootstrap intervals must reproduce. Use these as research artifacts,
not evidence of a safe mobility product.
