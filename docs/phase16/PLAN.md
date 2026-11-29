# Phase16 — extend the existing unified runtime

Base bade438, clean. Read master directive, new runtime assignment, Phase10/14/15
contracts and progress. Fresh ADB has0 ready devices; connected RGB target validation
requested while independent software proceeds. No firmware flash, motor power, service
installation or repeated failing depth initialization. Actual depth/guidance blocked.

Acceptance before implementation:
- Extend Coordinator behind echotouch.run --runtime-config, not a competing runtime.
  Preserve schema1 outputs/replay; schema2 selects strict seven-mode contract and v4
  wrist controller. No schema accepts validated guidance while real prerequisites open.
- Reuse RGBStream/IsolatedDetector/LivePipeline tracking/HazardEngine/TraceLog. Schema2
  frees orchestration loop during camera/inference work, runs bounded delivery worker
  plus independent supervisor; stale/overloaded queues fail closed and never unlock.
- One authoritative supervisor; explicit bench-ready/active and diagnostic/fault states,
  emergency/power/thermal/ACK/source health. No placeholder profile certifies depth.
- Add a causal ledger with frame/source/track/confidence/depth/decision/intent/command/
  transport IDs, raw T0–T8 host-clock labels and null physical onset. Inference/tracking
  boundaries are reported only when actually measured; no interpolated timestamps.
- Seven declared modes, startup/readiness gate report, immutable mode/restart transitions,
  strict config validation and no unattended physical output. Integrate v4 read-only
  serial/BLE and virtual native bench; real pulse remains separately operator-gated and
  refused without exact reviewed capability/electrical evidence.
- Bind optional Phase14 profile/Phase11 geometry/evidence for diagnostics; real metric
  authority stays unavailable. Missing units/masks/alignment/clock/calibration abstain.
- Reproducible fault suite covers requested17 families, with actual mechanism vs injected
  health flags distinguished. No claim of physical unplug/CPU/RSS pressure from flags.
- Abstract replay comparisons use frozen observations and equivalent control feedback;
  delivery/ACK wall time is separate. No deterministic hardware timing assumption.
- One launch command plus readiness/export CLI, private structured logs, bounded cleanup
  and uninstalled safe systemd template. Source/config/model/lock/hardware provenance.
- Locked full pytest/Ruff/format, historical/affected replay, live RGB only if target
  accessible, scoped performance/evidence matrix and meaningful human-identity commit/push.

Scope clarification: the initial ADB daemon failed to bind its listener under sandbox
permissions;0 reported devices was not a successful inventory. The user explicitly
selected software completion now and hardware checks later. All new target/hardware
checks are deferred, with no further ADB/SSH attempt. A dedicated operator-confirmed
haptic-only bench action reuses the existing v4 client; it does not authorize this
session to energize anything and cannot unlock navigation guidance.
