# Phase 6 — live Astra RGB on the connected edge board

Session: November 27, 2026 America/Chicago; some artifacts have November 28 UTC
timestamps. This extends the existing application. It does not establish reliable
navigation, working depth, physical haptics or a human-subject result.

## Baseline and target evidence

The starting worktree at `4a7ebd2` was clean. The locked local baseline was269
passing tests. The original connected-board checkout independently passed267,
with two optional asset skips. Its checkout at `bc6e599` was preserved; source
snapshots were deployed under separate task-owned temporary directories via ADB.

The user identifies the connected target as VENTUNO Q. Read-only discovery measured
Ubuntu24.04.4, aarch64, Python3.12.3, kernel6.8.0-1078-qcom, eight CPUs and
15,651,824KiB reported total RAM. Device-tree model text is **Qualcomm Technologies,
Inc. Monaco Monza addons**; this is not represented as an exact Arduino SKU string.
The existing board environment supplied OpenCV4.14.0, NumPy2.5.4 and ONNX Runtime
1.31.1. The Mac locked environment and board's pre-existing environment are recorded
separately; the board environment was not silently relocked or upgraded.

The actual Astra RGB interface is2bc5:0501 and index0 at the provisioned by-id path.
The2bc5:0403 depth interface was enumerated, not opened by Phase6. No DepthAI adapter
was used. See [environment](evidence/environment.json) and [bring-up commands](BRINGUP.md).

## Changes mapped to the existing architecture

| Existing boundary | Implementation and behavior |
|---|---|
| Sample / Observation | Existing immutable samples retained; reject empty RGB; add explicit live/recorded input kind. No dummy depth arrays. |
| Astra UVC | Strict Linux by-id, character-device, sysfs VID/PID and video-index verification; no alternate camera. Validate RGB uint8 H×W×3, negotiated dimensions, monotonic host receive time and FOURCC drift. |
| OpenCV lifecycle | Disposable worker isolates blocking opens/reads. Parent deadlines terminate/kill only its owned worker. Defaults4s open/1s read; this does not rely on unsupported V4L2 timeout properties. |
| Pixel transport | One acknowledged shared-memory RGB slot. Worker converts BGR into it; parent makes one owned read-only copy, then ACKs. Held frames cannot change when the worker advances. |
| LatestObservations | Reused bounded queue, default capacity2. Overflow drops oldest; consumer coalesces to newest. Counters distinguish coalescing and total application drops. |
| RGBStream | Seven states; total lifetime retry budget5, exponential0.5s backoff capped5s; wrong identity is fatal. Fault clears queue; only a fresh valid frame restores availability. Max age0.25s. |
| Existing run / LivePipeline | Consume managed acquisition directly; no second producer queue. Discard stale post-perception results, reset temporal state and clear stale dashboard. RGB-only sends no UNO arm/pattern commands. |
| Existing recorder/replay | Schema1 retained, compressed/uncompressed lossless NPZ; bounded frames/bytes, original clocks/IDs/epochs/drops, hashes/order checks and explicit recorded_rgb. |
| Existing CLI/dashboard | Probe, preview, record, bounded diagnostics and JSON configuration. Headless mode skips HTTP/image encoding. JSONL contains telemetry, not pixels. |

At640×480, one RGB payload is921,600bytes. Pixel storage is bounded by one shared
slot, one in-flight owned copy, a queue of at most the configured capacity and the
consumer's retained input. OpenCV/model allocations are additional and measured,
not included in that storage estimate. Pixel conversion/copy is O(HW); queue
operations are O(capacity), with capacity capped16. Timing windows retain at most
4096 samples and transition history128 entries.

