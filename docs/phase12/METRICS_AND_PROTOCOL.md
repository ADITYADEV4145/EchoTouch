# Frozen Phase12 evaluation protocol

Written against configs/phase12/experiment.json before evaluating its outcomes.
Policy is unchanged configs/phase8/policy.json. New development12100–12101,
validation12200–12201 and held-out12300–12304 seeds are disjoint. These seeds create
new instances of existing templates, **not independently collected environments**.
No learned model is trained and no policy is selected on this held-out set. Existing
Stage3 calibration failures and Phase8 failed gates remain historical evidence.

## Labels and observability

Synthetic hazards retain the generator's independent latent planar trajectory
rule: body radius.6m, future truth sampled every.02s for3s, or a near forward corridor
<=1m; direction follows true camera-relative bearing. This uses generator truth,
not noisy scheduler inputs or model predictions. An episode is [start,end), with
warning deadline start+.8s bounded by its episode. Latent onset is an oracle benchmark:
intermittent/occluded observations need not make the hazard observable at onset.
Such episodes remain in the denominator, so these results do not measure physical
human-observable recall. Manual recorded annotations separately support onset,
observable time, deadline and resolution; no such real hazard labels exist yet.

## Matched algorithms and ablations

Existing Phase8 threshold, fixed category/distance, temporal persistence, fixed-risk,
context-risk, gated uncertainty-aware, same-score/no-gate, no-motion-gate and
no-dedup methods are reused. Add **phase5_C_matched_budget** using the exact legacy
EventScheduler C / Preferences.scheduler / VirtualWrist / dispatch implementation
used in LivePipeline, with notification budget4 instead of its default30. All methods
see the same serialized observations and4 notifications/60s budget. Each sequence
is8s, so this budget produces a startup burst; report the actual per-minute rate.

Legacy status patterns consume its virtual budget. It lacks newer eligibility,
additional rolling-duty reservation and ACK/intent state gates. This is an integration
comparison, **not an isolated scoring ablation**. Its health signal is emitted at
change rather than every unavailable tick; report that distinction. New-engine
variants share other defaults; same-score/no-gate isolates eligibility more closely.
No model label is passed into an engine. Ordering across methods is fixed; CPU timings
are descriptive and may be affected by order/host contention. No superiority claim
is supported by a latency difference between these runs.

## Metrics defined before evaluation

| Metric | Exact unit / denominator |
|---|---|
| Matched cue | Virtual accepted cue contains annotated oracle track ID, has correct true sector, and lies in [onset,resolution). Real evaluation needs independently reviewed track/object association |
| Missed | Hazard episode with no matched cue before resolution, count / all hazard episodes |
| Late | Episode whose first matched cue exceeds deadline but precedes resolution, count / all hazard episodes; disjoint from missed |
| Deadline failures | Missed+late, count / all episodes |
| False cue | Accepted virtual cue matching no active episode, count / all accepted cues; not detector false-positive rate |
| Precision / recall | Matched accepted cues / all accepted cues; detected episodes / all episodes. Undefined denominators yield null |
| Repeated cue | Additional accepted cue within1s for previously matched episode under existing metrics.matches/evaluate; count/cues |
| Burden | Accepted obstacle cues*60 / sequence duration, cues/min; status-only patterns not counted as obstacle cues |
| Alert latency | First matched cue minus latent onset in scenario seconds; conditional on detection, excludes complete misses |
| Overlap | One combined cue can match several different actors' episodes; one cue for burden. Same-actor overlapping episodes rejected |
| Correct suppression proxy | Truth-negative generator ticks with no accepted obstacle cue / all truth-negative ticks; correlated descriptive ticks, not specificity on independent trials |
| Unavailability detection | Explicit unavailable output / sensor-false ticks; retained in hazard denominators, never silently excluded |
| Command delivery | Native controller ACK count / actually issued commands in coordinator regression. Virtual auto-ACK is a different software outcome |
| End-to-end software latency | Host-monotonic coordinator observation→decision/native completion. Synthetic scenario timestamps measure policy delay, not CPU/network latency |
| Physical actuation latency | Requires instrumented motor onset/cessation; null in this phase |

Raw metric CSV includes episode denominators, counts, sequence minutes, conditional
latency and motor-duty proxy. Structured compressed traces contain decisions,
unavailability, queue occupancy and measured host CPU durations. No physical delivery
is credited from a virtual acceptance or controller ACK.

## Independence, intervals and reproducibility

90 total sequences (20 development,20 validation,50 held-out), ten methods=900 runs.
Held-out40 hazard episodes/method. The same sequence observations and labels are reused
across methods; they are not900 independent recordings. Paired contrasts resample the
five held-out seed blocks across all ten reused families,2000 bootstrap draws, seed12449.
Report total-count differences with exploratory95% percentile intervals. Five blocks
and fixed templates are too weak for population/user inference, p-values or clinical
safety claims. Misses and late counts are separate; no hiding a new complete miss in
an unchanged composite. No frame-level inferential intervals.

Freeze source/lock/config/policy, saved serialized sequence archive, input/label hashes,
environment/model/provider and Git/dirty state. A serialization regression exposed
NumPy-scalar versus Python-float arithmetic differences of one last bit even with
identical input hashes. V1 is retained. V2 normalizes **all** generated inputs through
JSON primitive decoding before comparisons, exactly as archive replay does, with
no rounding or altered measurements. Exact logical replay is checked separately
from nondeterministic CPU times. Historical Phase8 cross-platform generation failure
is not relabeled PASS; Phase12 only tests same-host frozen replay.
