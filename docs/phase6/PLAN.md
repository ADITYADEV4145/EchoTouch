# Phase 6 implementation plan — 2026-11-27

Baseline: clean worktree at4a7ebd2; local269 tests pass. User reports board267 pass,
2 optional skips; board baseline must be measured independently. Connected ADB
device reports Ubuntu24.04.4/aarch64/Python3.12.3 and the exact Astra RGB by-id node.

Reuse `Sample`/`Observation`, `LivePipeline`, `LatestObservations`, `ObservationRecorder`
and `echotouch.camera`/`echotouch.run`; do not create a second application.

| Work | Existing/new files | Acceptance and tests |
|---|---|---|
| Strict UVC session | sensors/uvc.py, orbbec.py | Exact by-id + sysfs VID/PID/interface, negotiated dimensions/FPS/backend, RGB uint8, mode drift rejection, timeout-isolated worker |
| Bounded transport/recovery | sensors/transport.py, sensors/stream.py, live.py | Seven states, bounded retries/backoff, fresh-only recovery, explicit invalid/duplicate/stale/drop counts, cancellation and resource cleanup |
| Recording | sensors/recording.py | Existing schema/replay compatible, lossless configurable compression, byte/frame retention limits, order/hash/drop metadata, absent depth stays absent |
| Integration/CLI | camera.py, run.py, web dashboard | Probe/preview/record/diagnose/config flags, live/replay distinct, stale UI cleared, distance decisions abstain and physical output disabled |
| Diagnostics | stream telemetry + JSONL | Requested/negotiated/measured rates, interval distribution, queue/backpressure, read-call timing (not exposure latency), CPU/RSS, recovery/failure/availability |
| Verification | tests/test_phase6_*.py, docs/phase6 | Fake/injected contracts, real-device tests opt-in, real connected-board probes/sustained run/replay, PASS/FAIL/NOT TESTED gates |

Physical guidance, depth fabrication, automatic model/runtime substitution and
unbounded retry/recording remain prohibited. V4L2/OpenCV cannot establish exposure
latency or hardware drops from host read timestamps; report these as unknown.
Preserve historical results and use new private run directories for all camera data.
