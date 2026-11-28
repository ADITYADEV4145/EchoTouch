# Phase 8 audit and acceptance plan

Start2a8505f, clean worktree; rerun315-test baseline. Existing EventScheduler is
A=threshold/B=fixed/C=candidate, not severity. Preserve names and use separate
urgent/awareness/context priority labels. Preserve earlier23 versus20 adverse
missed/late comparison and its artifacts. Do not tune this phase to win.

Reuse research Track/Snapshot/Risk/EventScheduler, VirtualWrist/PATTERNS/dispatch,
metrics.evaluate and synthetic generate truth labels. Add an explicit evidence and
delivery boundary, not a replacement tracker, pulse generator or baseline suite.
Current live inputs have no depth. Only synthetic_metric/recorded_validated inputs
with explicit provenance may enter the metric scheduler; RGB never acquires scale.

Acceptance before implementation:
- Typed bounded evidence/state/intent/delivery trace, monotonic handling, TTL/reset,
  no unsupported warning, separate score/probability/confidence/measurement flags.
- Configurable weights preserve historical defaults; uncertainty and motion gates
  are auditable, with hard measurement gates retained in every ablation.
- Shared bounded scheduler, same output/burden/duty limits; ACK/timeout/disconnect,
  cancellation, minimum spacing, dedup, resolution and shutdown tested independently.
- Eight preregistered methods on identical frozen synthetic inputs/independent truth:
  threshold, fixed, temporal, risk_fixed, risk_no_uncertainty, risk_gated,
  no_motion_gate, no_dedup. No method sees labels. Freeze policy hash before run.
- Development/validation/heldout seed blocks distinct; paired intervals bootstrap
  seed blocks across families, never frames. Small synthetic template study only.
- Preserve failed/adverse results and all old tests/1170 historical comparisons.
- Integrate additive RGB diagnostics, validate actual recordings if accessible;
  no physical output, user study or real hazard-accuracy claim.
- Locked pytest/Ruff/replay; report exact statuses, commit/push human identity.

## Disclosed design amendment after initial heldout inspection

The initial `risk_no_uncertainty` uses Stage2 scoring and removes the stricter outer
uncertainty/camera gates together. Its23-versus19 missed/late comparison is a compound
configuration comparison, not an isolated gating effect. Retain it and add a ninth
`risk_same_score_no_gate` method: identical Stage3 scheduler/configuration and camera
handling as risk_gated, removing only the additional confidence/depth-uncertainty
eligibility gate. Policy weights, thresholds, seeds and labels stay frozen. This
addition is post-hoc and exploratory; do not call its interval confirmatory.
