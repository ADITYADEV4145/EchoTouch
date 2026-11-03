# Research plan

Working question: At a prespecified hazard-recall and notification-latency requirement,
can uncertainty-aware, motion- and context-dependent scheduling reduce redundant tactile
events compared with distance and fixed-priority rules on identical input sequences?
No benefit or novelty has been established. Read the [related-work matrix](docs/research/RELATED_WORK.md).

## Systems and fair comparisons

| System | Definition | Status |
|---|---|---|
| A | Per-frame distance ≤ threshold in each valid sector | Implemented |
| B | Fixed class/distance priority, fixed capacity, fixed refresh | Implemented/tested on synthetic events |
| C | Interpretable risk, uncertainty, persistence, motion, supplied context and bounded suppression | Implemented stages 1–3; synthetic evidence only |
| Prior-work comparator | Closest per direction, front priority, filtered presentation per van Erp et al. | Phase 1 design/reproduction |

Current results and adverse outcomes are in results/research_engine/REPORT.md. They
do not establish noninferiority or user benefit. Stage 4 learned prioritization and
Stage 5 personalization remain unjustified by available labels. The observation
calibration histogram is frozen and is not an online learner.

Use the same registered inputs, detections/tracks, transport limits, pulse vocabulary,
clock, health-monitor rules and seeds for all systems. Sweep A/B thresholds and refresh
rates on development data; compare Pareto tradeoffs rather than an artificially noisy
baseline at one arbitrary setting. Separate perception error from scheduling error by
also running oracle-track inputs. Never pass synthetic truth into runtime modules.

Candidate formulation (not validated): normalized proximity term, closing-motion term,
persistence and context terms, with explicit uncertainty penalty/unknown branch. A score
is not a collision probability. For a tracked relative position p and velocity v, use
t* = max(0, −p·v / ||v||²) only when relative motion is reliable; compute predicted
miss distance ||p + t*v|| and reject nonclosing/ill-conditioned interpretations.
Distance divided by closing speed is meaningful only under stated collision-path
assumptions. Ego-motion and covariance must be addressed before using TTC to alert.

## Study and annotations

Unit of analysis: independent scene/session, not every correlated video frame. Build
development/validation/held-out sets split by route/session/person; lock before final
comparison. Scenario strata: stationary, approaching, retreating, lateral passing,
clutter, narrow passage, head-height obstacle, missing/noisy depth, low light and camera
motion. Synthetic sectors are only software fixtures, not all these scenarios.

Annotators record track/hazard IDs, affected direction, onset, end, required-warning
deadline, severity, visibility, uncertain intervals and rationale. Hazards must be
defined independently of the scheduler threshold (e.g. collision corridor and motion
envelope with expert-reviewed assumptions). Double-annotate a subset, adjudicate
disagreements and report agreement. Unobservable ground truth stays unknown.

Primary endpoints: missed hazard fraction, deadline misses, per-event latency and
redundant alerts per minute. Freeze tolerances and any noninferiority margin before
held-out testing, with accessibility collaborators and supervision requirements.
Secondary: false alerts, total active motor time, detector precision/recall, calibration,
computation, user recognition and measured power. Definitions are in EXPERIMENTS.md.

## Ablations and statistics

Disable confidence weighting, motion prediction, context, cooldown and personalization
one at a time under the same folds and configuration budget. Before personalization
exists, report that ablation as not applicable. Include a fixed global threshold and
matched alert-budget comparator. Keep low-confidence hazards and failures in results.

Report per-scenario outcomes and paired changes. Bootstrap independent sessions for
95% confidence intervals; use paired permutation tests where appropriate, justify
sample size with pilot variance and disclose multiple comparisons (e.g. Holm correction).
Prespecify missing-data handling; report interval coverage and effect sizes. Do not
claim statistical significance from the current deterministic toy sequence.

## Participation, learning and privacy

Co-design with blind/low-vision collaborators; compensate and provide accessible
consent, instructions, controls and withdrawal. Obtain institutional ethics/IRB
determination before formal human research. Start with seated cue tasks and controlled,
supervised environments, established mobility aids, spotters and explicit stop rules.

Begin with pretrained inference and interpretable context rules. On-device learning
requires a separate objective, verified feedback, consent/provenance, held-out tests,
drift detection, bounded safety-related changes and rollback. Uncertain predictions
are never supervision by default. No such learning exists in Phase 0.
Recordings should minimize identifiable content, use controlled retention/access and
never enter Git. Obtain dataset/model licenses and version hashes before use.

## Revised research direction after expanded review

See [research gap](docs/research/RESEARCH_GAP.md) and [experimental protocol](docs/research/EXPERIMENTAL_PROTOCOL.md).
Tactile obstacle filtering, overload management and uncertainty-aware preference
learning have precedents. Investigate timing versus burden under degraded sensing
with closest-policy replication and matched-budget comparisons. Current synthetic
results do not establish preserved safety or adaptive superiority. Confirmatory
margins, recording-level sample sizes and independently adjudicated real labels
remain to be justified before any new study.
