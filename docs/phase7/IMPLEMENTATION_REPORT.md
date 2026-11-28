# Phase 7 — live RGB perception, tracking and fault containment

Work session November 27–28, 2026 (America/Chicago). Start: clean worktree at
`7c6a9fe`. The locked local baseline independently passed 295 tests with two
hardware skips. This phase extends the existing application; it does not validate
metric navigation, physical haptics or participant benefit.

## Implementation

| Boundary | What changed |
|---|---|
| Existing YOLOX adapter | Reused preprocessing/decoding/NMS. Added installed/selected provider reporting, explicit fallback permission, bounded model size, load timing and output dtype validation. Default remains CPU, one thread. |
| Inference backend | Protocol + versioned model configuration; persistent process/session with discarded warmup. One request in flight, bounded shared pixel slot and small control messages. A deadline/error kills only the owned worker; no unbounded restart loop. |
| Mock and replay | Injectable workers for deterministic fault tests; recorded detector outputs require matching frame ID, dimensions and pixel SHA-256. Replay is explicitly tagged and never ground truth. |
| Existing Tracker | Reused unchanged through BoxObservation with position/depth unavailable. It retains image-space states while emitting no metric Track objects. Metric tracking, scene memory and A/B/C scheduling are preserved. |
| RGB scene adapter | New additive `echotouch.rgb.v1` diagnostic observation with IDs, boxes, confidence, age/lifetime, misses, bounded trajectories, entry/exit/reappearance, association and stability heuristics. |
| Motion diagnostics | Separate background image-flow translation estimate with support/residual/quality and explicit abstention. Relative image motion and log-area change remain uncalibrated. |
| Existing LivePipeline/run | Add typed RGB observations without changing legacy spatial keys. Inference and RGB-analysis faults produce unavailable perception while acquisition continues. Final summary/CLI distinguishes failed inference from successful capture. |
| Existing dashboard | Optional IDs/raw scores/motion overlay and perception panel with model/provider, timings, age and uncertainty. Headless mode retains no encoded images. |

The inference shared buffer is bounded at 4096×2160×3 bytes, with only input pages
used; Linux uses an anonymous memfd opened by the owned child. The macOS test path
uses an owner-only temporary mapped file, deleted on normal cleanup. No RGB is sent
through the control pipe, avoiding a large blocking send before a worker deadline.
No model or pixel arrays are stored in diagnostic JSON. Abrupt host termination
can bypass temporary-file cleanup on macOS; this is not a secure-erasure guarantee.

The capture queue remains the Phase 6 latest-frame queue (default two). Inference
has one synchronous request in flight, no additional backlog, and a default 200 ms
response deadline. The independent default source-age limit remains 250 ms. Worker
load/warmup has a separate bounded 15 s initialization budget. Model initialization
failure stops before camera acquisition; runtime failure leaves capture active and
requires an explicit new run for model recovery.

## Tracking and motion definitions

The existing conservative class/IoU association uses overlap ≥0.3 and top-two
margin ≥0.1. Competing detections do not inherit one identity. RGB diagnostics
retain at most 128 states, 32 trajectory points per state and unmatched identities
for at most 0.6 s. Unseen boxes are marked invisible, never extrapolated into hazards.
IDs are local to a scene epoch; the surrounding camera diagnostics expose epoch.

For inherited matches, association uncertainty is the maximum of `1 − best IoU`
and `1 − min(1, IoU margin / 0.1)`. New/ambiguous matches get uncertainty 1. This is
a heuristic, not a calibrated error probability. Stability is hits divided by hits
plus accumulated misses. Diagnostic confirmation requires three hits, ≥0.1 s
lifetime, current raw confidence ≥0.5, visibility and uncertainty <0.7. Confirmation
does not mean hazard confirmation or correct identity/classification.

Image motion uses at most 100 Shi–Tomasi features on grayscale images up to 160 px
wide, excluding prior detected-object regions. Lucas–Kanade flow requires at least
12 forward/backward-supported features (return error <1 scaled pixel). Median
translation is accepted only with ≥70% residual support within 2 original pixels
and median residual ≤2 px. Gaps >0.5 s, insufficient texture/support, ambiguous
motion and translation >10% of image width abstain. The quality score is support
fraction times `min(1, supported features / 40)`; it is uncalibrated.

