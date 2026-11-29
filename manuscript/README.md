# EchoTouch manuscript and review package

## Focused initial paper — November29,2026

**Aditya Punjani, University of Wisconsin–Madison.**
[PDF](../output/pdf/echotouch-initial-paper.pdf) · [Full Markdown](initial-paper/draft.md) ·
[LaTeX](initial-paper/main.tex) · [Build, source/evidence and review notes](initial-paper/README.md).
This ten-page initial paper organizes the frozen Phase18 study into one coherent report;
it preserves unfavorable results and missing hardware/participant evidence. The requested
academic-paper skill guided drafting, with its adaptation/provenance recorded. The older
chronological manuscript below remains unchanged. Author declarations are still pending.

The chronological LaTeX manuscript is in `latex/main.tex`. Open the `latex/` folder in
Codex for source editing and the compiled preview. It is a venue-neutral exploratory
research draft with explicit missing-study placeholders, not an archival submission.

## Evidence and review

- `docs/research/REVIEW_PROTOCOL.md`: scope, screening/extraction rules and access limits.
- `docs/research/literature_register.json` and `.csv`: 21 paper records, full author
  lists and all requested extraction fields. Unknown details remain explicitly unknown.
- `docs/research/EVIDENCE_TABLE.md` and `COMPARISON_MATRIX.md`: readable extraction/matrix.
- `docs/research/RESEARCH_GAP.md`: revised question, precedents and claims ledger.
- `docs/research/EXPERIMENTAL_PROTOCOL.md`: completed synthetic study versus prospective
  recorded-data, bench and participant protocols; no completed-study placeholders are hidden.
- `docs/PUBLICATION_PLAN.md`: verified venue requirements/deadlines and unresolved checks.

Paths above are repository-relative. The earlier `draft.md` is historical; the LaTeX
manuscript and manuscript-ready `methodology.md` are the current writing artifacts.

## Regenerate and compile

From the repository root, using the existing locked environment:

```sh
uv run --frozen --all-extras python manuscript/tools/prepare_sources.py
```

The helper validates measurement artifact hashes and regenerates the literature CSV,
Markdown extraction/matrix, reusable BibTeX, compiler-independent reference list,
result table and manuscript input manifest. It never retrains or reruns the study.
Figures in `latex/images/` are copies of the original research exports. All six
original PNG/PDF pairs and machine-readable data remain in `results/research_engine/`.

The desktop compiler can compile this local project directly. For an exported PDF
with Tectonic installed:

```sh
mkdir -p manuscript/latex/build output/pdf
cd manuscript/latex
tectonic --keep-logs --outdir build main.tex
cd ../..
cp manuscript/latex/build/main.pdf output/pdf/echotouch-research-draft.pdf
```

The bibliography works without a BibTeX/Biber pass via `references.tex`; use
`references.bib` when adopting an actual publisher template. No final venue style
or PDF accessibility certification is claimed. Author names/affiliations are explicit
placeholders; actual authors must verify sources, contributions and disclosures.

## Reproducibility archive

After source/data/layout checks:

```sh
uv run --frozen --all-extras python manuscript/tools/build_review_bundle.py
```

The archive contains an explicit file manifest and SHA-256 hashes, source/tests,
configs/lock, raw synthetic records/results, review materials and manuscript files.
It excludes virtual environments, Git internals, caches, personal recordings and secrets.
It is a local review snapshot; no public hosting, release license or artifact DOI
has been established. Re-run the study only to reproduce measurements; timing may
vary, and fresh runs should use a separate output directory to preserve this snapshot.

## Missing evidence and release checks

The synthetic candidate does not establish safety preservation, algorithmic novelty,
lower cognitive load, actual perception/tracking, target-device real-time operation,
power/battery life or participant benefit. Simpler policies outperform it on some
measured endpoints. Complete independent source extraction, closest-policy replication,
real annotation handling, hardware safeguards and appropriately approved participant
work before making those claims. Confirm rights, authorship, venue rules, anonymization,
accessible figures/tagging/reading order and human verification before any submission.

## Phase18 frozen-protocol supplement

The current main.tex includes the prospective known-template replication and generated
Phase18 tables. Protocol/infrastructure commits precede the new experiment; all adverse
tradeoffs and missing real labels remain visible. Read docs/phase18/IMPLEMENTATION_REPORT.md
and INTERPRETATION_NOTES.md before citing results. Compiled draft:
results/phase18_manuscript/research-draft.pdf. Standard xurl is required for bibliography
wrapping; the actual23-page build was rendered and inspected at the new pages. This is
not a submission-ready empirical validation of real-world/user benefit.
