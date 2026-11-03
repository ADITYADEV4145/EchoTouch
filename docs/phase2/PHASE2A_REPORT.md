# Phase 2A correctness report

2026-11-03. Starting revision `0ffc04e`. Software fixtures and local CPU only;
no camera, BLE radio, motor, cane or participant was tested. Published results,
manuscript result tables and audit evidence were not overwritten.

## Acceptance outcomes

| Finding | Cause | Correction | Verification |
|---|---|---|---|
| A: false motion flags | Python truthiness admitted strings/numbers | Require actual boolean; validate string IDs/categories at Track construction | Direct and JSON replay rejection; false disables TTC |
| B: delayed ACK | Admission checked packet expiry but assumed timer callbacks enforced other deadlines | Check source TTL and ACK deadline in ACK callback; close/disarm and queue one STOP; late source refresh cannot revive a session | Boundary 99/100 ms, source 250 ms, no preceding tick, duplicate/retry, old-session and expired packet tests |
| C: unsupported recovery | Default true health plus an empty object list cleared uncertainty | Default health assertion is now None; an unknown state stays latched until explicit current `sensor_ok=True`, with usable/fresh observations when present | Uncertain→empty/good stays unknown; explicit healthy empty scene recovers; failure/recovery across A/B/C |
| D: isolated depth | Minimum of any valid pixel dominated a sector | Require three depth-consistent pixels within a 3×3 neighborhood before admitting a minimum | Single/disconnected outliers ignored, three-pixel thin obstacle retained, invalid and low-confidence support excluded |

Depth support includes the center pixel, stays within the same sector, and uses
`max(0.05 m, 0.05 × center depth)` tolerance. Both support count (3–9) and absolute
tolerance are configurable. Coverage still must exceed the configured fraction.
This is an explicit robustness/support tradeoff, not a statistically calibrated
distance estimate. One/two-pixel obstacles can be missed and clustered bad depth
can still pass. No claim of improved real-world hazard recall follows.

`sensor_ok=True` must be supplied by a trustworthy acquisition/quality boundary for
that timestamp; merely wrapping detections in a Snapshot must not set it true.
Unknown status can coexist with fresh proximity cues, matching the existing degraded
observation policy. This is not proof the entire observed environment is healthy.
The transport STOP still needs an operating transport loop and physical receiver;
no software callback can guarantee a stop during a stalled host or failed radio.

## Executed checks

- Initial new regressions: **23 failed, 4 passed** on the audited implementation.
  Invocation uses `python -m pytest` so the repository deployment package resolves.
- Corrected full suite: **158 passed**, including two provenance verification tests.
- Ruff lint and format checks, frozen offline lock and installed dependency checks pass.
- Seven 60-frame Phase 0 cases/replay pass in a new directory. Approach 40, retreat
  21, empty 0, multiple 61, dropout 0, noisy 41, replay 61 proximity events.
- Full CI-equivalent study: **200 sequences, 4,200 runs**. All non-timing metric rows
  equal the archived study; analysis and six figure pairs regenerated separately.
  The inputs already use explicit valid booleans/health assertions, so these fixes
  do not change those archived scenario outcomes. New source hashes differ by design.
- Virtual transport demonstration exactly matches the archived normal-case trace.
  Bench ledger validates structure: **11 not_run**, zero physical passes.
- Manuscript exports verify against measured commit
  `0e42db363b13fcf4f29020bd0212daa48952d1a8`; historical export bytes remain unchanged.
  Runtime `require` checks now remain active under Python optimization (`-O`).
- Diff verification shows no change in historical results, manuscript/latex,
  docs/research, audit/evidence, configs or uv.lock. No new remote CI was run.

Local `observe` microbenchmark: one warmup, 30 calls per resolution on uniform
synthetic depth, Python 3.12/macOS arm64. Median/p95 milliseconds:

| Resolution | Median | p95 |
|---|---:|---:|
| 16×12 | 0.190 | 0.285 |
| 320×240 | 5.081 | 5.875 |
| 640×480 | 21.154 | 22.221 |

This measures corrected depth reduction only; it excludes detector, tracking,
transport and device overhead, is sensitive to host load, and establishes no edge
performance or deadline guarantee. Raw samples and check logs are local under
`results/local/phase2a/`; rerun commands use a fresh output directory.

## Files and reproduction

Behavior: `src/echotouch/research/{events,scheduling}.py`, `config.py`, `perception.py`,
`deployment/mock.py`. Regressions: `tests/test_phase2_correctness.py`,
`deployment/tests/test_phase2_ack.py`, updated existing contract tests. Supporting
verification: `scripts/verify_phase0.py`, `manuscript/tools/prepare_sources.py`,
`tests/test_evidence_verification.py`, `.github/workflows/`, `phase2/benchmark_depth.py`.
Architecture/decisions/limitations/progress and the Phase 2 plan record the changes.

```sh
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m pytest -q tests deployment/tests
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff check .
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff format --check .
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python scripts/verify_phase0.py --output results/local/phase2a-repeat/phase0
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python scripts/evaluate_research.py --output results/local/phase2a-repeat/study
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python scripts/analyze_research.py --output results/local/phase2a-repeat/study
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase2.benchmark_depth --output results/local/phase2a-repeat/depth.json
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python manuscript/tools/prepare_sources.py --measured-source-ref 0e42db363b13fcf4f29020bd0212daa48952d1a8
```

## Boundary decision

The four scoped correctness criteria pass; Phase 2A is complete as a software
correction. The broader audit's live-perception, physical-stop and manufacturer
integration blockers remain. Proceed incrementally to 2B with box-depth geometry,
explicit camera calibration, conservative tracking and validated detector adapters;
do not relabel synthetic fixtures as real recordings. No hardware substitution or
push is authorized by this phase report.