OpenCV property setters are advisory: device, driver and backend determine effective
behavior. Therefore requested/negotiated/measured FPS are separate fields. The
[official OpenCV video-I/O reference](https://docs.opencv.org/4.13.0/d4/d15/group__videoio__flags__base.html)
also limits its built-in open/read timeout properties to FFmpeg/GStreamer; process
isolation provides the V4L2 deadline here.

## Actual measurements, including unsuccessful approaches

These are engineering smoke/diagnostic runs on one board/camera, without independent
hazard labels. They are not replicated participant trials or accuracy experiments.

| Run | Observed result | Interpretation |
|---|---|---|
| Initial bulk-pipe transport, one driver buffer,180.21s |3430 frames,19.19 capture FPS,10.91% parent CPU; no capture failures | Acquisition worked but missed the intended delivery rate. Preserved, not discarded. |
| Shared-memory transport, one buffer,15.18s |253 frames,19.22 capture FPS,1.92% parent CPU | Lower observed parent overhead in a shorter run; FPS shortfall remained. These durations are not a matched CPU benchmark. |
| Direct CVSession driver-buffer experiment |90 frames in4.6877s with1 buffer;2.9880s with2;2.9944s with4 | About19.2 versus30.1 FPS. One short run per condition, fixed order, five warm-up frames. Supports requesting2, not a generalized statistical claim. |
| Final code with user-confirmed physical removal,180.14s |4916 frames,27.60 wall-span capture FPS; post-recovery window30.05 FPS | Includes real interruption and backoff; does not represent uninterrupted throughput. |
| Actual live CPU perception,20.14s |213 processed frames,159 estimated detections,10.57 pipeline FPS;545 captured,331 application drops | Capture30.06 FPS; bounded latest-frame processing handles slower inference. Detection counts are not accuracy. |
| Explicit recording,10.18s |45 frames saved,18,358,699 persistent bytes; frame-limit refusal then acquisition continued |242 captured,228 consumed,14 application drops. Images remain private. |
| Actual recorded RGB through existing runtime |45 frames,37 estimated detections, no runtime errors | Every saved frame consumed; input_kind recorded_rgb; original timing/order/hash checks passed. |

Live and replay inference briefly overlapped during their smoke checks, so their
throughput is descriptive integration evidence, not an isolated model benchmark.
YOLOX Nano is3,659,407bytes, SHA-256
`c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d`,
ONNX Runtime CPUExecutionProvider, one thread. No Qualcomm acceleration or training
is claimed. All213 live and45 replay trace rows were checked for no depth,
distance abstention, unavailable guidance, no spatial objects and no physical output.

See [raw aggregate summaries](evidence/), including the adverse first run and
[replay integrity checks](evidence/replay-verification.json). Pixels, recording
indices and detection traces are private; aggregate evidence contains no footage.

## Physical disconnect and recovery

The first dedicated cable-test window observed no removal; it establishes no cable
behavior. Its temporary verification wrapper also failed to save an absent parent
output directory; the checked-in helper now creates its output directory first.
It is not represented as a successful test of that helper.

During the next180s diagnostic, the user confirmed physically unplugging and
reconnecting only Astra. Evidence shows read failure, missing stable by-id path on
four opens, availability false, bounded backoff, and fresh STREAMING with a new
epoch. There were five capture failures/attempts and one recovery. Fault-to-first
fresh frame was14.5244s, including the physical unplug interval. Queue high-water1,
no application drops, no invalid/duplicate/stale packets, and no depth/physical output.
The recovered stream continued until the bounded run ended.

This verifies physical acquisition degradation/recovery. Dashboard stale-clearing
and no-actuation behavior are covered by injected integration tests; a dashboard
was not visually observed during this cable test. The reusable helper in
`scripts/verify_phase6_recovery.py` was not itself used for the successful removal.

## Verification and acceptance

| Gate | Status | Evidence and scope |
|---|---|---|
| Existing suite remains passing | **PASS** | Local295 passed,2 real-device skips. Board293 passed,4 explicit hardware/optional-TUM skips. Baselines269 local and267+2 board were independently rerun. |
| Real Astra RGB probe on target | **PASS** | Strict identity,640×480 RGB8/V4L2, first real probe and final2 opt-in device tests passed. |
| Sustained run and memory assessment | **PASS, finite run** |5353 frames/180.12s;30.052 streaming FPS, no failures/drops. Worker RSS constant after10 samples; parent/worker unchanged over final30 samples. Full series below; no indefinite-stability claim. |
| Camera disconnection causes safe degradation | **PASS, scoped** | User-confirmed physical removal, unavailable/missing-path diagnostics and fresh recovery. No dashboard visual validation during removal. |
| Recording ordering/timing reproduced | **PASS** |45 hash-checked samples and exact source timestamps/IDs/drop metadata, consumed by existing runtime. |
| RGB-only status propagated | **PASS** |213 real live +45 recorded trace rows, and injected malformed/missing-depth tests. |
| Physical haptic output disabled | **PASS for software inhibition** | Physical mode rejected; RGB-only never arms/patterns UNO. No physical driver/MCU qualification implied. |
| Wrong/absent device and bad frames | **PASS, injected** | Strict path, identity failure, open failure, invalid RGB, duplicates, stale/regressing timestamps, pixel-format changes. |
| Overflow/slow consumer/cancellation | **PASS, injected + live backpressure** | Default bounded capacity2, explicit drops; owned worker timeout/cleanup and retained-frame ownership checks. |
| Real-device tests | **PASS** |2 passed on connected board in4.48s; default suite skips them explicitly. |
| Historical replay | **PASS** |1170 historical comparison runs matched;936 event rows reproduced; Phase0 cases/replay also verified. No historical results overwritten. |
| Lint/format/dashboard JS | **PASS** | Ruff check/format, JS syntax after substituting the actual payload placeholder; shared runtime/dashboard integration tests. |
| Actual registered depth and RGB-D | **NOT TESTED in Phase6** | Prior OpenNI USB timeouts remain unresolved; no scale/alignment fabrication. |
| Physical MCU/motors/BLE/electrical cutoff | **NOT TESTED** | No firmware flashing, wiring change or actuation. |
| Accelerator/power/thermal/endurance/participants | **NOT TESTED** | Board execution alone does not validate these. |

One initial full-board test failed because the ZIP snapshot lacked Git history
required by the historical provenance test. Attaching a shared read-only history
clone to the temporary snapshot resolved it; final293 tests passed. The original
checkout was not modified. A local direct `pytest` console invocation also failed
repository-root imports; the documented `python -m pytest` invocation passed.

## Reproducibility and remaining work

The [source manifest](evidence/source_manifest.json) hashes actual runtime files,
configuration, lock and adapter sources. The final aggregate source digest is
`48ae7c694f55cc7978bd65df0df1fdb6513a50770e08720cb985a2ae8bf5525e`, identical
for local final production sources and the final37-frame real live check. Earlier
213-frame inference/45-frame replay used digest
`01e4271d3b5761a8418e330f91ac8d8f7000c5c0e746ce307554fd2645f09375`, retained
in [their manifest](evidence/source_manifest_v3.json). The only subsequent runtime
change makes the pre-perception age gate honor the configured managed-stream age
consistently; default0.25s and capture implementation were unchanged. A regression
test covers an explicit0.5s policy, and final local/board suites were rerun. Archive
hashes for earlier source versions are in [deployment snapshots](evidence/deployment_snapshots.json).
Test assertion improvements, the age-policy fix and documentation followed the
third archive; final file hashes, not that earlier archive hash, identify final code.

Follow [BRINGUP.md](BRINGUP.md) for exact commands, privacy limits, configuration and
hardware checklist. Next physical work remains depth transport/registration and
separately verified electronics/MCU cutoff, then calibrated end-to-end evaluation.
Live RGB software readiness is not full wearable or publication readiness.

## Uninterrupted capture and memory addendum

The final180.1234s diagnostic captured and consumed5353 real640×480 RGB frames.
Streaming FPS was30.0521; total-session throughput including startup was29.7185
FPS. There were zero capture failures, reconnects, invalid/duplicate/stale packets
or application drops, and queue high-water was1 of2. The parent used2.8413% of
one CPU over the measured session. Median read-call wall time was31.11ms; median
host-to-queue age was0.939ms. Neither is exposure-to-host or motor latency.

Across the176 telemetry samples, discarding the first10 for the reported warm-up
view, parent current RSS increased from37,699,584 to38,211,584bytes as bounded
telemetry filled. Worker RSS was50,315,264bytes throughout that view. Both were
constant over the final30 samples (zero byte delta). This meets the finite-run
plateau check; it does **not** show zero allocation growth from startup or establish
long-duration leak freedom. Default board tests briefly overlapped the beginning
of this run; no competing real-camera consumer ran.

![Actual uninterrupted board RGB rate and current memory](evidence/clean-analysis/capture.png)

[Raw JSONL](evidence/clean/diagnostics.jsonl), [summary](evidence/clean/summary.json),
[CSV](evidence/clean-analysis/telemetry.csv) and [analysis](evidence/clean-analysis/analysis.json)
are image-free. Recreate using `analyze_diagnostics.py` and a new output directory.
The final short live check processed37 frames, no errors/depth, with physical output
disabled; its shorter startup-dominated throughput is7.20 FPS, not an improvement
claim. [Cleanup](evidence/cleanup.json) checks no remaining UVC workers and an
unchanged original board checkout.
