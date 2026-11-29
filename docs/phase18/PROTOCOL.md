# Phase18 protocol — frozen before new held-out execution

Base eb703f3. This is a prospective software replication with previously studied
synthetic templates, not external preregistration, blinded human research or a new
real-world confirmation. Past negative findings remain valid in their original scope.
No policy, feature, weight, budget or label threshold is optimized on this new heldout.
Protocol/config commit precedes study execution. Amendments require reason/timing and
new exploratory labeling; do not overwrite original outcomes.

## Questions, hypotheses and outcomes

**Primary outcome:** missed-or-late episodes / all eligible hazard episodes, also
reported as separate complete-miss, late and timely rates. A miss means no matched
accepted virtual cue anywhere in the labeled episode; late means first matching cue
after deadline; timely includes equality. The three categories partition all episodes.
No exposure is removed because detection, sensor or tracking failed. Independent
annotation ambiguities/unknown sector/insufficient coverage are excluded explicitly
before scoring real data, with separate counts; no real data currently qualifies.

- RQ1/H1: fixed risk scoring (`risk_fixed`) versus fixed priority (`fixed`) should
  reduce the primary failure rate. Primary estimand is equal-weight seed-block mean
  difference in failure rates, with per-seed matched denominators. Negative favors
  risk scoring. Report complete-miss/late changes even if their sum improves.
- RQ2/H2: strict uncertainty gating (`risk_gated`) versus same Stage3 score without
  the additional uncertainty gate (`risk_same_score_no_gate`) should reduce false
  cues/min, without increasing complete misses. The latter is a zero-increase
  descriptive guard, not a clinically justified noninferiority margin or safety proof.
  Stage2-versus-Stage3 is a compound comparison, not an isolated uncertainty ablation.
- RQ3/H3: gated versus fixed priority should reduce cues/min without increasing the
  primary failure rate (same zero-increase descriptive guard). A burden-only gain
  does not satisfy this hypothesis. No claim that fewer cues reduce human fatigue.
- RQ4: camera_motion versus other family outcomes are descriptive, not a randomized
  causal camera-motion contrast. Existing camera_motion scenes have no true hazard
  episodes; report their false cues/availability and mark hazard rates undefined.
  Real moving-camera/cane-mounted hazard robustness remains unevaluated.
- RQ5: display misses, lateness, false cues, cue burden, virtual latency and CPU cost
  jointly, plus no_dedup/no_motion_gate and compound risk variants. No winner selected
  with a post-hoc scalar. No superiority, p-value or significance declaration.

## Design, labels and eligibility

Reuse unchanged `research.scenarios.generate`, ten known families,40 snapshots/8s.
Noiseless actor trajectory/envelope labels are generated independently of noisy inputs;
labels never enter the algorithm. These are synthetic operational labels, not human
hazards or observed collisions. The3s prediction horizon/0.6m envelope/near corridor,
0.8s deadline, oracle identity/sector association and spurious one-frame detections
remain historical simulator assumptions. They favor some policies. No real accuracy
or metric-depth validation follows. Evaluate EVERY latent hazard, including during
sensor loss. Eligibility must not condition on successful model output.

All ten existing methods receive the same serialized observations and common4/min
notification budget through existing Phase12 adapters. The historical Phase5 C path
gets matched virtual budget, but its gates differ; do not claim pure scoring isolation.
Threshold is a baseline over declared synthetic metric coordinates, not a physically
validated distance sensor. No ablation relaxes current hardware/guidance gates.

Pinned config: development2 seed blocks, validation2, heldout20; each block contains
all ten families. Thus240 sequences ×10 settings =2400 configuration runs, with200
heldout sequences. Seeds differ from historical studies but reuse template structure;
new random noise is not a new recording/environment. Match input and label hashes,
keep raw compressed traces/sequences, config/policy/source/model/firmware provenance.
Replay one frozen serialized dataset and compare logical outcomes excluding host cost.
No dataset downloads, board access, motors or participant collection in this phase.

## Calibration and error analysis

Do NOT apply probability-calibration scores to heuristic risk or raw detection
confidence. Fit the existing development-only smoothed histogram estimator to the
simulator's separate correctness target (position error<=0.25m; spurious=false).
Its estimated frequency is explicitly an empirical probability of that synthetic
measurement-correctness event, not collision or hazard success. Unseen development
bins abstain rather than use unverified raw confidence as a probability. Freeze before
validation/heldout diagnostics. Report coverage, Brier, fixed-bin ECE/reliability only
for these declared probabilities; camera/poor-depth strata and raw-confidence selective
coverage-risk are separate descriptive outputs. No automatic calibration fallback.

For each missed/late episode retain scene/frame interval, sensor status, observed actor,
tracking/depth availability, heuristic risk/eligibility reasons, decision/intent and
virtual controller outcome. Failure taxonomy is PERCEPTION/DEPTH/TRACKING/TEMPORAL/
SCHEDULING/TRANSPORT/ACTUATION/ANNOTATION_AMBIGUITY. In synthetic oracle tracks real
perception/tracking/actuation are unobserved, not declared successful. Rule-based cause
candidates are inferred and multi-label; no automatic causal ground truth. Independent
human review may confirm/revise against evidence; preserve unresolved cases.

## Statistics, sensitivity and validity

Report pooled episode rates and equal-weight block estimands with paired contrasts.
Bootstrap whole heldout seed blocks,2000 draws, seed189449; carry all methods/families
within a sampled block.20 blocks are simulator units, not recordings/participants.
Do not bootstrap frames/cues as independent subjects. Report effect sizes, denominators,
undefined zero-hazard rates, exclusions and conditional95% percentile intervals. No
population safety inference, p-values or multiple-comparison significance claims.

Predeclared label sensitivity: recompute first-alert outcomes with deadlines onset+
0.4/0.8/1.2s capped at episode end, keeping existing accepted cues fixed. This changes
operational scoring, not trained policy or safety limits; keep nominal0.8s primary.
No extra lead-time window or post-hoc threshold sweep is part of the primary result.
Record first-cue latency conditional on detection; never give misses zero latency.
Pure no-motion ablation equality or an empty family is a coverage gap, not proof of
motion irrelevance. Independent, reviewed real/cane recordings and meaningful hazard
camera-motion cases are the next data prerequisites, followed by hardware and ethically
reviewed participant evaluation. Preserve historical23-versus20 negative comparison.