For consecutive visible, unambiguous tracks with supported translation,
relative image velocity is `(current center − previous center − image shift) / dt`
in px/s. Expansion is `log(current box area / previous box area) / dt`. Neither is
metric approach velocity or TTC. Translation alone cannot resolve rotation, zoom,
parallax or foreground-dominated flow; positive support does not establish true
camera ego-motion. Distance, metric velocity and TTC remain null in every RGB track.

[Dataclasses](../../src/echotouch/vision/rgb_scene.py) define the strongly typed
output; [JSON Schema](observation.schema.json) documents version 1. Historical
spatial/replay schemas were not migrated: `perception` is an additive diagnostic
field. Source and inference timestamps retain explicit clock/source meanings.
Recorded timestamps are not subtracted from current host time to invent latency.

## Actual board and model measurements

The user-identified VENTUNO Q reports Ubuntu 24.04.4 ARM64, Python 3.12.3,
kernel 6.8.0-1078-qcom, ONNX Runtime 1.31.1. The literal Qualcomm device-tree
identification is preserved in Phase 6; it is not interpreted as a new SKU string.
Installed ORT providers are **AzureExecutionProvider and CPUExecutionProvider**.
QNN is absent; an explicit QNN request failed before camera startup with no CPU
fallback. No NPU, GPU or accelerator execution is claimed.

The two official FP32 YOLOX release models were measured on exactly the same 45
private Astra recording frames. Per-case frame IDs/hashes match in identical order.
Each case has one session and discarded warmup; fixed case order, one run per case,
no randomized repetitions. The 45 frames are correlated, not 45 independent trials.

| Model / threads | Model bytes | Inference P50 / P99 (ms) | Worker peak RSS (bytes) |
|---|---:|---:|---:|
| Nano / 1 |3,659,407|65.68 / 68.35|113,790,976|
| Nano / 2 |3,659,407|38.84 / 49.92|113,979,392|
| Tiny / 1 |20,219,662|239.05 / 245.07|146,202,624|
| Tiny / 2 |20,219,662|133.37 / 140.97|144,556,032|

Nano load/warmup was approximately 43–45 / 108–116 ms; Tiny load/warmup was
approximately 81 / 229–291 ms. Worker startup additionally includes process/import
costs, reported separately. These results motivate the explicit two-thread Nano
profile; one-thread Nano remains the reference. No accuracy ranking or general
best-model claim follows. Both candidates use COCO80 and lack assured hazard
coverage. Weight-specific terms and quantization remain open; see [MODELS.md](MODELS.md).

![Actual paired CPU latency, not accuracy](evidence/figures/model_latency.png)

## Sustained real-camera run

The actual 180.149 s two-thread Nano run captured 5,353 RGB frames at 30.052 capture
FPS and exported **2,199 perception observations (12.207/s)**. There were no camera
failures, invalid/duplicate/stale packets, inference failures or post-processing
source-age refusals. Application drops were 3,152 (58.88%), queue high-water two;
two frames remained queued at shutdown. Hardware-level drops/duplicates and exposure
latency are unknown. Dropping older frames is intentional bounded backpressure.

| Stage | P50 | P90 | P95 | P99 |
|---|---:|---:|---:|---:|
| Preprocessing (ms) |4.44|7.00|7.69|9.23|
| Inference (ms) |39.16|41.94|46.01|50.25|
| Decode/NMS (ms) |3.36|3.60|3.75|4.57|
| RGB tracking (ms) |0.170|0.329|0.367|0.443|
| Image motion (ms) |8.17|9.88|10.26|11.70|
| Receive-to-observation age (ms) |77.81|95.66|101.05|114.81|

Maximum exported receive-to-observation age was 127.94 ms. This includes host queue
age through observation computation, not hardware exposure or physical motor onset.
Stage scopes are nested; do not sum detector totals, worker roundtrip and inference.
Percentiles are empirical/interpolated within this one run, not reliability bounds.
The complete loop includes diagnostics/JSON/queue overhead; inference FPS is not
system throughput. No comparison to Phase 6 live throughput establishes a speedup,
because this run adds tracking/motion and uses a different observed scene.

