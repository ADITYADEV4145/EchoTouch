# Phase 8 experimental methods and dataset specification

This is an exploratory software study with synthetic metric inputs and separate
unannotated real-RGB abstention checks. It is not an evaluation of mobility benefit,
real hazard recall or human tactile recognition.

## Input, labels and provenance

Reuse `echotouch.research.scenarios.generate` unchanged: ten scenario families,
40 snapshots spaced0.2s over8s, planar simulated actors. Synthetic observation
coordinates contain Gaussian measurement noise (0.035m, or0.5m in poor_depth),
with a noise-scale proxy, confidence jitter, intermittent/occluded detections,
spurious detections and explicit sensor-health flags. Camera-motion cases include
lateral measurement perturbation and unreliable-motion flags. No monocular depth
or predicted label is treated as ground truth.

Labels come separately from latent noiseless actor positions and constant velocities.
A forward actor is labeled hazardous when its next3s trajectory (sampled every0.02s)
intersects a0.6m-radius envelope, or it lies in the near corridor (|x|≤0.6m,
0<z≤1m). Episodes end when that condition stops; deadline is onset+0.8s capped at
episode end. Direction labels use latent position and sector boundaries−30°,0°,30°.
These are operational simulator definitions, not validated human/body geometry.

A virtual cue matches a labeled episode only by oracle actor ID, correct labeled
sector and timestamp within the episode. An earlier cue is counted false under
this window definition, even if it might be useful early awareness. No lead-time
sensitivity study was performed. This label construction favors trajectory-aware
methods relative to proximity thresholds and limits interpretation of their ranking.
IDs are assumed correct in this study; real detection/association accuracy is not
measured. Injected spurious IDs last one frame, which favors persistence filters;
real persistent false detections are not adequately represented.

Source/label hashes per sequence are in inputs.json; generator, policies, config and
runtime are in the measured source archive/manifest. Synthetic generation is project
code; no third-party recording or model is redistributed in these result packages.
Real Astra captures stay private and have no independent hazard annotations. No
real-recording hazard accuracy is inferred from successful abstention.

## Splits and methods

Development seeds8100–8101, validation8200–8201, heldout8300–8303. Each seed is
used across all ten families:20 development,20 validation,40 heldout sequences.
No training, threshold optimization or heldout model selection was performed.
Policy file SHA-256 was frozen before the first run and remained unchanged.

| Method | Existing scheduler | Additional eligibility / comparison meaning |
|---|---|---|
| threshold | A | Current valid metric distance; common delivery limits/dedup |
| fixed | B | Existing category/distance priority and refresh; common limits |
| temporal | A | Add distinct-observation persistence |
| risk_fixed | C Stage1 | Fixed score and temporal support |
| risk_no_uncertainty | C Stage2 | Context score without Stage3 uncertainty scoring or strict outer gates; compound reference |
| risk_gated | C Stage3 | Temporal support plus uncertainty and camera gates |
| no_motion_gate | C Stage3 | Remove outer camera/context-motion gate, retain reliability prerequisites for metric motion |
| no_dedup | C Stage3 | Remove delivered-repeat gate and C cooldown; keep hardware-independent limits |
| risk_same_score_no_gate | C Stage3 | Same scoring/config/camera handling as risk_gated, remove only extra confidence/depth-uncertainty eligibility gate |

All methods receive identical observations, timestamps, labels withheld from engine,
input-capacity128, sector capacity2, one accepted pattern/tick, duration/duty and
notification limits. B retains its algorithmic refresh difference. Some comparisons
change several features by design; only the same-score control isolates that gate.
A/B are reused inside the common evidence/delivery wrapper, not claimed identical
to historical raw-baseline experiment settings. No ablation relaxes missing geometry,
sensor/controller/timing, freshness or physical-output gates.

The ninth control was added **after initial heldout inspection** exposed confounding
in the Stage2/Stage3 comparison. This is a disclosed post-hoc design correction,
not preregistered confirmation. All eight original outcomes are preserved unchanged,
with original640-run artifacts. Final720 configuration runs include that original
subset; they are not1,360 independent trials. No thresholds/weights/seeds were
changed to favor a method. All resulting comparisons remain exploratory.

## Measurements and statistics

