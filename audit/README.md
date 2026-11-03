# Reproduce the 2026-11-03 audit

Baseline: `0e42db363b13fcf4f29020bd0212daa48952d1a8`.
The [prioritized report](../docs/audit/2026-11-03_AUDIT.md) covers engineering,
perception, methods, novelty, accessibility and reproducibility. The same assistant
helped build the repository; this is not an independent second human review.

## Audit commands

Run from the repository root with the existing locked environment:

```sh
uv run --frozen --all-extras python -m pytest -q tests deployment/tests
uv run --frozen --all-extras ruff check .
uv run --frozen --all-extras ruff format --check .
uv run --frozen --all-extras python -m audit.probes
uv run --frozen --all-extras python -m audit.reproduce_study --output audit/local/reproduction
```

The full-reproduction command requires a **new** directory under ignored audit/local/;
choose another name on subsequent runs. It refuses existing directories and locations
outside that root, including the canonical results/research_engine snapshot. The
normal study CLI lacks that protection, which is finding M05.

`probes.py` observes malformed runtime inputs, delayed ACKs, health transitions,
early-warning matching, residual context in ablation, toy depth sensitivity, array
mutability, assert-based integrity checks and archive scope. Its malformed/changed
data is synthetic or in disposable copies. Hash checks ensure original measured
source, lock and research artifacts remain unchanged. A successful probe execution
means observations were recorded, **not that the identified defects are fixed**.
After remediation, observations may change; this report is scoped to the baseline.

The full study repeats 200 sequences ×21 policies, regenerates six figure pairs in
the new directory, compares all non-timing metric rows and summary/interval tables,
and checks deterministic raw input/annotation/calibrator/config hashes. It uses
the original implementation, so it cannot independently establish method validity.
Timing is intentionally excluded from equality. No figure-PDF byte identity or new
layout/accessibility certification is claimed.

## Evidence files

- `evidence/probes.json`: actual software observations, including reproduced weaknesses.
- `evidence/reproduction.json`: full computational replication checks/environment.
- `evidence/ci_runs.json`, `ci_matrix.json`: read-only GitHub status records for the
  audited revision; not future CI results or device tests.
- `evidence/primary_sources.json`: targeted primary-source rechecks and review limits.
- `evidence/verification.json`: audit checks and source/lock/artifact preservation.

All physical tests remain unperformed. Host package/lock checks, software tests,
archived hashes and official specifications are distinct from real perception,
wireless reliability, motor latency, body-use suitability and participant benefit.
No mitigation changes were made to the audited implementation or historical results.
