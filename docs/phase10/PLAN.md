# Phase 10 pre-implementation audit and acceptance

Start48c2895, clean repository. Independently rerun371-test baseline. Preserve all
legacy entrypoints/results and v1/v2/v3 contracts. `echotouch.run --runtime-config`
selects the coordinator; no parallel application CLI. No hardware actuation or
MCU flash is authorized; Phase9 wearable-hardware deferral remains in force.

Audit gaps: run.py owns lifecycle but writes/flushes traces synchronously;
LivePipeline includes RGB hazard diagnostics but auto-ACK is local virtual output;
Phase9 has no automatic navigation routing. Capture/inference are bounded already.
Real depth/calibration, physical wearables/cutoff/profile/ACK/watchdog and scientific
hazard reliability remain unqualified. GUIDANCE_ENABLED must be unreachable.

Acceptance before components:
- Typed strict configuration/modes/contracts, checksums and explicit CLI activation.
- Single coordinator/safety supervisor, sticky critical faults, explicit transition
  history and disabled physical guidance regardless of config/CLI/healthy mocks.
- Reuse RGBStream/IsolatedDetector/LivePipeline/HazardEngine/Phase9 Client/NativeCore;
  distinguish local virtual acceptance from actual native-core ACK/refusal.
- Bounded asynchronous trace/diagnostic storage with loss/failure/size limits;
  serialization bounded, slow persistence cannot block decision processing.
- Existing camera latest-frame queue remains sole capture queue; per-stage
  residence/compute/ACK timestamps, honest clock domains and physical latency null.
- Synthetic fault harness and canonical serialized-input replay, no frame-level
  independence or simulated AI/physical results. Determinism compares logical
  decisions/packets while treating wall-clock timings separately.
- Inject sensor/depth/frozen/stale/malformed/inference/network/ACK/reset/resource/
  burden/config faults, shutdown and restart; no stale command replay/auto-upgrade.
- Locked full pytest/Ruff/format, Phase0/historical and affected replay checks.
- Read-only discover existing edge board/camera and smoke if accessible; otherwise
  report exact unavailable gates. No new wearable connection/flash/actuation.
- Documentation/evidence/README/progress and meaningful user-identity commit/push;
  no AI author or Co-authored-by.
