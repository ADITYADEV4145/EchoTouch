# Phase16 software evidence

Synthetic/native controls and recorded CPU diagnostics are separate experiments.
The recorded summaries contain aggregate measurements only; no real images, bounding
boxes, private recordings, SDK binaries or model weights are included here.

- `summary.json`: verification aggregate, including scoped latency distributions.
- `simulation/` and `replay/`: 40-frame synthetic session traces and frozen input events.
- `replay-comparison.json`: independent input/policy/operator/feedback/decision checks.
- `faults.json`: 17 fault/configuration cases, with actual mechanism and remaining scope.
- `synthetic-fault-traces.tar.gz`: logs/config/summaries for the 16 runtime injections;
  unsafe configuration is rejected before creating a runtime trace. Entry SHA256s are
  in `synthetic-fault-index.json`. Extract only into a new private local directory.
- `recorded-summary.json` and `recorded-provenance.json`: one 30-frame recorded CPU run,
  not real hazard accuracy or physical latency evidence.
- `measured-source/`: exact source snapshot used by verification and environment receipt.
- `publication-source/`: later snapshot adds the analysis-only report module.
  `source-scopes.json` records both identities; measured files were checked unchanged.

Native ACKs are software callbacks. T8/physical onset remains null. No hardware trial
was performed. Historical negative findings remain in their original result packages.
See [implementation report](../../docs/phase16/IMPLEMENTATION_REPORT.md),
[checks](../../docs/phase16/evidence/checks.json), and
[recorded-stage figure/CSV](../phase16_analysis/).
