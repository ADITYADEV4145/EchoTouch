# Phase 11 pre-implementation plan

Startd1b3189, clean repository. Read current truth: Astra RGB works, depth2bc5:0403
has a legacy OpenNI USB-timeout blocker, no verified live depth/alignment/distance
on VENTUNO Q. Do not flash firmware, infer monocular scale or synthesize live depth.

Audit: reuse sensors.orbbec.OpenNIDepth and its C++ bridge, vision CameraModel,
estimate_box/BoxObservation, Tracker, Frame, existing PNG recording checks and
Phase8 EvidenceFrame. Keep all old APIs/default experiments intact. New rgbd module
extends metadata, validation, source lifecycle, clock pairing, calibration/geometry,
uncertainty and temporal distance; it does not replace RGB inference/runtime.

Acceptance before implementation:
- Strict owned/raw immutable depth contract: formats/scales, explicit invalid values,
  dtype/stride/allocation bounds, timestamps/source/epoch/calibration, optional masks.
- Unavailable/recorded/synthetic/OpenNI/future adapter semantics. OpenNI SDK open/read
  isolated behind bounded process deadlines; no timeout converted into a depth frame.
- Monotonic validation, range/support/freshness/change detection; bounded capture.
- Bounded one-use timestamp matching with explicit clock maps, offset uncertainty,
  sync/approximate/unavailable labels, drop/unpaired accounting, no forced pairing.
- Resolution/device/domain/version-bound calibration with distortion/extrinsics,
  candidate checkerboard/known-distance reports and pinned validation thresholds.
  No candidate/JSON flag qualifies live hardware; its receipt gate stays unverified.
- Reuse robust ROI depth and tracker; add edge/occlusion/mixed-depth checks and
  explicit random/systematic/timing uncertainty. Missing uncertainty disables motion.
- Bounded temporal history; reject isolated far outliers, surface sudden near values
  immediately with motion disabled, expire/dropout/reset instead of carrying stale values.
- Radial motion only with consistent temporal support and stationary-camera evidence;
  TTC unavailable without explicit stable same-ray/constant-velocity assumptions.
- Mount/drift metadata and checks; no ground/cane transform from unknown pose.
- Synthetic analytic fixtures are marked synthetic, never presented as measured
  frames; private real recordings stay private. No prediction-derived ground truth.
- Full locked pytest/Ruff, Phase0/historical and affected recorded replay; preserve
  negative outcomes. Hardware gates NOT VERIFIED without genuine measurements.
- Source/evidence/docs/progress/README; commit/push human identity only, no AI trailer.
