# Reproduce the frozen-protocol software study

Use the locked checkout; no downloads, board, BLE link or physical motor is required.
All destinations must be NEW directories; preserve failures and original artifacts.

```sh
UV_CACHE_DIR=.uv-cache uv sync --frozen --all-extras
MPLCONFIGDIR=results/local/matplotlib uv run --frozen --all-extras python -m pytest
uv run --frozen --all-extras ruff check .
uv run --frozen --all-extras ruff format --check .
uv run --frozen --all-extras python -m phase18.run --output results/local/phase18-study
uv run --frozen --all-extras python -m phase18.run --replay results/local/phase18-study/sequences.jsonl.gz --output results/local/phase18-replay
uv run --frozen --all-extras python -m phase12.compare results/local/phase18-study results/local/phase18-replay --output results/local/phase18-comparison.json
uv run --frozen --all-extras python -m phase18.summarize --study results/local/phase18-study --output results/local/phase18-analysis
MPLCONFIGDIR=results/local/matplotlib uv run --frozen --all-extras python -m phase18.figures --study results/local/phase18-study --analysis results/local/phase18-analysis --output results/local/phase18-figures
uv run --frozen --all-extras python -m phase18.secondary --study results/local/phase18-study --output results/local/phase18-secondary
uv run --frozen --all-extras python -m phase18.report --study results/local/phase18-study --analysis results/local/phase18-analysis --output results/local/phase18-report
```

`phase18.run` delegates to Phase12's existing ten method adapters, with opt-in detailed
trace records. Its default compact trace/logical output is unchanged. Models, source
labels and scheduling code are not replaced. The protocol points to design9a5fad8;
source/config/lock environment snapshots record exact installed sources and current
Git parent/dirty state. A replay uses frozen serialized primitive observations/labels,
not newly generated floating-point data. Logical comparison excludes noisy CPU times,
but checks episode outcomes and all input/label hashes. Same-host repeat only; no new
cross-platform bitwise claim. Replays are not additional independent experiments.

The primary file defines240 sequences and2400 configurations,200 heldout sequences in
20 shared seed blocks. Unit tests use distinct small fixtures, never the primary seeds.
No thresholds/models/policies are tuned using heldout outcomes. New random seeds reuse
known template families; the study remains exploratory conditional evidence.

## Real/hardware refusal

```sh
uv run --frozen --all-extras python -m phase18.run --stratum real_moving --output results/local/phase18-real-status
```

This writes BLOCKED.json, no accuracy numbers, because no independently reviewed real
hazard dataset/association contract is available. Real static, moving, cane and participant
strata remain separate. Use Phase12 empty manual templates, Phase18 fact/review/paired
agreement tools and the dataset manifest to prepare future independent annotations.
Declaring two names does not externally authenticate human reviews. Do not repurpose
detector outputs or replayed predictions as ground truth. No actual human annotations
were collected by this phase.

Prior real30-pair RGB-D CPU data can still run diagnostic regression, without hazard
accuracy or physical actuation claims:

```sh
uv run --frozen --all-extras python -m phase16.verify --recording --output results/local/phase18-runtime
uv run --frozen --all-extras python -m phase4.regression --output results/local/phase18-historical
```

The optional recorded path needs existing private licensed data and pinned model. Do
not download a replacement or publish images/semantic traces. Source archives contain
own code/config/lock only; raw published study traces are synthetic. All physical timing
columns remain null. See Phase17 matrix for pending cable/power/BLE/motor/endurance gates.

## Artifacts and manuscript

Study: environment/source archive, policy, inputs/labels, full compressed sequences,
per-method accepted cues/reasons/detail/host timing, metrics and episode outcomes.
Analysis: pooled/block/stratum tables, paired effects, deadline sensitivity, conditional
latency/ranking, calibration/coverage, evidence-linked inferred failure database and
case example. Report/figures derive from these files, not manually entered numbers.
Root-cause tags overlap and require review; zeros never validate an unobserved stage.

Manuscript extension retains original results and research-assistance disclosure.
Generated table/text files are copied to manuscript/latex/generated/phase18_* for build;
figures reference results/phase18_figures. Compile the existing main.tex with Tectonic
and inspect the new pages. No venue submission, author change or benefit claim follows.

Final published analysis/figures/report use v2; v1 retains the initial illustrative
late case. Numerical tables/contrasts are identical. Publication source snapshot adds
secondary.py and presentation refinements after primary inspection; original measured
source remains in phase18_study_v1. See INTERPRETATION_NOTES.md for timing and scope.

Secondary_v2 distinguishes legacy health edge notifications from persistent state;
raw original counts remain. The v2 reconstruction does not alter primary outcomes.
See the interpretation note and retained availability CSV columns before comparisons.
