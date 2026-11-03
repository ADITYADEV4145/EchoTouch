# Manuscript experimental protocol and evidence tiers

The present analysis is exploratory. The configuration was fixed before its full
replay in the development session; no independent preregistration is claimed. New
confirmatory hypotheses must be frozen before collecting/analyzing new held-out data.

## Four distinct evaluation tiers

| Tier | Current status | Appropriate claim |
|---|---|---|
| Synthetic events | 200 sequences, 4200 policy runs, 100 held-out instances | Controlled algorithm behavior in the generator |
| Recorded RGB-D | No recordings acquired/scored | Placeholder only; independent annotations required |
| Hardware bench | No integrated wearable measurements | Placeholder only; no target-device latency/power claim |
| Participant | No EchoTouch participants or ethics determination | Placeholder only; no recognition/workload/mobility claim |

Synthetic labels, physical sensor measurements and human reports are never pooled as
one evidence class. Literature participant studies are third-party evidence, not
EchoTouch data.

## Completed synthetic study

Include all ten families and all prespecified seeds in configs/research_engine.json.
No outcomes were dropped. Seeds are disjoint across development/validation/held-out,
but templates are reused. Report the 21 variants, all parameter sweeps, stage comparisons
and feature ablations, including features with zero or adverse benefit. Label correctness
for calibration is synthetic position error, not predicted labels treated as truth.

Independent variables: policy family, scoring stage, disabled feature, baseline range/
refresh, scene family, noise/dropout/context condition. Dependent variables: cue-level
precision, hazard-event recall, misses/deadline misses, redundancy, exposure-normalized
cue rate, conditional latency, logical motor duty and wall time. Definitions and null/
censoring rules are in RESEARCH_ENGINE_METHODS.md. Detector AP, power and recognition
are not measured. Since precision counts cues and recall counts events, no F1 is valid.

Statistics: descriptive pooled totals and per-family outputs, paired differences,
and 4000 bootstrap resamples of ten family means. Intervals reflect sensitivity to
a hand-designed mixture; no p-values or population inference. Shared seed streams
and scenario construction further limit independence. Frames are not experimental
subjects. Timing is not pooled into inference about target hardware.

## Prospective recorded-data study — not performed

Dataset registry: configs/dataset_manifest.json. TUM is an acquisition candidate
after archive-level rights checks; NYU/Washington grants and JRDB scope remain unresolved.
Choose sequences before viewing scheduler outcomes. Record original archive/checksum,
terms, intrinsics/extrinsics, units, invalid masks, synchronization tolerances and
preprocessing version. Preserve official splits; separate entire routes/sessions,
not neighboring frames. No fixed sample count is asserted without annotation resources
and an adequately justified precision/power analysis.

Include sequences with adequate timestamps/calibration and independently observable
hazard geometry relevant to the agreed task. Stratify stationary/approach/crossing,
density, occlusion, sensor quality and observer motion. Exclude only prespecified
corrupt/unusable data or intervals with unverifiable truth; retain a flow log with
reasons. Do not exclude hard failures, missing depth or unfavorable policy outcomes.

Annotation schema: recording/session, track/hazard IDs, onset/end, direction as a
function of time, warning deadline, severity, visibility, uncertainty/exclusion mask,
sensor validity and rationale. Define body envelope/height, velocity assumptions and
hazard relevance with blind/low-vision collaborators and mobility expertise. Annotators
must not see policy decisions. Independently double-annotate a planned subset,
adjudicate disagreements and report event-boundary/direction agreement. Native object
labels or camera poses do not substitute for hazard labels. The current synthetic
evaluator must be extended to handle unknown real annotation intervals before use.

Baselines: A/B parameter frontiers, Stage 1/2, calibrated/uncalibrated C, a documented
literature-derived filter, matched output budget and an oracle-perception condition.
Fit confidence models only on development recordings. Freeze preprocessing and policies
before final evaluation; retain all failed runs and model/dataset hashes.

Hypotheses for a future preregistration: H1, lower redundancy at a collaborator-justified
deadline/recall margin; H2, uncertainty improves worst-stratum reliability and timing,
not only pooled Brier; H3, motion adds useful warning time for true collision paths
without excessive passing-object cues. Margins, endpoint hierarchy and sample size
remain explicit decisions to complete before collection, not invented numerical values.

Use recording/session as the independent unit. Pair algorithms within recordings;
use cluster bootstrap or a justified hierarchical model when routes/people repeat.
For participant comparisons, participant is the clustering/random-effects unit.
Report effect sizes and uncertainty, zero-event strata, misses/censored latency and
failure rates. If formal multiple hypotheses are tested, prespecify a correction
such as Holm and its family; no present p-values are available. A noninferiority
claim requires a justified margin and adequate precision, neither currently established.

## Bench and participant protocols — not performed

Bench: measure acquisition/perception/tracking/risk/scheduling/transport/actuation
separately on the actual target revision. Record sustained-load tails, missed deadlines,
power instrument/sampling, battery/regulation, airflow, surface temperature, runtime
fallbacks and USB/BLE failures. Validate local motor timeout, stale-input watchdog,
mute/stop, reconnect and expired-message behavior before any mobility trial.

Participant: obtain the applicable institutional ethics/IRB determination; co-design
accessible consent, instructions and controls. Begin with seated cue recognition and
counterbalanced, supervised controlled tasks with established mobility aids. Define
spotter/stop rules and participant eligibility with collaborators. Record errors,
comfort, workload and preference separately from algorithmic cue count. Personalization
requires verified user feedback, safe bounds, drift checks and reversible parameters.
No participant number, approval identifier, quotation or outcome is supplied here.

## Failure and reproducibility analysis

Separate false association/direction, delayed onset, low-confidence rejection,
cooldown suppression, capacity starvation, missing observations, miscalibration and
context errors. Distinguish label-model ambiguity from runtime faults. Inspect every
miss and report per-stratum denominators. Do not rebrand fewer emitted warnings as
a safety improvement. Publish exact source/config/model/data versions, exclusion flow,
raw cues/reasons, annotation protocol and analysis commands after rights/privacy review.
