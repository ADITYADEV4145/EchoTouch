# Annotation schema, adjudication and metric denominators

Reuse `phase12.annotations init` to create an EMPTY manual template from the actual
recording frame catalog (recording/session/hash/split/duration/times). Never initialize
it from model detections as unquestioned labels. `phase18.annotations init --input BASE
--output PACK` wraps this empty template; a human supplies labels/facts independently.
No actual annotator, reference distance or acceptance review is manufactured here.

## Extended pack contract

Exact top-level fields: schema1, annotations (existing Phase12 schema1), facts, and
model_evidence_used_as_truth=false. Each fact binds a label_id and preassigned unit_id
and contains visible_object, physical_obstacle, measurement_available (boolean or
unknown/null), truth_authority (human_annotation or instrumented_reference),
independent_reference, scene_difficulty, obstacle_motion and hazard_certainty.
Visible object is not automatically a physical obstacle; an obstacle is not automatically
an actual hazard. Human annotators define onset/resolution/observable time/deadline,
sector, occlusion/camera movement/sensor quality separately in the base interval label.
A hazard requires an obstacle; unknown/disputed hazard or missing sector blocks scoring.
Distance requires an instrumented reference ID, evidence SHA256 and uncertainty, plus
base distance/reference/error fields. Missing distance remains null. Instrument truth
is manually transcribed from independently measured evidence, not predicted depth.

Frames/times/episode bounds inherit Phase12 validation. Whole-pack reviews bind its
byte SHA256, so changing fact authority invalidates earlier reviews. Two independent
accepting reviewers distinct from the annotator and each other are required for
complete coverage/evaluation. A disagree decision blocks evaluation; revise/adjudicate
with reasons, preserve old file/reviews and obtain new hashes/reviews. Names/JSON are
declarations, not cryptographically authenticated proof that a human did the work.

Use `agreement --input PACK_A --second PACK_B`: same recording/catalog, independently
assigned annotators, preassigned units and agreed object correspondence. Report matched/
unmatched units, raw binary agreement, Cohen kappa (null for degenerate marginals),
and onset differences for jointly hazardous units. Unknown booleans are excluded with
explicit n. High agreement is not proof of truth or adequate coverage. Preassigned
units/negative intervals must not be selected from algorithm successes. For temporal
onset review, annotators remain blinded to scheduler output and compare after locking
independent drafts. Real eligibility needs source rights, independent reference/
association quality, complete temporal/negative coverage and review; none exists yet.

CLI: `python -m phase18.annotations {init,validate,agreement,review}`. Review takes
--reviewer, --decision accept|disagree, --rationale, --output. Validate --for-evaluation
--reviews REVIEW1 REVIEW2 checks complete independent authority. Records remain private.
Dataset groups include namespaced recording/session/scene/participant identifiers;
never split adjacent frames, repeat clips or a participant/session across tuning/test.
Source hashes and groups are checked for leakage; raw/model/human/instrument/synthetic
streams remain separate. Dataset fields:configs/phase18/dataset_manifest.json.

## Metrics

For eligible hazard episodes H, misses M, late first cues L, timely T=H−M−L:
missed=M/H; late=L/H; timely=T/H; primary failure=(M+L)/H. Zero H yields undefined,
not zero. Include hazards during input failure; do not condition denominators on
successful detection. Under the synthetic oracle association a cue matches actor,
sector and [onset,resolution); first match establishes timing. Deadline equality is
timely. Combined cues may communicate several hazards but count once in cue burden.

False cues F have no matched active hazard. False cue rate=F/observed minutes, not
one minus precision; cue burden=C/minutes; alert precision=(C−F)/C, undefined forC=0.
Recall=(H−M)/H differs from timely rate. Repeated alerts retain the existing<1s
repeat-match rule. Early cues outside the window count false under this operational
label definition, even if useful early awareness. Raw latencies are conditional on
matched episodes; misses are never imputed zero or omitted from episode outcomes.

Observation/sensor unavailability detection uses explicitly injected unavailable ticks
as denominator, and recovery is input unavailable→next healthy input, not safe-route
recovery. Hardware command ACK, physical motor onset and camera-to-actuation are
separate: no physical samples in this study, so those outputs are null. Virtual
acceptance is the only controller boundary in scheduler experiments. Host CPU cost
is descriptive per step; dependent frames are not experimental subjects.

Risk-ranking quality is within-frame positive/negative latent-actor score concordance
(ties0.5); no pairs is undefined. This is a simulator oracle diagnostic, not calibrated
collision risk or independent pair-level inference. Probability ECE/Brier only concern
a development-fitted named measurement-correctness frequency estimate. Selective
coverage/error curves over raw confidence make no probability assumption. Fit uses
only development labels; unseen bins abstain, coverage reported, no automatic fallback.

Whole-seed paired bootstrap intervals use20 heldout blocks of ten templates. Each
resampled block retains methods/families. No frame-level intervals, p-values or
universal generalization. Strata/guard/deadline sensitivities remain visible, with
no retrospective policy selection. Original pooled counts and block-mean effect
sizes have different weighting and are explicitly separated.
