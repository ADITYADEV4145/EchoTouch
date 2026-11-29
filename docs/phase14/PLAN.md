# Phase 14 — metrology and moving-cane calibration acceptance

Requested after interrupted Phase13 driver investigation. Preserve and finish that
phase's tested source/evidence first, then make a separate meaningful phase commit.
Current actual Astra trial enumerates but Device::open times out; no live depth,
RGB-depth registration or cane transform exists. Physical acceptance stays BLOCKED.
No firmware/service/motor actions and no invented calibration parameters.

Before implementation:
- Audit/reuse Phase11 Calibration/Intrinsics/align_depth/Synchronizer/DistanceFilter,
  Phase4 synthetic score calibration (not geometric calibration), Phase5 bridge and
  Phase12 independent-reference/review principles. Preserve old interfaces/defaults.
- Versioned metrology profiles bind actual sensor identity/modes/firmware where known,
  source-recording hashes, fit/held-out residuals, coordinate frames, optional cane
  transform, timing semantics and explicit validity/uncertainty domains. Missing
  geometry is null; no guessed matrix. Live qualification remains unreachable.
- Capture/fit/report CLI for checkerboard image observations, depth-imager intensity,
  matched stereo views, independent range sessions, fixture-derived mount/orientation,
  timing correspondences and drift. Missing physical data yields a required capture
  workflow, not fabricated observations or a profile labeled physical calibration.
- Robust surface estimator uses explicitly aligned geometry/support and masks,
  erodes contaminated boundaries, rejects occlusion/mixtures/poor support/staleness,
  distinguishes axial Z from radial surface range, never labels box-center depth as
  object-center truth. Inherit invalid-value/unit contracts.
- Represent empirical dispersion, declared engineering bounds and unknowns separately.
  No conversion of MAD/reprojection RMS/detection score into calibrated probability.
  Use conservative bounded contributions only with stated assumptions/provenance;
  unknown motion/timing/alignment/tracking error makes metric evidence unavailable.
- Named frame SE(3) transforms and inverses, moving-cane diagnostics and mounting
  domain checks; no reliable ego-motion compensation or world/ground geometry claim.
- Extend timing characterization around existing bounded synchronizer; known external
  event correspondences only, drift/expiry/source changes invalidate mappings. No
  nearest-pair-derived ground truth or nominal30FPS synchronization assumption.
- Versioned repeated-session protocol across range/material/angle/light/warmup/motion,
  independent reference method/error/quantity. Group at recording/session level;
  bootstrap only when independent-session support suffices. Preserve invalid/missing
  observations and failure frequency; no physical performance from synthetic fixtures.
- Automated reports, analytic geometric correctness fixtures/tests, explicit hardware
  evidence matrix; full locked pytest/Ruff/format and affected/historical replay.
- Update architecture/progress/limitations and commit/push with human identity only.