Parent CPU utilization was 65.08% of one CPU. The last diagnostic observed 241.59
cumulative inference-worker CPU seconds, including initialization; raw worker CPU
counters are exported separately rather than reported as parent utilization.
After the first ten telemetry samples, parent current RSS ranged 66,744,320–68,911,104
bytes; its final 30-sample delta was +131,072 bytes. Capture worker RSS stayed at
50,343,936 bytes. Inference worker RSS ranged 116,322,304–116,469,760 bytes and was
constant over the final 30 samples. Parent RSS did not become perfectly flat;
this finite test does not prove leak freedom or long-duration stability.

Maximum reported thermal-zone values across samples ranged 29.92–33.60 °C. Raw
zone types/readings are retained. Sensor calibration, wearable skin temperature,
throttling thresholds, power and cooling adequacy were not established.

![Actual finite-run memory and thermal telemetry](evidence/live-analysis/live_telemetry.png)

## Tracking evidence and unsuccessful outcomes

The 45-frame actual recording produced 37 estimated detections under one retained
image-space ID, including five reappearance events, one confirmed observation and
four relative-motion observations. Recorded-output replay reproduced these aggregate
counts with exact input ID/shape/hash alignment. This shows functionality, not IDF1,
ID-switch accuracy or correct person/object labels: no independent IDs/boxes exist.

The sustained live run produced 337 detections across 45 local IDs, 39 repeatedly
visible IDs, 220 reappearance events and **zero confirmed observations**. At most
29 visible observations shared one ID; only four relative-motion observations were
supported. Sparse/intermittent detections and conservative confirmation limited
useful output. No thresholds were relaxed to manufacture confirmation. More
representative recordings with independent identity/motion labels are required.

One-thread Tiny exceeded the default 200 ms live deadline, consistent with its
239 ms paired median. Its worker was terminated and capture continued. The final
six-second negative run exported 108 unavailable perception rows from 119 valid
camera frames, with no spatial objects or physical output. This revealed a reporting
defect: capture success previously caused CLI exit zero despite no usable inference.
The fix adds explicit final perception status/success and nonzero exit on failure.
The repeated Tiny test exited 2. Both earlier and corrected outcomes are retained.

An unavailable QNN selection exited nonzero before acquisition. Mock provider
initialization failure/fallback and corrupt-checksum tests passed; fallback success
is tested with injected providers, not a real Qualcomm accelerator.

The actual Nano model also processed 27 deterministic transformed recorded frames:
blank, dark, glare, horizontal blur, large pan, partial occlusion, duplicated view,
empty view and rapid return. All retained explicit RGB-only gates; unsupported flow
abstained. Several transforms yielded no detections. These are transformed-recording
smokes, not real lighting/occlusion accuracy experiments or natural-condition trials.

## Acceptance and regression report

