# Phase 2B increment 1: registered geometry and conservative tracking

This is a completed **post-detection increment**, not completion of Phase 2B.
There is no trained detector or segmentation implementation in this increment.
Provided detections are an explicit input boundary; tests use hand-defined fixture
boxes, never describe those boxes as neural-model predictions or human annotations.

## Acceptance and interface

- `CameraModel`: image size, fx/fy/cx/cy and calibration provenance identifier.
  Registered axial z-depth in meters is required; radial-range images, raw distorted
  depth or another camera's intrinsic matrix are not interchangeable.
- `Detection`: half-open box edges in original image coordinates, category and raw
  detector score. A later detector must undo its own resize/padding and preserve
  label/weight/preprocessing provenance. Bounds/resolution/time must validate.
- `estimate_box`: center 60% ROI, >=6 eligible pixels, >=50% coverage, median depth.
  Depth must be positive finite with confidence >=0.5. Spread p90−p10 above
  max(0.25 m, 35% of median) is ambiguous and produces no metric position.
- Position x/y/z is pinhole projection through the box center; scalar range-spread
  proxy is max(0.03 m, 1.4826 MAD, half percentile spread). Depth uncertainty is
  projected into x/z distance conservatively but excludes intrinsic/box calibration
  errors and stereo bias. These summaries are **not calibrated covariance**.
- `Tracker`: category-gated deterministic IoU association (>=0.3, ambiguity margin
  >=0.1). Competing detections never share an inherited ID. Maximum 128 states by
  default; >capacity input raises explicitly. Keep absent identities <=0.6 s for
  association, but output only currently measured positions. Greedy IoU can switch
  identities at crossings and is not a validated mobility tracker.
- Motion defaults to unknown. Velocity/TTC require independently verified camera
  stationarity, successive observations <=0.25 s apart, depth proxy <=0.15 m,
  speed <=10 m/s and two consecutive velocity estimates within 0.5 m/s. Unknown
  motion, missing measurements, ambiguous identity or source failure reset that
  evidence. Thresholds are engineering assumptions awaiting validation.
- `PerceptionPipeline.process` emits `PerceptionResult` with observations, Snapshot
  and measured post-detection processing time. Snapshot integrates with unchanged
  A/B/C risk interfaces. Unknown camera motion sets camera_motion context and disables
  TTC. This flag is conservative inhibition, not an ego-motion estimator or Phase 2C.
- Source health defaults to unverified; >=50% frame depth coverage cannot establish
  recovery by itself. Explicit true is only accepted with adequate coverage. Failure
  clears output tracks and motion history. Healthy empty scenes are possible.

Acceptance tests cover outliers, occlusion/mixed depth, missing measurements, small
ROIs, confidence, projection, calibration mismatch, identity gaps/ambiguity, stationary
motion, unverified camera motion, overload, timestamp reset, source failure and
synthetic NPZ replay into all three schedulers. This tests mathematical/software
behavior; it does not evaluate detection, ID accuracy or real depth calibration.

## Detector candidates checked against primary sources

Checked 2026-11-03 using TinyFish search and primary-page fetches. Published numbers
below belong to the model authors; none is an EchoTouch measurement.

| Candidate | Official documented specification | Decision |
|---|---|---|
| YOLOX-Nano | 416×416, 0.91M parameters, 1.08 GFLOPs, COCO val mAP 25.8 | First lightweight ONNX candidate for a later increment |
| YOLOX-Tiny | 416×416, 5.06M parameters, 6.45 GFLOPs, COCO val mAP 32.8 | Paired accuracy/latency candidate, not assumed to fit target deadlines |
| LR-ASPP MobileNetV3-Large | Torchvision pretrained model: 3,221,538 parameters, 2.09 GFLOPs; COCO subset with 20 VOC categories | Object segmentation candidate; its background is not evidence of walkable ground |

Sources: [YOLOX official repository](https://github.com/Megvii-BaseDetection/YOLOX),
[official ONNX release/demo](https://github.com/Megvii-BaseDetection/YOLOX/blob/main/demo/ONNXRuntime/README.md),
[Torchvision LR-ASPP documentation](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.segmentation.lraspp_mobilenet_v3_large.html).
YOLOX repository declares Apache-2.0; archive exact code license and checkpoint terms
when acquiring a specific artifact. Neither weights nor runtimes were downloaded.
No model size on disk, actual output decoding equivalence, CPU inference time, QNN
conversion, accuracy or deployment compatibility was measured. Segmentation weight/
dataset permissions also require artifact-specific review.

Person/bicycle/vehicle categories and any obstacle mapping must be checked against
the selected checkpoint's label map. No closed-set object detector establishes
coverage for curbs, drop-offs, wires, glass, holes or all relevant obstacles. Do not
treat low detector scores as known absence or raw scores as calibrated probabilities.

## Recording and annotation requirements for the next increment

Keep the historical dataset manifest untouched; the Phase 2 supplement is
`configs/phase2_dataset_manifest.json`. No real recording is acquired or evaluated.
Require whole-recording/scene-grouped splits, independent development/calibration/
held-out annotations, timestamp alignment, registered meter depth, per-recording
intrinsics and evidence for any asserted camera motion. Mark visibility/uncertain
intervals separately; adjudicate hazard/relevance/deadline labels without treating
model output as truth. A synthetic NPZ roundtrip is not recorded-world validation.

Before calling 2B complete: execute a pinned pretrained detector on licensed real
RGB-D recordings, verify decode/preprocessing against its reference, evaluate
box/distance/ID errors by recording, calibrate only with appropriate development
labels, compare suitable segmentation labels, and document unsupported conditions.
Moving-cane footage remains unsuitable for object velocity without Phase 2C evidence.

## Complexity and limitations

Per frame: depth ROI work O(sum box areas), frame coverage O(HW), and conservative
association O(DT log T + D²), bounded D/T<=128. Overlapping boxes repeat depth work.
Memory is O(HW + max ROI + T), excluding the eager NPZ loader and supplied image.
Box center depth may belong to background even with a low spread; missing objects,
offscreen hazards and scene-wide free space are not represented. ID/persistence
errors can affect cooldown/history. No labels or truth enter runtime geometry.

No hardware is needed for these software functions. Physical calibration, reliable
camera motion, target inference, radio, actuation and cane mounting remain hardware
dependencies; no additional board or sensor is approved or assumed.

## Executed increment checks

2026-11-03: all **178** tests pass (158 prior plus 20 geometry/tracking cases);
Ruff lint and format checks pass. Seven Phase 0 replay checks, historical manuscript
source verification and the transport demo pass again in fresh local output paths.
No archived result, manuscript table, review extraction or audit evidence changed.

Local post-detection microbenchmark: 320×240 uniform synthetic depth, ten provided
boxes, unknown camera motion, one warmup and 30 calls: median **1.126 ms**, p95
**1.217 ms** on this macOS arm64/Python 3.12 host. Excludes detector, I/O, scheduler,
BLE and motors; not a real-recording or target-device result and not comparable to
the Phase 2A full-sector benchmark's different scope. Raw samples/check logs are
under `results/local/phase2b1/`. Reproduce in a new output path:

```sh
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m pytest -q tests deployment/tests
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase2.benchmark_vision --output results/local/phase2b1-repeat/benchmark.json
```

Phase 2B remains open. Next: a pinned pretrained detector adapter, actual reference
preprocessing/decoding checks, permitted real recordings and recorded-level metrics.
The geometry implementation is functional; its fixture tests do not substitute for
those remaining gates. Later phases 2C–2G have not been marked complete.
