# Calibration, association and distance tracking

## Geometry and validity

Coordinates are right/down/forward, depth is axial Z in meters, and extrinsics map
**depth imager to RGB imager**: `p_rgb = R p_depth + t`. Calibration schema1 stores
source IDs, intrinsics at each resolution, lens model (`none` or Brown–Conrady5:
k1,k2,p1,p2,k3), orthonormal R, translation in meters, raw scale, version/provenance,
UTC interval and mount domain. Unknown geometry is unavailable, not a guessed FOV.
Registered depth requires identical output-camera intrinsics/distortion and identity
extrinsics. Calibration references alone never prove registration.

Unproject using undistorted depth rays; transform; project with RGB distortion;
nearest-positive-Z z-buffer resolves overlaps; disocclusion holes stay invalid.
This supports fixed camera-to-camera extrinsics, **not** a world map or cane pose.
Optional mount ID, observed rotation delta, fiducial residual and motion evidence
are checked against the stored domain. Unknown required mount evidence, changed
mount or excessive residual/delta abstains. Default2deg/2px drift limits are design
choices, not empirically validated accessibility thresholds. Camera moving/unknown
also inhibits approach estimation. Absolute orientation and cane/ground transforms
remain unavailable without independent pose calibration; mount IDs are operator
metadata, not sensor measurements.

## Laboratory workflow and predeclared thresholds

1. Resolve the existing Astra driver blocker or qualify a replacement **with user
   authorization**. Save USB/firmware/SDK/configuration and actual frame metadata.
2. Collect diverse checkerboard RGB and **depth-imager intensity** views at measured
   square pitch. Never calibrate intrinsics from a colored depth-map image. Use
   `checkerboard_corners` for uint8 RGB/gray detection and subpixel refinement;
   omit failed detections explicitly. Record accepted/rejected view counts.
3. Split by capture session/pose before fitting. Keep held-out poses/distances and
   a later remount session separate; repeated corners/frames are not independent
   test subjects. Fit each camera with `checkerboard_candidate`; retain per-view
   residuals. `stereo_candidate` uses matched exposure views and fixed intrinsics,
   requiring explicit timing evidence. Square coordinates must be meters.
4. Evaluate withheld correspondences with `alignment_report`, and measure actual
   flat-target distances independently from the imager optical center with documented
   reference error. Specify axial target geometry; Euclidean object-center range
   is a different quantity. Repeat each distance; report invalid pixels, bias,
   RMSE, relative error and within-distance sample standard deviation.
5. Review distortion residuals across the field, depth edges/holes, scales, repeatability,
   drift, latency and endurance. A candidate PASS does not install/qualify calibration.
   Preserve negative runs and immutable observations, separate fit/test manifests.

Pinned before the experiments in `configs/phase11/calibration_thresholds.json`:
minimum10 fit views, aggregate RMS<=.5px, every fit view RMS<=1px; >=6 range samples
across>=3 distances, maximum absolute error<=.05m, relative error<=.03, sample
repeatability SD<=.02m; held-out alignment RMS<=.75px. These engineering screening
values exercise failure gates; no claim that they establish clinical safety or
suitability. Report sensitivity in a future independent physical study; do not tune
them on the held-out set. All reports contain schema, provenance, numerical residuals,
thresholds, candidate_pass and hardware_verified=false. Physical reference kind is
a required observation declaration, not automated verification of the reference.

Generate a report without installing calibration:

```sh
uv run --frozen --all-extras python -m phase11.calibrate range \
  --observations fixtures/phase11/known-distance-analytic-v1.json \
  --output results/local/range-candidate.json
```

Other kinds: `checkerboard` consumes object_points_m / image_points_px / image_size /
origin / provenance; `stereo` consumes object_points_m / depth_points_px / rgb_points_px /
origin / provenance / timing_evidence and `--calibration` with fixed intrinsics;
`alignment` consumes expected_uv / projected_uv / split=held_out / provenance.
Range consumes measured_m / reference_m / reference_kind / provenance. Input JSON
is bounded by existing strict `read_json`; reports refuse overwrites. Calibration
`save/load` round trips versioned JSON. The included known-distance file is analytic,
not a physical fixture report. No reviewed physical calibration exists in this phase.

## Robust association and uncertainty

Reuse the existing central60% box ROI, requiring >=6 samples and >=50% valid support,
median Z and MAD/spread. Reject boundary-truncated boxes, explicit occlusion, inadequate
support and 90–10 percentile spread >max(.15m,.1Z), in addition to legacy depth checks.
Occlusion is a caller diagnostic, not an implemented occlusion detector. A coherent
background can still pass inside an incorrect detection; these rules do not identify
a physical object surface or prove detection correctness.

Undistort the box center ray q, position `p=Z(q_x,q_y,1)`, range `r=||p||`.
Report axial/radial quantities separately, m units implied by names, sample count,
valid ratio, timestamp/clock, method, origin, status and reasons. Missing quantities
are null. Random/design proxy is max(legacy ROI proxy, quantization/sqrt(12), declared
noise floor)*r/Z. Float-meter quantization uses float32 spacing, not a one-meter step.
Systematic proxy combines translation SD, rotation SD*r and pixel-intrinsics SD*Z/fmin
in quadrature. Timing proxy is `(abs(delta)+offset_bound)*declared_speed_bound`;
without a justified speed bound at nonzero mismatch it is unavailable. Aggregate
is root-sum-square of known components, **not a calibrated confidence probability**.
This simplified propagation neglects covariance and full Jacobians. Unknown required
uncertainty inhibits qualified metric tracks. Do not estimate it from model confidence.
Publisher/default TUM alignment stays diagnostic even when a numeric ROI is returned.

## Temporal policy and motion

Per existing conservative track identity, keep at most8 samples for .6s; expire after
.25s and clear on dropout, source/calibration change, nonmonotonic time or >.25s gap.
A jump >max(.3m,4*combined proxy SD) is a discontinuity. Isolated farther jumps return
unavailable until confirmed by the next consistent observation. Sudden closer jumps
are returned raw immediately and clear motion history. This asymmetry can admit a
false near cue and delay genuine receding range; it needs physical error evaluation.
Otherwise output min(current range, inverse-variance weighted mean), retaining the
largest uncertainty instead of dividing correlated/systematic error by frame count.
No extrapolated missing measurement is emitted.

Radial velocity uses weighted least squares on >=3 samples spanning>=.4s with a
stationary-verified camera; residual RMS>.1m rejects motion. Its slope-error proxy is
not empirically calibrated. Track identity errors can invalidate it. TTC=r/(-v) is
null unless same-ray and constant-velocity evidence is explicit and the two-proxy-SD
velocity interval is fully closing. Fusion does not assert those TTC assumptions.
Existing Cartesian tracker velocity is additionally withheld until temporal radial
support exists. Ground plane/cane/world transforms are never inferred. No participant
or physical hazard performance is assessed by these analytic checks.

Geometry/API references: [OpenCV calib3d](https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html)
and [official calibration tutorial](https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html).
These support the pinhole/distortion/fitting implementation, not EchoTouch hardware accuracy.
