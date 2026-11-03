# Phase 1 implementation plan

Current status: the event-contract, A/B/C scheduling and synthetic evaluation subset
is implemented and tested; see PROGRESS.md and docs/RESEARCH_ENGINE_METHODS.md. This
does not complete real-data annotation, actual perception/tracking, output transport,
co-design or hardware gates below. Fixed rules outperform Stage 3 on some timing
outcomes, so deployment and learned prioritization remain gated.

Phase 0 is the synthetic foundation. Phase 1 should make comparisons scientifically
interpretable before adding a wearable deployment. Proceed in the following gated order.

## 1. Freeze evaluation contracts and improve fixtures

Assumptions to resolve: collision corridor/body envelope, warning deadlines,
frame timestamps, object identity, sparse-depth policy and annotation confidence.
Deliver versioned scenario/annotation schemas with IDs and visibility masks, lateral
crossing trajectories, separate ego-motion and object motion, and event logs.
Create development/held-out manifests with fixed checksums and licenses.
Tests first: trajectory intersections, near misses, occlusion, identity changes,
reversed/late frames, invalid depth, confidence degradation and unknown annotations.
Acceptance: every metric has hand-worked event-level examples; truth cannot enter
the runtime API; independent annotators can apply the rules consistently.

## 2. Implement systems B and C against a shared replay harness

B: explicit priority table and tie-breaker, capacity and refresh interval. Include
a separate literature-derived front-priority/nearest-per-direction configuration.
C: begin with normalized interpretable risk terms, reliable relative-motion estimates,
confidence gating and explicit unknown behavior. Define score meaning and uncertainty
semantics; do not multiply an arbitrary confidence into risk and call it probability.

Scheduler work: alert IDs, TTL, priority queue, duplicate detection, bounded cooldown,
enter/exit hysteresis, escalation override, expiration and recorded suppression reasons.
Tests first: threshold oscillation, hazard escalation during cooldown, stale candidates,
multiple simultaneous hazards, starvation, missing/recovering sensors and preference
bounds. Acceptance: stale alerts never fire, important escalation bypasses suppression,
deterministic replay produces identical decisions, and each rule has an isolated ablation.
No benefit claim until identical held-out inputs support it.

## 3. Establish interpretable tracking and motion uncertainty

Implement a documented association baseline with timestamp-aware velocity estimates
before considering learned trackers. Define coordinate frames, registration/intrinsics,
ego-motion handling, persistence/age and covariance. Compute closest approach with
gating for stationary/retreating tracks and uncertain trajectories.
Tests: analytic trajectories, nonclosing motion, singular speeds, dropped/variable-rate
frames, ID swaps and depth outliers. Acceptance: report motion error and uncertainty
coverage separately from scheduler performance; never issue a confident TTC for
unreliable motion. Validate metric geometry before relying on it for live alerts.

## 4. Add recorded RGB-D and RGB/video adapters

Select a consented/licensed RGB-D dataset and record exact versions/splits. Add a
manifest with depth units, camera matrices, timestamps and registration transforms.
Optional OpenCV laptop/video input must return unknown depth when depth is unavailable.
Test units, alignment, missing frames, end-of-stream, decoding errors and deterministic
replay. Acceptance: saved/replayed observations agree within documented tolerance;
no RGB-only output silently presents metric distance.

## 5. Evaluate pretrained perception on the laptop

Select small detector candidates only after recording model licenses, weight hashes,
operator/runtime requirements, supported classes and target latency constraints.
Compare CPU reference outputs, localization, runtime and confidence calibration;
choose PyTorch/ONNX/OpenCV dependencies by measured need. Use sequence/session-held-out
calibration; never reuse uncertain labels as ground truth. Test model-load failure,
unsupported operators and CPU fallback visibility. Acceptance: frozen model/preprocessing,
known numerical tolerances and an explicit performance/failure report. Board acceleration
is not implied by laptop execution.

## 6. Strengthen output and live fault handling

Co-design a minimal pulse vocabulary and configurable orientation with blind/low-vision
collaborators. Before live use, implement monotonic-clock stale-input monitoring,
cue arbitration, bounded duty cycle, stop/mute and health-warning precedence.
Define a transport envelope and mock BLE with sequence, TTL, ack/retry limits and
link-loss behavior. Test dropped/duplicate/out-of-order packets, reconnect, old queued
cues, motor saturation and watchdog timeout. Acceptance: no expired cue plays after
reconnect, stop is bounded and local firmware can stop without the host.

## 7. Run evaluation, review novelty, update manuscript

Run A/B/C and the prior-work comparator over identical frozen sequences. Analyze
Pareto tradeoffs and ablations specified in RESEARCH_PLAN.md. Capture raw outputs,
environment/model/dataset manifests and paired uncertainty estimates. Report failures
by scenario and unsuccessful hypotheses. Acceptance: reproducible scripts, no missing
failed runs, annotation audit and independent check of metric calculations.

Expand the literature matrix before claiming a contribution. Draft the actual method
and measured limitations; keep unmeasured results blank. Human-subject tests require
institutional ethics/IRB determination and an agreed supervised protocol.

## Hardware track (can inform software; blocks wearable claims)

Bench-check board revision, OS, USB/DepthAI support, model runtime/providers and BLE.
Measure full pipeline power, thermals and time breakdown under sustained workloads.
Obtain correct CAD and measure assembled stack before enclosure design. Select MCU,
motor/driver parts and battery with verified levels/current/calibration. Verify
watchdogs, mute, charging and fault behavior before wrist/chest trials. A VENTUNO
bench success does not by itself establish acceptable size, mass or skin temperature.

Phase exit requires independent unit/integration tests, locked dependencies, runnable
evaluation, updated progress/decisions/limitations and an explicit report of simulation,
device evidence, unverified science and next actions. No schedule estimate is justified
until hardware availability and annotation resources are known.
