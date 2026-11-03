# EchoTouch

Current local extension: [Phase 3 implementation report](docs/phase3/IMPLEMENTATION_REPORT.md).
The pipeline now runs pinned pretrained CPU detection on real registered RGB-D PNG
recordings, builds a current-view scene, replays A/B/C and drives a virtual wristband.
The [methods and limits](docs/phase3/METHODS.md) distinguish integration smoke from
hazard accuracy. Moving-camera guidance is unavailable; no real navigation efficacy
or hardware compatibility is established. No Phase 3 changes have been committed or pushed.

From this repository, after optional local assets are acquired:

```sh
UV_CACHE_DIR=.uv-cache uv sync --frozen --all-extras
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m pytest -q tests deployment/tests
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase3.experiments --output results/local/phase3-new-study
```

Real acquisition/replay commands and versioned output paths are in
[Phase 3 reproduction](docs/phase3/REPRODUCE.md). Recordings and RGB previews stay
under ignored local directories. Historical results below retain their original scope.

Research platform for **uncertainty-aware, context-adaptive tactile alert scheduling**
for assistive spatial awareness. The proposed benefit is a hypothesis, not a result.

The event research engine now implements A/B/C, staged risk scoring, frozen synthetic
reliability calibration, ten scenario families, baseline sweeps and feature ablations.
See the [measured report](results/research_engine/REPORT.md) and [exact methods](docs/RESEARCH_ENGINE_METHODS.md).
Stage 3 is not validated for deployment: simpler rules outperform it on some timing outcomes.

## Phase 2 development

[Phase 2 plan](docs/PHASE2_PLAN.md) retains the submitted hardware and proposes a
removable upper-cane enclosure, with no mounting compliance claim. The four audited
correctness fixes pass their [Phase 2A acceptance checks](docs/phase2/PHASE2A_REPORT.md).
Historical results and manuscript tables remain tied to their original implementation.
New work stays local pending explicit push approval.

The [first Phase 2B increment](docs/phase2/PERCEPTION_INCREMENT.md) implements
calibrated box-depth geometry, conservative tracking and A/B/C observation adaptation.
Its tests use provided fixture boxes. Pretrained inference, real-recording validation
and the remaining Phase 2B acceptance criteria are still open.

## Current audit

The [prioritized audit](docs/audit/2026-11-03_AUDIT.md) identifies readiness blockers
and reproduced interface/freshness gaps. [Audit tools and evidence](audit/README.md)
repeat the 4200-run study without changing original results. These checks are not
independent human review or physical-device validation.

## Edge deployment track

Start with the [compatibility matrix](docs/deployment/COMPATIBILITY_MATRIX.md) and
[integration plan](docs/deployment/INTEGRATION_PLAN.md). Product specifications are
separate from physical verification; the current board datasheet body-separation
requirement remains an integration gate for the proposed cane configuration. The
historical research evidence is preserved. The [isolated deployment prototype](deployment/README.md)
includes a tested virtual wristband protocol and an unrun hardware-test ledger.

## Current manuscript and literature review

The [LaTeX research draft](manuscript/latex/main.tex) reports the measured synthetic
tradeoffs and explicit missing-study placeholders. The [21-paper evidence register](docs/research/EVIDENCE_TABLE.md),
[comparison matrix](docs/research/COMPARISON_MATRIX.md), [revised research gap](docs/research/RESEARCH_GAP.md)
and [publication plan](docs/PUBLICATION_PLAN.md) distinguish verified precedents from
claims still requiring evidence. Compilation and package commands are in
[manuscript/README.md](manuscript/README.md). No submission has been made.

## Research engine reproduction

```sh
uv sync --frozen --all-extras
uv run --frozen --all-extras pytest -q
uv run --frozen --all-extras python scripts/evaluate_research.py
uv run --frozen --all-extras python scripts/analyze_research.py
```

Produces 4200 replays over 200 synthetic sequences (100 held out), CSV metrics,
compressed raw events/labels/decisions, hashes, error analysis, template-cluster
intervals and six PNG/PDF figures. No external dataset is downloaded. Real-data
candidates and unresolved permissions are recorded in [dataset_manifest.json](configs/dataset_manifest.json).
The [manuscript methodology](manuscript/methodology.md) describes the actual experiment.
Algorithms receive metric tracks; the generator supplies identities, classes,
approximate motion and context. No learned perception or physical output is implemented.

