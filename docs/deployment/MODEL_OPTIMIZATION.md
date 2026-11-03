# Model optimization experiment — Phase C protocol

No model was converted, optimized or benchmarked in this phase. Hardware is not
available to this execution session. This document defines paired comparisons;
all numeric results remain unmeasured. See the official runtime/source matrix.

## Candidates and artifacts

Start with one small detector whose classes suit the independently annotated
mobility recordings. Candidate families include MobileNet/SSD-style or small
YOLO-style detectors; family names are not chosen weights or a license approval.
Luxonis v3 includes a detection example, and Edge Impulse documents VENTUNO-specific
NPU deployment. Check model weights/export licenses and model operators before
selection. Do not assume cloud model availability guarantees offline board support.

For each artifact record model identifier/license/weight SHA-256; source framework
and commit; ONNX opset/operator list; input shape/layout/dtype; channel order,
normalization, resize/letterbox/inverse transform; output schema/NMS location;
SDK/converter/runtime/backend/BSP hashes; target architecture and compilation flags;
quantization settings/calibration IDs and converted artifact hash. Target-device
context binaries may depend on SDK, HTP and firmware: do not reuse across versions
without numerical/placement checks. No conversion package enters the research lock.

## Paired arms

| Arm | Purpose | Constraint |
|---|---|---|
| CPU FP32 reference | Numerical and task reference | Same weights, preprocessing, inputs and labels; actual runtime must be installed/identified |
| Supported OAK RVC2 compiled model | Avoid RGB transfer when onboard inference is adequate | Platform-specific conversion/operator/precision checks; cannot assume arbitrary INT8 support |
| Qualcomm supported floating reference, if supported | Separate device/runtime from quantization effects | Mark unsupported rather than substitute CPU silently |
| Qualcomm w8a8 / INT8 candidate | Reduce memory/compute if supported | Representative development-only calibration, correct Q/DQ layout/types, operator and backend checks |
| Optional mixed precision | Recover difficult-class/range performance | Predeclare changed layers; validate extra transfers and CPU partitions |

Quantization-aware training is considered only if post-training quantization fails
held-out accuracy/error criteria and sufficient genuine training labels exist.
No unverified detector output becomes training or calibration correctness truth.
Precision portability between RVC2 and QNN is not assumed. ONNX Runtime's general
QNN documentation is not a Linux wheel support guarantee; follow the board-supported
route and save node/provider profiles. CPU fallback must be counted, visible and
reported, or forbidden when validating an acceleration claim.

## Data and leakage control

Independently annotated, consented/licensed recordings are split by recording,
route/session/person, including lighting, crowd, distance, motion and poor-depth
strata. All frames from a session stay together. Use development data for conversion
calibration/tuning, validation for selection, untouched evaluation for reporting.
Record exact IDs/hashes/preprocessing; do not select favorable frames after profiling.
Synthetic events cannot measure image detector accuracy or conversion parity.

Evaluate box/class accuracy (including missed relevant classes), confidence
calibration, range/motion error where reference exists, and event timing/recall
through **the same frozen scheduler** on each route. Freeze thresholds and label
definitions. Compare output disagreement and difficult strata, not only average mAP.
Quantization scales and confidence calibration are different objects; freeze each
using appropriate development labels. Camera/model shift and missing depth stay
explicitly unknown; no single confidence threshold is asserted safe.

## Measurement protocol

Use fixed image/stream modes, supply, ambient, cooling, CPU governor/thread settings,
SDK versions and workload. Randomize/interleave arm order and repeat runs; retain
recording/run as the experimental unit. Separate cold startup/compilation, warm-up,
steady-state and sustained thermal runs. Synchronize accelerators around inference
timing: launch time is not completion time. State all synchronization overhead.

Record per-frame capture age, preprocess/infer/postprocess/transfer/total milliseconds,
deadline exceedances, dropped/pairing-invalid frames, RSS/device/USB memory, artifact
size, CPU/NPU/GPU utilization if supported, clocks/throttling, ambient/component/case
temperatures, and external input volts/amps/watts. Integrate energy over full
exposure, report J/frame and J/useful event; don't divide only by successful frames.
Vary FPS/resolution and queue/drop policy explicitly. Report failed conversion,
unsupported operators and missing thermal telemetry as outcomes.

Compare paired task errors and latency/energy distributions, including tails. Use
recording/run-level intervals only when replication justifies them; do not call
frames independent subjects. A confidence interval from repeated host timing is
not a general deadline guarantee. There is currently no selected latency/power
target or measured improvement to publish.

## Release gate

Select a route only with a justified task-error margin, measured sustained timing
budget, power/thermal limits and a visible failure policy. A faster detector that
loses important hazards fails the task even if its mean latency improves. A larger
battery does not fix excess case temperature. Keep conversion reproducible on the
documented host (the checked Qualcomm guide does not support an Arm macOS VM).