| Gate | Status | Evidence / limits |
|---|---|---|
| Real RGB reaches real inference | **PASS** | Actual board Nano/Tiny paired cases, 180 s Nano live run, 105-frame interim smoke and final persistent-release smoke. |
| Structured observations reach existing interfaces | **PASS** | Additive RGB v1 in LivePipeline/run/dashboard; metric scene remains empty; every checked row abstains. |
| Tracking functions on actual recordings | **PASS, functionality** | One retained ID over 37 visible recorded detections; no independent identity accuracy. Live confirmation was zero. |
| Edge-case tests | **PASS, scoped** | Blank/dark/glare/blur/pan/empty, ambiguity/reappearance, errors/deadlines, corruption/provider, memory-pressure injection, replay mismatch and gates. |
| Board performance measured | **PASS** | Paired 45-frame cases, actual 180 s telemetry, per-stage P50/P90/P95/P99, CPU/RSS/thermal data. |
| No fabricated metric distance | **PASS** | Null distance/metric velocity/TTC; no RGB-derived metric Tracks, regions or hazards. |
| Physical hazard output remains gated | **PASS for software** | Physical mode still rejected; RGB-only does not arm/send UNO patterns. No motor qualification implied. |
| Phase 6 preserved | **PASS** | Its tests remain; strict real-camera identity/stream tests both passed in 4.33 s; acquisition code unchanged apart from additive peak-RSS reporting. |
| Actual inference worker death | **PASS** | Separate opted-in board test passed in 2.95 s: kill owned inference worker, camera advances and remains available, perception degrades. |
| Local full suite | **PASS** |315 passed, 3 explicit real-device skips; 295-pass baseline measured independently. |
| Board full suite | **PASS** |313 passed, 5 skips (3 hardware + 2 optional TUM asset tests). Hardware tests executed separately. |
| Historical results | **PASS** |Phase 0 replay and all 1,170 historical comparison runs / 936 event rows reproduce. Original artifacts unchanged. |
| Optional dashboard | **PASS, software checks** |Shared HTTP/integration tests and JavaScript syntax passed; figures inspected. Real live overlay was not visually validated during the headless board run. |
| QNN/NPU/quantized inference | **NOT TESTED / unavailable** |No QNN provider, no quantized weights/calibration/accuracy validation; no accelerator fallback presented as NPU. |
| Real-system OOM / endurance | **NOT TESTED** |MemoryError injection and actual worker death are not whole-device OOM or hours-long qualification. |
| Depth, physical haptics, participant benefit | **NOT TESTED in Phase 7** |No metric-depth, MCU/electrical/BLE, user-study or navigation-safety qualification. |

During development, named POSIX shared-memory creation was refused by the Mac
sandbox. It was replaced with the bounded memfd/temporary-map transport and the
hang tests passed. One hardware-test invocation correctly skipped without its
opt-in flag; the explicit retry actually passed. These are not hardware successes
inferred from skipped tests.

## Reproducibility and next gates

See [REPRODUCE.md](REPRODUCE.md), versioned configs, [evidence index](evidence/README.md)
and [machine-readable acceptance](evidence/acceptance.json). Private RGB, detailed
traces and models remain outside Git. Published plots use real aggregate telemetry;
the overlay illustration below is explicitly synthetic.

![Synthetic display fixture, not a camera result](evidence/figures/synthetic_overlay.png)

The measured long run has source digest
`ee0e0a0d2d81884b53cc724026860f9908940bb450fc15069982153f29ddcde4`.
Afterward, the summary/CLI failure-status correction and analysis tools were added;
healthy RGB perception, motion, tracking, model and capture algorithms were unchanged. The interim
105-frame positive real-camera smoke used digest
`3085ad0a2a350867c182ccb1b1d27a2437b5f05f0f51e3bb3c7b7ffbe26942da`,
before the final legacy-preview compatibility fix. The final runtime digest is
`1700924dce208376367d07ae6bab400663e20681ada5e7c0c9f1c8e523649346`,
verified again in the persistent release. Measured, interim and final manifests are published;
no claim that all runs used one source version is made. Original board checkout
remains clean, and no owned camera/inference process remained after shutdown.

Next: independently annotated recorded sessions for detection/identity/motion
quality; characterize foreground/parallax failures; test default-budget robustness
on more scenes; validate real depth/registration and separate electronics safety
before any physical guidance. This is a measured RGB diagnostic engine, not a
qualified navigation system or a completed scientific efficacy evaluation.

## Final compatibility review and persistent release

Final review found that the new inference-status gate would also suppress the
legacy registered-depth preview when detection was intentionally disabled. A
minimal condition fix restores that existing path; an added synthetic registration
regression test verifies depth regions without a detector. RGB-only behavior and
the measured algorithms are unchanged. Final suite counts include this test.

The tested source is also installed in an isolated persistent board directory;
[persistent_release.json](evidence/persistent_release.json) identifies its exact
path/hash, environment and real RGB smoke result. It reuses the existing board
environment explicitly and contains a private copy of the pinned Nano model.
The original checkout is untouched, and boot startup/physical output are disabled.

Failure rows also omit old inference stage timings instead of reusing a previous
successful result. A regression assertion covers that reporting correction. The
final persistent release processed81 actual RGB frames with perception_success
true and physical output false; its runtime manifest matches the final local one.
