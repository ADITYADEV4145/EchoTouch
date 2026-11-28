# Model selection, acquisition and provider limits

Both tested models are official YOLOX0.1.1rc0 release ONNX assets. The existing
416×416 detector code already implements their shared raw[1,3549,85] contract.
It is retained, with stricter output dtype and explicit provider validation.
This is a bounded YOLOX backend, not a general adapter for arbitrary ONNX detectors.

| Candidate | Bytes | SHA-256 | Observed contract |
|---|---:|---|---|
| YOLOX Nano |3,659,407|`c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d`|FP32 RGB→BGR,0–255 CHW,416, raw85 columns|
| YOLOX Tiny |20,219,662|`427cc366d34e27ff7a03e2899b5e3671425c262ea2291f88bb942bc1cc70b0f7`|Same validated tensor contract; larger CPU/memory cost|

These hashes were computed locally from downloaded bytes, not verified publisher
signatures. The [official release](https://github.com/Megvii-BaseDetection/YOLOX/releases/tag/0.1.1rc0)
links both assets; the [release API](https://api.github.com/repos/Megvii-BaseDetection/YOLOX/releases/tags/0.1.1rc0)
reports sizes and no asset digest. Do not silently replace the pinned model if the
upstream URL changes. Files remain in ignored data/, with no model artifacts in Git.

```sh
uv run --frozen --all-extras python -m phase3.acquire yolox_nano.onnx
uv run --frozen --all-extras python -m phase3.acquire yolox_tiny.onnx --directory data/phase7
```

Acquisition writes a sidecar containing source, size and hash. Existing files are
not overwritten. Configuration pins are in configs/phase7. The backend checks the
hash before session construction and rejects models larger than64MiB.

YOLOX repository code is [Apache-2.0](https://github.com/Megvii-BaseDetection/YOLOX/blob/main/LICENSE).
Separate checkpoint-specific terms and a publisher integrity signature were not
established; do not assume code licensing alone settles weight redistribution or
product deployment. Weight files are not redistributed here. The COCO80 label
vocabulary is reused; no reliable coverage is established for steps, holes, glass,
wires, drop-offs or unfamiliar obstacles. Raw scores are not calibrated hazard
probabilities, and predictions are never ground-truth labels.

## Preprocessing and postprocessing

The existing adapter receives RGB uint8, converts to BGR, bilinearly resizes with
preserved aspect ratio and top-left padding114, then forms contiguous float32
[1,3,416,416] values0–255. No unsupported1/255 normalization is introduced. Decode
uses strides8/16/32, objectness×class, confidence0.3 and class-agnostic NMS0.45.
Boxes are mapped back to original pixels and clipped. Ties are resolved by original
candidate index. Reject malformed tensors, NaN/Inf, invalid score ranges, unsafe
box exponents,>1000 candidates or>128 final detections. Empty output is valid.

## Runtime and fallback

The connected target reports ONNX Runtime1.31.1 with **AzureExecutionProvider and
CPUExecutionProvider only**. No QNN provider is installed. Azure presence is not
NPU evidence. CPUExecutionProvider is explicitly selected in measured runs.
The [official ORT provider reference](https://onnxruntime.ai/docs/execution-providers/)
explains node/subgraph assignment: even a named accelerator session is not proof
that all nodes execute on that accelerator. Accordingly acceleration_verified
remains false; no NPU deployment is claimed.

Unavailable provider selection fails explicitly by default. Only
`--allow-cpu-fallback` permits a reported CPU retry after provider absence or
initialization failure. Provider selection, installed/active lists and fallback
reason are exported. No automatic model or runtime substitution occurs. A runtime
inference error fails that worker/session; it does not silently retry on CPU.

Nano with one thread remains the reference/default. The explicit two-thread Nano
profile is the measured optimization candidate. Tiny and both thread counts were
measured on the same45 private Astra frames. Fixed case order and one run per case
support engineering diagnosis, not statistical superiority or accuracy conclusions.

## Quantization and unresolved deployment work

Both measured assets are FP32. No quantized model was generated, calibrated or
benchmarked. The locked environment does not contain ONNX graph tooling; installing
extra tools alone would not establish INT8 operator compatibility, independent
calibration data or acceptable detection accuracy. Quantization, alternate input
sizes and Qualcomm acceleration remain **NOT TESTED**. No extrapolated speedups,
model accuracy, energy or battery-life estimates are reported.
