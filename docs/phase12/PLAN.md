# Phase 12 acceptance criteria, before implementation

Base d7ef0b4; clean checkout. Re-read project directive and Phases6–11 progress. Do not
promote historical PASS to current hardware qualification. Keep source-specific
receipts, failures, absent tests and blockade visible. No flashing, motors, service
installation/enabling or new participant study. Use the configured human Git identity.

1. Audit every upstream acceptance entry into a schema with allowed statuses only:
   PASS, FAIL, NOT TESTED, BLOCKED, NOT APPLICABLE; preserve verbatim original status,
   source hash, evidence type and limitations. Missing sources fail visibly.
2. Target demonstrated bugs rather than redesign: bounded JSON input reading, strict
   configuration parsing, private log permissions if needed. Preserve historical outcomes.
3. Independent annotation authoring/validation/review tools: bounded schema, source
   identity, manual references, review hashes and explicit unresolved disagreement.
   No detector predictions supplied as labels; no real labels invented for this phase.
4. Pin metrics/config/splits before runs. Existing9 methods plus exact legacy Phase5
   C scheduler under the same virtual budget; immutable same inputs, fresh seed groups,
   all methods reported. Synthetic template dependence and unmatched extra gates disclosed.
   Held-out block intervals exploratory; frames never treated as independent subjects.
5. Reuse full unit/interface/fault/native tests, add deterministic randomized contract
   invariants, annotation and preflight tests, restart/cleanup and bounded profiling.
   Scenario matrix maps each optical condition to genuine evidence or an open gate.
6. Reproducible manifests: Git+dirty state, source/config/lock/data/model/calibration/
   firmware hashes, OS/CPU/runtime/provider, seeds, raw timings and structured logs.
   Export latency quantiles/dashboard, CPU/memory/drop/queue diagnostics; absent physical
   power/thermal/haptic quantities are null, not zero or copied from earlier runs.
7. VENTUNO diagnostic preflight/launcher + least-privilege optional systemd template,
   exact device/model checks, offline environment, per-run private logs, graceful signals,
   bounded restarts and no physical activation. Service NOT TESTED on target unless actual.
8. Full locked python -m pytest/Ruff/format, Phase0/historical/native and real recorded
   CPU replay. New runs linked to source; no raw recordings/weights/secrets committed.
9. Acceptance/failure register, architecture/methods/reproduce/manuscript supplement,
   README/progress updates, meaningful commit and push. No claims of hardware validation,
   safety improvement, novelty or participant benefit from these software checks.
