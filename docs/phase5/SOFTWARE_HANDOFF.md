# Phase 5 software handoff — 2026-11-03

The software path is implemented for recorded RGB-D and explicit live sources,
with physical actuation disabled. This is **not full Phase 5 hardware acceptance**.
The next phase must qualify actual depth acquisition, registration, MCU output,
electrical circuits and watchdogs. No navigation-safety or publication claim follows.

## Completed and measured

| Component | Evidence and status |
|---|---|
| Astra-specific acquisition | Implemented separate exact-name macOS UVC helper and exact-VID/PID OpenNI depth bridge. Injected sensor tests pass; native C++ bridge syntax checked against actual vendor headers. Library link/streaming not verified. |
| RGB | Actual Astra RGB: native shared read captured 79 frames at 1280×720 in a three-second probe; Python adapter captured a frame. FFmpeg configuration-lock failures and later live helper disconnect are retained. Reliable sustained live AI is not established. |
| Depth | Unit conversion, invalid masks, timestamps, sequence gaps, stale rejection, stream loss and manual reconnect epochs tested with injected data. No actual Astra depth frame captured on this Mac. |
| Fusion | Interpretable calibrated forward projection with nearest-depth z-buffer, unknown holes and shape/rigid-transform checks. Fusion requires externally verified calibration AND timing evidence. Tests use synthetic geometry; hardware calibration absent. |
| AI/spatial/schedulers | Existing detector, depth association, tracking, scene reasoning and A/B/C reused. Thirty real TUM RGB-D frames completed with 198 detections and no runtime errors in `results/phase5_offline_v4`. TUM camera geometry is not Astra calibration. |
| UNO Q USB | Exact board identity verified over official ADB workflow. Real Linux Python service received 100 acknowledged commands; median 1.1543 ms, p95 2.5117 ms, p99 4.8280 ms, max 5.0383 ms in `results/phase5_uno_v2`. No GPIO, I²C or motor output. |
| Transport | Session, nonce, version, sequence, duplicate/reordering checks, clock bounds, ACK timeout, source TTL, lease and stop-on-close tested. Production stdio framing tested through an executable shim, not another board. |
| Dashboard | Shared live/replay template; RGB/detection boxes, raw depth and pixel axial depth, scene/uncertainty/events, A/B/C views, virtual motors, USB status, latency and private raw recording controls. Loopback HTTP smoke check passed. No actuation endpoint. |
| Reproduction | Frozen run source ZIP+SHA manifest; append-only raw NPZ/JSONL with per-file checksums; latency CSV and traces; failed runs preserved; measured figure regeneration script. |

## Remaining gates

1. Build/link and stream the legacy OpenNI SDK on an actually supported host. The
   downloaded ARM64 A311D package is not proof of UNO Q Debian 13 ABI compatibility.
2. Independently calibrate the actual camera's RGB/depth intrinsics, distortion,
   extrinsics, units and temporal pairing; current code expects rectified images.
   Device binding currently verifies the product pair, not a unique unit serial.
3. Demonstrate sustained live RGB-D inference, disconnect/reconnect and failure
   behavior. A live RGB+USB attempt produced zero frames after helper EOF; retain
   `results/local/phase5-live-v1` rather than describing it as success.
4. Compile/deploy actual STM32U585 firmware and RouterBridge endpoints, validate
   independent output timeout, pause button and electrical off behavior. Current
   Linux service deliberately offers only virtual motors. The previous native
   wrist controller remains simulation/bench preparation, not flashed firmware.
5. Verify motor/driver count and power/logic/current paths; test one motor first.
   No electrical wiring was changed. Four motors and at least two driver packages
   are visible; four distinct drivers are not established by repeated photos.
6. Collect independent known-distance and hazard annotations, run matched-budget
   A/B/C trials and analyze at recording level. No new precision/recall is available.
7. Power, thermal, endurance, mechanical fit, radio separation and accessibility
   evaluation remain hardware/research gates. No participant evaluation occurred.

## Interpretation of measurements

The 30-frame Mac replay is one smoke sequence, not 30 independent subjects.
Median pipeline processing was 59.8091 ms, p95 101.9255 ms; throughput 12.005 fps
includes image encoding and shutdown overhead. Initialization was 406.071 ms,
including a discarded 214.814 ms detector warmup on a zero image. These are local
CPU measurements; they do not predict UNO inference speed or real hazard recall.
The reported end-to-end software interval includes acquisition/replay, processing
and optional USB RPC, but excludes dashboard encoding and disk writes. Stage
intervals can nest; do not add them. CPU and maximum RSS are process metrics,
not system power. Timing retains the last 4096 samples per stage.

The 100 USB samples are repeated commands from one connected board in one run.
They are descriptive transport measurements, not independent device replicates,
Bluetooth measurements or physical motor latency. No statistical superiority
claim is made. Hazard accuracy and hardware motor latency remain null.

## Readiness

- Software demonstration: ready in recorded/virtual mode with documented assets.
- Live camera software: interfaces tested; actual depth and sustained streaming pending.
- Hardware integration: ready for staged bench work; physical mode remains blocked.
- Controlled research: protocol prepared; independent recorded labels still required.
- Thesis/publication: methodology draft supported; effectiveness evidence incomplete.

See [REPRODUCE.md](REPRODUCE.md), [COMPATIBILITY.md](COMPATIBILITY.md),
[PROTOCOL.md](PROTOCOL.md) and [BENCH_PLAN.md](BENCH_PLAN.md).
