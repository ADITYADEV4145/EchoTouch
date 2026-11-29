# Phase14 — metrology software and physical acceptance boundary

Software acceptance checks pass. **Physical acceptance remains BLOCKED.** The Astra
still fails Device::open; this phase collected no physical calibration/range/clock/mount
measurements and enabled no live metric guidance. Phase13 was first committed/pushed
as93b9314 with the actual failed driver evidence. Existing production interfaces,
working research artifacts and historical scheduler outcomes were preserved.

Implemented additive `echotouch.metrology`:

- Versioned sensor/domain/timing/mount profiles with content-bound geometric/evidence
  companions, explicit null pending Astra profile, named proper SE(3)/inverse and
  survey-point mount fitting. Bundle output embeds legacy geometry plus RGB→depth.
- Private-image corner extraction, fixed split intrinsic fitting with separately reported
  held-out pose-fit residuals, independently timed stereo fitting and inverse convention,
  mount/orientation fit, affine external-event clock/drift characterization, known-range
  session analysis and matched drift reports. Actual image acquisition still depends on
  the existing source adapter/qualified driver; these tools cannot make failing depth
  available. No depth-intensity support is invented.
- Eroded depth-grid support, unit/sentinel/range/freshness checks, full-support mixture/
  discontinuity/occlusion rejection and robust observed surface statistics. Reports
  radial surface range and axial/point diagnostics separately from any object-center claim.
- Conditional engineering error envelope with separately exposed empirical dispersion.
  Required unknown components withhold metric evidence. Clock empirical fit residual
  remains empirical, with declared allowances; no probability or physical bound fabricated.
- Stateful source/clock/mount/geometry invalidation, explicit disconnect handling and
  null distance payloads. Existing bounded Synchronizer remains unchanged. No automatic
  clock/profile installation, calibration fallback, ego-motion compensation or motor output.
- Session/recording split-leakage checks, failures retained, conditional equal-session
  summaries and optional session bootstrap requiring explicit independence design. Raw
  CSV/JSON, analytical source snapshots, SVG/PNG and physical protocol/dataset manifest.

## Verified software evidence

Full locked suite:509 passed,4 hardware skips (dashboard loopback exercised). New29 tests
cover geometric transforms/inverse, intrinsic/stereo capture/fits, timing/freshness,
invalid/zero/saturated/mixed depth, masks/boundaries, resolution/missing calibration,
mount/clock/source fault handling, profile files/evidence hashes, session independence/
leakage and fallback abstention. These are analytical/programmatic fixtures, not physical
calibration. Affected31-test rerun also passes after source-provenance/export changes.
Ruff/format and installed dependency compatibility pass. Original Phase0,1170 historical
comparisons/936 rows,30-pair recorded depth/model replay,40-frame native mock replay with
12 injected faults and frozen Phase12 CI replay remain checked; receipts list exact scope.

[Public analytic control](../../results/phase14_analytic_v4/summary.json):20 observations,
five exact planes and9 failure controls; no physical observations or confidence interval.
[Analysis](../../results/phase14_analysis_v4/report.json) and
[figure](../../results/phase14_analysis_v4/range_errors.svg) show only floating-point
residuals. Zero/tiny numerical errors are not hardware accuracy. Three held-out analytic
session IDs are software controls, not independent experimental subjects. Development
v1–v3 snapshots are retained privately; final v4 is the public reproducible source and
metadata snapshot, not a separate study. Source digest is recorded in the public summary;
parent Git SHA plus dirty=true accurately identifies work performed before this commit.

[Physical report](../../results/phase14_physical_empty_v1/report.json) has0 rows and null
accuracy/failure/CI; [pending bundle](../../results/phase14_pending_v1/report.json) exposes
missing geometry and no qualification. No results were made successful by deleting failed
observations. Statistical/optical assumptions and thresholds are provisional and require
independent measurement; see [Methods](METHODS.md), [audit](AUDIT.md),
[reproduction](REPRODUCE.md), [protocol](HARDWARE_PROTOCOL.md) and [matrix](HARDWARE_EVIDENCE.md).

## Remaining work and readiness

Ready for offline software demonstration and controlled collection-tool rehearsal.
Not ready for physical metric guidance, unsupervised cane use, hardware accuracy claims,
controlled efficacy conclusions or publication results about moving-cane performance.
New surface estimator is not wired into the production hazard runtime; this preserves
its reviewed interfaces and avoids enabling unqualified hardware. Real recording surface
mask quality, supported target depth-imager intensity capture, target CPU/memory/latency,
mount stability and all physical error components remain unmeasured. The next work is
causal driver resolution, genuine depth, surveyed independent fit/held-out calibration
and range/clock/motion evidence; only then review a live-qualification implementation.
