# Methodology

We evaluated three interpretable notification algorithms using an event-level spatial
replay engine. The engine accepts timestamped tracks containing planar position,
relative velocity where reliable, detection confidence, depth-error scale, persistence,
category and context. Tracking and perception were not evaluated: identities and
semantic metadata were provided by a synthetic generator. No real recordings or
human participants were included.

Algorithm A generated distance-threshold candidates in four bearing sectors. Algorithm
B combined a fixed category ranking with two distance bands and a fixed refresh period.
Algorithm C used a weighted sum of proximity, predicted body-envelope intersection,
frontal relevance, persistence and category. We evaluated fixed scoring, context rules,
and uncertainty-aware scoring as separate stages. The uncertainty-aware stage used a
cautious range margin and suppressed unreliable motion estimates. Risk scores were
heuristic priorities, not probabilities of collision. Complete equations, weights,
gates and configuration values are specified in docs/RESEARCH_ENGINE_METHODS.md and
configs/research_engine.json.

All algorithms shared a two-cue capacity, four directional channels, a 0.2s minimum
output gap, 0.15s pulse duration and a 0.5s observation-freshness limit. Candidates
sharing a direction were combined. Algorithm C additionally used enter/exit hysteresis,
per-track cooldown, urgency escalation and aging of eligible deferred candidates.
Deferred notifications required renewed eligibility; stale candidates were not buffered
for later output. Sensor-health transitions were recorded separately from proximity cues.

The corpus comprised 200 eight-second sequences at 5Hz from ten scenario families:
stationary obstacles, approach, crossing, crowds, sparse scenes, degraded depth, partial
occlusion, intermittent detection, camera motion and sensor failure. Disjoint seed sets
assigned 50 sequences to development, 50 to validation and 100 to held-out evaluation.
Scenario families were reused across splits; the experiment therefore assessed new
stochastic instances of known templates rather than unseen environments. Every algorithm
and ablation received the same recorded observations, verified by per-sequence hashes.

Hazard labels were computed independently of noisy observations and alert thresholds
from the generator's true trajectories. A hazard interval began when an actor either
entered a central near corridor or was predicted from densely sampled future truth to
intersect a 0.6m body envelope within three seconds. The warning deadline was 0.8s after
onset, capped at the interval end. This definition was a synthetic evaluation convention,
not an empirically established human warning requirement. Matching required the actor's
identity and true direction at the cue time.

The calibration experiment fitted a five-bin, Beta-smoothed reliability table using
development-only labels of synthetic observation correctness: genuine-actor position
error within 0.25m, with injected false detections labeled incorrect. Validation and
held-out Brier scores assessed observation reliability, not collision probability.
The table remained frozen during evaluation. We did not train a learned prioritization
model or perform on-device adaptation because the corpus did not supply independently
validated human relevance labels.

Outcomes included physical-cue precision, hazard-event recall, missed hazards, deadline
misses, redundant cues, cue rate, conditional notification latency, logical motor duty
and wall-clock computation. Precision and recall used different units and were not
combined into an F1 score. Missing hazard detections were retained as misses rather
than assigned zero latency. A/B parameter sweeps were selected on development sequences
using a fixed lexicographic objective. We evaluated ten single-feature ablations,
an uncalibrated variant and stage comparisons without held-out retuning.

Sequence-level outcomes were paired across algorithms. To avoid treating frames or
repeated template instances as independent experimental subjects, we averaged paired
differences within scenario families and resampled the ten family means 4000 times.
Percentile intervals describe sensitivity to this synthetic template mixture; they
do not support population-level or clinical conclusions. We preserved every replay,
including failed and adverse conditions, with configurations, raw decisions, labels,
input/source hashes, dependency lock and analysis scripts. Hardware power, real transport
latency, cue recognition and assistive benefit remain unmeasured.
