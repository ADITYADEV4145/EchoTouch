# Independent recorded-data annotation

`python -m phase12.annotations` provides init, validate and review commands. Edit
manual JSON labels locally alongside privately stored recordings; this is a structured
annotation workflow, not a new automatic ground-truth generator or a GUI video editor.
No human annotations were created for existing TUM data in Phase12.

Catalog fields: recording_id, SHA256 of immutable recording manifest, session_id,
split, strictly increasing frame_times_s and duration_s (relative recording clock).
Init adds schema1, annotator, manual_independent declaration, provenance, unlabeled
coverage and an empty label list. No model prediction import is implemented.

Each label stores label_id, object_id, category, inclusive first/last frame, onset_s,
resolution_s, hazard bool, optional observable_s/deadline_s/sector, occlusion, camera
motion and sensor quality. Hazards require independent observability/deadline timing.
Optional measured distance must include reference method and reference-error bound;
unknown distances remain null. A model estimate is not a valid physical reference.
Reject overlapping episodes for one object; explicitly adjudicate split/merge cases.
Distinguish absent hazard labels from reviewed complete negative coverage.

```sh
uv run --frozen --all-extras python -m phase12.annotations init \
  --catalog /private/path/catalog.json --annotator operator-id \
  --output results/local/labels-draft.json
# Human annotators inspect recording, edit labels/provenance and mark coverage honestly.
uv run --frozen --all-extras python -m phase12.annotations validate \
  --annotations results/local/labels-draft.json
# Each independent reviewer runs review with their own identity and rationale:
uv run --frozen --all-extras python -m phase12.annotations review \
  --annotations results/local/labels-draft.json --reviewer reviewer-id \
  --decision accept --rationale 'Reason based on independent inspection' \
  --output results/local/review-1.json
uv run --frozen --all-extras python -m phase12.annotations validate \
  --annotations results/local/labels-draft.json \
  --reviews results/local/review-1.json results/local/review-2.json --for-evaluation
```

Evaluation qualification requires complete coverage and two distinct accepting
reviewers, neither the annotator, bound to the exact annotation SHA. A disagree
review blocks the supplied review set. Resolve disagreements by human adjudication,
retain all earlier files/rationales in private versioned storage, revise labels and
obtain fresh reviews; changed hashes invalidate prior accepts. Review declarations
are not cryptographic identity verification and cannot detect omitted reviews or
whether a person really inspected footage. Governance must preserve the complete
review ledger. These tools enforce contracts, not truth or research ethics.

Call split_check across **all** annotation documents before study construction.
A session ID or recording SHA cannot appear in different splits. Similar trajectories,
subjects, remount sessions and near-duplicate recordings additionally require human
leakage review; hashes alone do not prevent those. Freeze development/validation/
held-out assignments before labeling-driven policy tuning. Preserve missing/rejected
sessions, reasons and reviewer disagreements; double-annotate an independently
sampled subset before estimating agreement. Report object/hazard agreement and
onset tolerance on recording/session units, not thousands of correlated frames.

A future real study must define object-to-predicted-track matching independent of
the evaluated model, reference-distance uncertainty, inter-rater agreement, privacy,
consent/retention and ethics review. Current synthetic evaluation retains oracle IDs;
these manual files are not automatically fed into the runtime or used to claim new
real-recording accuracy. The absence of real labels remains an acceptance blocker.
