# Phase 3 deterministic spatial pipeline

## Inputs, model and reproducibility

This extension retains the existing risk algorithms. A CPU-only YOLOX-Nano adapter
executes official-release ONNX weights on actual RGB images. Model and archive pins,
license scope and source links are in `configs/phase3_assets_v1.json`. Weight-specific
terms and publisher signatures were not independently established; weights and footage
are not redistributed. YOLOX code is Apache-2.0. Official dataset license and format:
[TUM landing page](https://cvg.cit.tum.de/data/datasets/rgbd-dataset),
[format/calibration](https://cvg.cit.tum.de/data/datasets/rgbd-dataset/file_formats),
[download/sequence description](https://cvg.cit.tum.de/data/datasets/rgbd-dataset/download).
The model contract follows the [official ONNX example](https://github.com/Megvii-BaseDetection/YOLOX/blob/main/demo/ONNXRuntime/onnx_inference.py).

RGB preprocessing is BGR conversion, aspect-preserving OpenCV bilinear resize,
top-left letterbox value114, float32 CHW in 0–255. Raw 416×416 output is 3549×85:
grid/strides8,16,32 decode centers and exponential dimensions, multiply objectness
by class probability, then class-agnostic NMS0.45 and score cutoff0.3. Output boxes
are scaled back and clipped. Contract tests check analytical examples and actual
checkpoint execution; full numerical parity with every upstream runtime is unverified.
Runtime selection is explicitly CPUExecutionProvider with one thread. No QNN use,
quantization, retraining or Qualcomm inference compatibility is claimed.

The acquired recording is TUM fr1/xyz, CC BY4.0 unless otherwise stated. Thirty
one-to-one timestamp-associated pairs (<=20ms difference) are selected at stride3.
PNG depth /5000 gives meters; zero is unknown. The input is pre-registered; no second
depth correction or independent undistortion is applied. TUM recommends ROS-default
intrinsics for these registered frames; their approximation is explicitly recorded,
not represented as calibrated metric accuracy. Binary valid-depth masks are quality
proxies, not measured confidence. Whole recordings, not interleaved frames, must
form future train/validation/test groups. This subset is development smoke only.

## Geometry and local scene

Central box depth, median/MAD, mixed-depth rejection and conservative IoU tracking
retain the Phase 2B definitions. Horizontal position is x=(u−cx)z/fx. The scene stores
current tracks, uncertainty proxies, calibration identifier and at most128 identity
histories with16 points each, expiring after2s. Missing tracks are not projected as
current obstacles. Unknown camera motion creates a new coordinate epoch each frame;
historic camera-relative samples never become a world trajectory or occupancy map.
Camera stationarity must be independently verified before motion prediction.

Depth evidence uses calibrated bearings and exactly the risk engine's angular
boundaries −30°,0°,30°, rather than assuming four equal image slices have the same
meaning. Each angular sector has eight forward-depth bins of0.5m. A locally supported
minimum requires three consistent pixels in a3×3 neighborhood and >=50% valid
coverage. Prefixes stop0.3m before the supported surface and at4m. Cells are
`sampled_prefix`, `sampled_surface`, or `unknown`. A prefix describes sampled rays,
not an empty volume, walkable floor or safe path; voids/glass/thin objects can remain
undetected. Cells behind surfaces remain unknown. The fixed margins are engineering
assumptions, not calibrated confidence bounds.

Detector-independent surface candidates supplement object tracks before A/B/C.
Their IDs denote camera-view evidence, not annotated physical actors; unknown-motion
epochs prevent stable world identity claims. Surface and detector evidence may
duplicate an obstacle and influence density/grouping. Vehicle and furniture COCO
classes explicitly map to the existing risk categories; raw labels remain in scenes.

## Events, uncertainty and guidance

Events distinguish observed nearby/persistent obstructions and entries from predicted
approaches/corridor crossings, uncertain apparent range changes, unknown depth and
source failure. Rapid apparent range change is never automatically object velocity.
Prediction requires verified stationarity, sufficient detector/depth quality and
repeated consistent motion. Circle-entry time uses the existing0.6m planar envelope;
crossing a potential corridor has a separate time-to-event field and is not TTC.
These are heuristic scenario hypotheses, not calibrated collision probabilities.

Guidance defaults unavailable unless source health, stationary motion, body alignment
and ground support are independently verified. Conditional suggestions identify only
an observed candidate region; no safe-route/crossing command exists. The actual
recording has none of the necessary body/ground/motion evidence, so all guidance is
unavailable. No IMU, camera-to-cane transform, SLAM, world map, GPS or destination
routing is assumed. Synthetic yaw tests verify inhibition; they do not validate real
cane sweeps, pitch/roll, blur, rolling shutter or camera-motion compensation.

## Scheduling, haptics and explicit preferences

All algorithms receive the identical Snapshot. The real demo uses raw detector
scores and does not apply the synthetic correctness calibrator to real images.
Existing scheduling reasons remain
logged separately from delivery suppression. At most one pattern is selected per
tick, ordered by cue urgency, pattern priority and score. The experimental vocabulary
has five meanings: camera-left obstacle, camera-right obstacle, ahead obstruction,
approaching event and perception unavailable. Motors0/3 represent sides;1+2 represent
ahead; repeated pulses represent approach/unavailability. These are logical display
choices requiring orientation and recognition evaluation, not established intuitive
meanings. Two frontal sectors share one physical pattern.

Higher-priority patterns interrupt lower ones. A common sliding60s pattern budget
includes health notifications; exhaustion is logged. Failure still cancels obstacle
output if the unavailable pattern is budget-muted. An explicit offline failure
callback clears history, marks scheduler source failure, and interrupts stale output.
Image-integrity/model failures abort with FAILED.json and partial trace, not a
success summary. This is not an independent physical stop/watchdog guarantee.

Preferences are explicit, versioned files: intensity0.1–0.8, sensitivity0.8–1.2,
duration scale0.5–1.5, budget1–120 patterns/minute and motion-context intensity.
Sensitivity scales A/B distance threshold and C score thresholds. These changes
are bounded engineering choices, not validated personalized safety calibration.
Rollback means selecting a previous immutable preference file; no silent update or
online learning exists. Offline learned prioritization D is withheld for lack of
independent relevance labels and adequate recording-level training data.

## Experiments and statistical interpretation

`configs/phase3_experiment_v1.json` fixes disjoint development/validation/held-out
seeds3000–3004/3100–3102/3200–3204 over ten existing template families. It replays130
synthetic event sequences across eight algorithms/ablations and three ceilings:
3120 runs. Every8s sequence has the same allowed2/4/8 patterns per condition, including
health. Actual delivered counts are reported and may differ: these are matched
allowed budgets, not exactly matched achieved rates. Arbitration, health cost and
the ceiling can themselves create missed/late events.

The existing five-bin calibrator fits development-only synthetic correctness labels,
with poor_depth and camera_motion excluded from fitting as family-shift probes.
It estimates observation correctness, not relevance/collision. No predictions become
labels. C stage2, raw confidence and motion/confidence/context-term ablations remain.
The context ablation retains the original camera-motion guard; it is not removal of
all context use. Same-scene seeds/templates are not independent real environments.
Paired differences average within families;2000 bootstrap resamples of ten family
means describe template-mixture sensitivity, not population significance or participant
effects. Brier by family is descriptive; frames are not statistical subjects.

Active-interval ID/direction matching and0.8s deadlines retain the historical
definition; early useful warnings can be counted false and missed. Logical cue duty
is explicitly approximate and is not physical motor duty. Identity-aware matching
does not establish users perceive actor identity or distinguish frontal sectors.
Real replay has no independent boxes/IDs/hazard labels: precision, recall, accuracy
and useful-warning latency are unavailable. Recorded smoke, synthetic metrics and
physical tests remain separate. Future annotators must independently label visibility,
uncertainty, relevance/onset/deadlines, adjudicate disagreements, and reserve entire
recordings/scenes for testing before learned ranking or efficacy claims.

## Complexity and deployment scope

Model execution is followed by O(HW + sum box areas) depth work, bounded IoU
association, bounded history,32 view cells and existing risk scheduling. Original
stale-membership logic can remain quadratic; model NMS is bounded at1000 candidates.
Replay stores dashboard rows offline and is not a bounded-memory live service.
Virtual cues use recording timestamps; compute time is not added to virtual warning
latency. Synthetic onset-to-cue latency is an event-time simulation endpoint, not
measured camera-to-actuator delay. Process peak RSS includes the whole Python process.
CPU timings exclude PNG/JPEG/
dashboard IO and physical communication/actuation; the first inference remains in
timing samples. These laptop observations do not establish VENTUNO Q throughput,
memory, power, thermals, battery life or reliable BLE/firmware behavior. Target OS/ABI,
DepthAI acquisition, QNN conversion, physical calibration and upper-cane mounting
remain product-specific verification gates with the original hardware unchanged.
