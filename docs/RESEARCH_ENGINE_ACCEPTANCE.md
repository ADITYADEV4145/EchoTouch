# Spatial research engine acceptance — written before implementation

The event benchmark is distinct from Phase 0's pixel fixtures. Input consists of
timestamped metric tracks, not learned detections. No real-recording result is implied.

Proposed measurable formulation: use planar position p=(right, forward) and relative
velocity v to estimate closing speed, closest approach and entry into a radius-0.6m
body envelope. Only reliable motion yields a time-to-intersection estimate. Score
proximity, predicted collision, class, persistence and frontal position explicitly.
Context changes weights/thresholds; uncertainty expands a cautious proximity bound
and gates prediction. Scores are heuristic priorities, not collision probabilities.

A: distance threshold in four bearing zones. B: fixed class/distance priority with
fixed refresh. C: staged scoring, context and uncertainty, with hysteresis, cooldown,
bounded deferral, same-zone combination, escalation and expiration. Shared cue limits
and health monitor apply to all. Implement A and test it before B/C.

Acceptance:

- Validated typed events, deterministic geometry including crossing/retreat/stationary
  degeneracies, rejection of stale/future/duplicate and out-of-order input.
- No truth annotations available to any runtime risk/scheduling function.
- Unit tests for risk terms, TTC validity, calibration, context, unknown states,
  suppression, escalation, TTL, capacity, combination, monotonic clocks and recovery.
- Hand-calculated metric tests for one-to-one event matching, false/redundant cues,
  deadline misses, censoring, null denominators and duration normalization.
- Ten scenario families; disjoint development/calibration-validation/held-out seeds.
  Identical input hash per sequence across algorithms and ablations. Preserve every run.
- Calibration uses explicit synthetic observation-correctness labels on development
  only; held-out results distinguish it from hazard probability and real calibration.
- A/B sweeps and C feature ablations; report successes and failures. No learned risk
  model or personalization without independently justified labels and evaluation.
- CSV results, raw JSONL inputs/annotations/decisions, fixed configs, source/lock hashes,
  analysis scripts, figures, error analysis and manuscript-ready methods.
- Inferential scope is synthetic generator instances; cluster summaries by template
  rather than counting correlated frames as subjects. No clinical or field claims.
- Public dataset manifest distinguishes verified terms from unresolved permissions;
  no dataset with unresolved rights is downloaded or treated as available for training.