Use existing event-level `metrics.evaluate`: missed, late, missed-or-late, false and
redundant virtual cues, precision/recall against simulator episodes, virtual delivery
latency and alerts/minute. A combined cue can cover multiple actors but counts once.
Report misses and late separately: their sum can hide complete misses. Redundancy
uses the existing<1s repeated-match definition. The motor_duty column is the legacy
cue-sector-time proxy, not actual motor duty. Per-motor reservation/refusal/violation
checks are separately recorded from the virtual duration ledger at every step.

Engine delivery is virtual acceptance with immediate automatic virtual ACK in these
runs. No physical motor, wireless or human acknowledgment latency is measured.
Sensor recovery measures unavailable-input-to-next-healthy-input duration, not time
to a safe route or successful alert. Queue saturation and duty refusals are not
successful deliveries. Wall-clock processing percentiles are descriptive CPU costs,
not independent statistical subjects or hard real-time bounds.

Paired uncertainty intervals resample entire heldout seed blocks across all ten
families,2000 bootstrap draws, seed8449. Only four blocks exist; templates share
structure and confidence/noise mechanisms. These conditional exploratory intervals
are fragile and do not support population-level safety claims. A degenerate[0,0]
interval means no variation in this small composite count, not equivalence or safety.
No p-values or multiple-comparison significance claims are reported.

All families, seeds, failures and successful settings are included in CSV. Pure
motion-gate ablation produced identical aggregate outcomes here; that is insufficient
evidence of useful test coverage or motion-gate irrelevance. Independent recorded
sessions, persistent false positives, source/identity errors and operational-label
sensitivity are necessary before stronger research claims.

## Licensing and portability status

No root LICENSE file was present during this audit. Do not imply that public source
or generated artifacts carry a permissive redistribution license; the repository
owner must decide that separately. No third-party dataset or model is included.

Seeded regeneration is numerically close but not bitwise identical across tested
host/board runtimes. Inputs differ≤4.45e-16, while labels, events and non-timing
metrics match. Report the failed input-hash gate explicitly; strict cross-platform
comparisons should replay one frozen serialized input stream. This does not alter
the within-run identical-input comparisons. See evidence/cross_platform.json.

## Interpretable mathematical formulation

Let an observed track have planar position p=(x,z), range d=||p||, raw confidence q,
noise-scale proxy σ and persistence a. In Stage3 define lower range
ℓ=max(0,d−2σ); Stages1/2 use σ=0,q=1 for scoring. With reliable velocity v, compute
τ as the first nonnegative constant-velocity intersection with the0.6m circle:
solve ||p+τv||²=0.6², retaining approaching roots. Missing/unreliable motion yields
no τ and a zero motion term, never an invented velocity. Motion also requires
q≥0.6, σ≤0.35m and context other than camera_motion.

The existing five normalized terms are:

- distance: max(0,1−ℓ/4);
- motion: max(0,1−τ/4) if τ exists, otherwise0;
- direction: max(0,1−|x|/max(z,0.1));
- persistence: min(a/1s,1);
- class: fixed category priority/4 (vehicle4, person3, obstacle2, furniture/unknown1).

For weights w in the versioned policy, score is
`clip((sum_j w_j term_j) * (0.5+0.5q) − density_penalty, 0, 1)` in Stage3.
Stages1/2 omit the confidence multiplier. Density penalty is
`min(max(n−3,0)*0.01,0.08)` only when contextual scoring is enabled. Crowded context
uses its separate pinned weights. This is a heuristic priority score, not a
collision probability. Lower range≤0.65m or τ≤1s gives urgency2; otherwise lower
range≤1m or τ≤2s gives urgency1; otherwise urgency0. These simulator design values
are not validated safety distances.

Eligibility is a conjunction of measurement availability, freshness, source/output
health and method-specific temporal/uncertainty gates. Scheduling then uses the
existing hysteresis, urgency/score ordering, equal-urgency aging, sector grouping and
cooldown; delivery applies minimum spacing, burden, intent TTL and duration budgets.
This is a deterministic rule policy, not a solved globally optimal control problem.
The study examines the multiobjective trade-off between misses, late cues, false
cues and burden without assigning a learned safety-cost scalar or selecting a
winning policy on heldout data.

With N≤128 candidates and H≤32 history entries, retained state is O(NH) plus bounded
ACK/delivery history. A step scans bounded histories and uses existing sorting for
arbitration: O(NH+N log N), apart from bounded pattern/ledger bookkeeping. Empirical
CPU timing includes full trace construction, not serialization or physical delivery.
