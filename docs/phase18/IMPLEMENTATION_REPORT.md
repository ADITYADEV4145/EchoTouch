# Phase18 — frozen-protocol research evaluation

Completed the feasible evaluation infrastructure and synthetic experiments. Protocol
9a5fad8 and tested infrastructure f94512b were committed before the new heldout study.
No policy, label, split, budget or calibration choice was tuned to obtain these outcomes.
This is a known-template software replication, not a real hazard or participant study.

## Actual measurements

240 sequences ×10 methods =2400 configuration runs. Heldout consists of200 sequences
in20 seed blocks and160 hazard episodes per method. Replay matches logical trace,
input/label hashes, episode outcomes and heldout metrics exactly; CPU timing excluded.
All prior results, including23-versus20 adverse comparison, remain unchanged.

| Contrast, heldout | Complete misses | Late | Missed+late | False cues |
|---|---:|---:|---:|---:|
| Fixed priority |23|114|137|490|
| Fixed risk |6|91|97|89|
| Same Stage3 score without extra uncertainty gate |8|101|109|95|
| Uncertainty gate |24|89|113|63|

H1's observed fixed-risk minus fixed-priority failure-rate difference is−0.25,
conditional paired seed-bootstrap95% interval[−0.31875,−0.18750]. This is not proof of
new algorithmic novelty, real hazard accuracy or mobility benefit. The simulator's
future-trajectory/oracle labels privilege trajectory-aware methods.

H2 shows the adverse tradeoff: gating lowers false cues by32 but increases complete
misses by16 (miss-rate difference+0.10, interval[0.075,0.11875]). Its no-increased-miss
guard fails. Missed-or-late also worsens109→113; fewer cues alone is insufficient.
H3 versus fixed priority has lower burden/combined failures, but a weak comparator does
not make gating preferable to same-score ungated or simpler context scoring.

Estimated measurement-correctness ECE is0.00376 pooled but0.71868 poor-depth and0.71832
camera-motion; Brier0.09580 versus0.64987/0.65290. The estimator was fit only on
independent latent development correctness labels. Raw confidence and heuristic risk
were not treated as calibrated probabilities. No live detector/depth/hazard calibration
claim follows. Coverage is reported, with no unseen-bin automatic fallback.

The complete database retains1359 missed/late cases across all splits. Each links
frame interval, raw sensor/actor/depth evidence, heuristic scores/eligibility, intent
and virtual output. Cause candidates overlap and remain INFERRED_REQUIRES_INDEPENDENT_REVIEW.
No fabricated human root-cause review or physical actuation result is supplied.

## Delivered infrastructure

- Experimental protocol/RQs/hypotheses/outcomes, source/config/lock snapshots and fixed
  split/matched-method contracts; pooled rates and block-weighted paired effects.
- Phase12-compatible independent annotation facts, hash-bound whole-pack reviews,
  ambiguity refusal, paired unit agreement/onset differences and source/group leakage
  checks. Model-inference truth is refused. No real human labels were collected.
- Existing matched runner with opt-in detailed traces; default logical behavior tested
  unchanged. Threshold/fixed/temporal/legacyC/risk/gating/motion/dedup remain existing code.
- Episode metrics, conditional latency/ranking, development-only named-target probability
  diagnostics, selective coverage-risk and fixed-cue deadline sensitivity0.4/0.8/1.2s.
- Availability/recovery exports from logical source-health traces and null physical
  metric status table. All methods detect220 unavailable heldout ticks and accept no
  cue in them; simulated source outage2.2s, zero tick-resolution detection/recovery delay.
  Those facts are not camera unplug, safe-route recovery or wireless timing proof.
  Legacy raw health counted transition events20/220, not persistent state. The corrected
  secondary table reconstructs its own documented health latch to220/220, retaining
  the original raw counter. No primary outcome, trace or cue was changed.
- Eight measured figure families, CSV tables, inferred failure database and complete
  compressed synthetic inputs/traces; manuscript supplement and compiled draft.

## Validation and reproducibility

Final locked suite: **633 passed, four hardware skips**,17 added research cases.
Ruff/format/dependency checks pass. Existing native40-frame/3-pattern-ACK and17 fault/
config controls pass;30 recorded pairs yield198 detections/351 track observations,
zero qualified metric commands. Historical1170 comparisons/936 event rows reproduce.
These reruns validate regression, not new physical efficacy. Unit fixtures are distinct
from primary seeds. No new board/camera/controller/participant trial was performed.

Receipts/source/artifact hashes: [evidence/checks.json](evidence/checks.json).
[Primary source/results](../../results/phase18_study_v1/summary.json),
[final numeric analysis](../../results/phase18_analysis_v2/summary.json),
[readable results](../../results/phase18_report_v2/REPORT.md),
[secondary status/recovery](../../results/phase18_secondary_v2/),
[figures](../../results/phase18_figures_v2/).

Post-result presentation/source changes are disclosed in
[INTERPRETATION_NOTES.md](INTERPRETATION_NOTES.md): complete-miss illustration,
explicit cue timing and predeclared availability/recovery exports. Primary numeric
CSV/calibration/contrast outputs are byte-identical across analysis versions. Original
versions remain. Missing test-only json import and initial build path/font failures
are retained as development receipts; corrected tests/build do not erase them.

## Evidence-based next research questions

1. Does the gate still trade false cues for complete misses with independently reviewed
   real depth/identity evidence, persistent false detections and meaningful moving-
   camera hazard episodes? Existing camera-motion scenes contain NO hazards.
2. Which measurement-availability policy preserves important alerts under uncertainty,
   rather than silently excluding observations? Evaluate independently, without choosing
   thresholds on these heldout results or treating abstention as successful navigation.
3. How do continuous-session notification windows and label horizon/deadline assumptions
   change results? Eight-second scheduler resets permit startup bursts; normalized
   cues/min is not a sustained4/min guarantee.
4. Can a target-specific correctness estimator retain calibration within poor-depth and
   camera-motion strata on disjoint recordings? Global reliability is inadequate here.
5. Can people distinguish/interpret delivered cues and controls under an approved protocol?
   Software counts provide no answer; physical output/recognition/accessibility and
   institutional ethics prerequisites remain open.

Real static, moving, cane-mounted and participant strata have explicit BLOCKED receipts,
not synthetic replacement scores. Unknown physical latency stays null. No safety,
clinical, accessibility or real-world superiority claim is justified by this phase.