Phase 0 implements an offline synthetic RGB-D → depth sectors → distance-threshold
alerts → four-motor logical simulator. It also replays registered RGB-D NPZ files.
There is no trained detector, physical BLE output, wearable firmware or on-device learning.

Experimental aid only; not a replacement for a cane, guide dog or established mobility
practices. No human testing is authorized by this repository.

## Run

Use Python 3.12 and uv. The lock covers the declared Python 3.11–3.14 range;
local validation is on Python 3.12/macOS arm64. CI defines a Linux version matrix.

```sh
uv sync --frozen --extra dev
uv run --frozen echotouch-demo --config configs/phase0.json --output results/local/approach.json
uv run --frozen echotouch-demo --scenario multiple --save-recording results/local/scene.npz --output results/local/multiple.json
uv run --frozen echotouch-demo --recording results/local/scene.npz --output results/local/replay.json
uv run --frozen echotouch-demo --scenario dropout --output results/local/dropout.json
uv run --frozen --extra dev pytest -q
uv run --frozen --extra dev ruff check .
uv run --frozen --extra dev ruff format --check .
```

If a managed workspace restricts the global uv cache, prefix uv commands with
`UV_CACHE_DIR=.uv-cache`. No privileged install or device is required for simulation.

The JSON includes raw alerts, health events, pulse timelines, four motor samples,
configuration, seeded scene parameters, input/source hashes and scheduler timing samples.
Motor channels 0–3 correspond to image columns from left to right. This mapping is
provisional and says nothing about the safe direction in which a person should move.
`--scenario` supports approach, retreat, empty, multiple, dropout and noisy fixtures.

## Project map

| File | Purpose |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Interfaces, units, implemented and future stages |
| [HARDWARE.md](HARDWARE.md) | Official evidence and unresolved feasibility gates |
| [RESEARCH_PLAN.md](RESEARCH_PLAN.md) | Hypotheses, baselines and evaluation design |
| [EXPERIMENTS.md](EXPERIMENTS.md) | Reproduction and metric definitions |
| [PROGRESS.md](PROGRESS.md) | Verified phase status and environment audit |
| [DECISIONS.md](DECISIONS.md) | Assumptions and engineering rationale |
| [LIMITATIONS.md](LIMITATIONS.md) | Technical and scientific constraints |
| [docs/PHASE1_PLAN.md](docs/PHASE1_PLAN.md) | Detailed gated implementation plan |
| [docs/research/RELATED_WORK.md](docs/research/RELATED_WORK.md) | Initial primary-source comparison |
| [manuscript/latex/main.tex](manuscript/latex/main.tex) | Current exploratory manuscript with measured results |

Source is under `src/echotouch`, tests under `tests`, versioned defaults under `configs`.
Raw Phase 0 verification reports are in `results/phase0`. Generated personal recordings
belong under ignored `data/` or `results/local/`; do not commit identifiable footage.
No project license has been selected; obtain permission before external redistribution.


### Phase 4 reliability and edge preparation (local, uncommitted)

[Implementation report](docs/phase4/IMPLEMENTATION_REPORT.md),
[acceptance checklist](docs/phase4/ACCEPTANCE.md), and
[reproduction commands](docs/phase4/REPRODUCE.md) distinguish synthetic, recorded,
mock/native-controller and unavailable hardware evidence. The software adds
per-hazard regression traces, calibration candidates, RGB-D ego-motion diagnostics,
a gated DepthAI adapter, execution profiles, portable C++ wrist logic and a v2
mock/GATT boundary. No automatic fallback or physical deployment is enabled.
The Phase4 manuscript supplement compiles; previous experiments are preserved.

## Phase 5 software path

The Astra Pro/UNO Q software entrypoint, shared live/replay dashboard, raw recording
and virtual-only USB service are implemented. Physical output remains disabled.
See [software handoff](docs/phase5/SOFTWARE_HANDOFF.md) and
[run commands](docs/phase5/REPRODUCE.md). Real Astra RGB and UNO USB ACKs were
measured; actual Astra depth, registration and motors remain bench gates.
