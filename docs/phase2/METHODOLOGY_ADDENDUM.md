# Phase 2 methodology addendum — implementation evidence only

This addendum does not revise historical synthetic results, tables, conclusions or
the implementation hash that generated them. It is material for a later versioned
manuscript after the appropriate experiments exist.

Registered RGB-D frames are interpreted as axial depth in meters with per-recording
pinhole intrinsics. The current post-detection adapter accepts image-coordinate
bounding boxes and uncalibrated category scores. It estimates distance using central
box depth summaries, excludes invalid or low-quality samples, and marks insufficient
support or broad mixed-depth distributions as unknown. Three-dimensional positions
are projected through the box center; the existing risk engine receives horizontal
right/forward coordinates and an explicitly heuristic depth-spread proxy.

Category-gated overlap association preserves recent identities subject to conservative
ambiguity rules. Only visible objects with usable current depth are exposed to the
scheduler. Unknown camera motion disables object velocity prediction; camera
stationarity must be independently established before successive consistent motion
estimates can become eligible. This is motion inhibition rather than compensation
for cane sweeping. Source recovery requires explicit upstream evidence.

The adapter is tested using hand-constructed geometric fixtures and synthetic NPZ
roundtrips. Fixture detections are not outputs of a pretrained network. Software
assertions establish expected projection, depth rejection, association and scheduler
interface behavior; they do not establish detection accuracy, tracking accuracy,
perception calibration, hazard recall, notification usefulness or navigation safety.

Recorded-data experiments remain **NOT PERFORMED**. Before results can be reported,
freeze source/weight hashes, licensing, preprocessing, grouped splits and independent
annotations; compare per-recording detection, metric error, identity/motion errors,
health behavior and A/B/C notification endpoints. Keep detector/calibration training
separate from held-out evaluation. Predefine inference latency scopes and include
misses beside conditional latency. No learned prioritizer or participant outcome
is introduced by this implementation increment.
