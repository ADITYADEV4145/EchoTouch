# Runtime configuration schema1

Examples: configs/phase10/simulation.json, live_rgb.json, recorded_rgbd.json and
bench_native.json. Use repository-root working directory. All configuration objects
are typed dataclasses; unknown fields, duplicate main/reference JSON keys, NaN,
unsafe mode/transport combinations and incompatible limits are rejected. External
policy/model/camera configs reuse their existing validators. Configuration/reference
checksums and the exact effective risk policy accompany results. Startup detects
reference changes since construction. Model session provenance retains its actual
checksum/provider; no accelerator fallback is assumed.

| Field | Meaning / boundary |
|---|---|
| schema | Exactly integer1 |
| mode | One of the six documented modes; physical_guidance refused |
| input.kind | synthetic / evidence_replay / rgb_recording / live |
| input.scenario,seed | Existing scenario family and uint32 seed; synthetic observations, no truth labels |
| input.path | Frozen JSONL, private observation directory or PNG RGB-D manifest |
| input.camera_config | Explicit existing strict Astra config for live |
| input.model_config | Explicit hash-pinned model/backend/threads/threshold/deadlines |
| input.detection_replay | Existing aligned perception replay, never labels or metric depth |
| policy | Existing versioned Phase8 risk, temporal, dedup, duty/burden policy |
| scheduler_method | Existing Phase8 method name; risk_gated default, unchanged scoring |
| transport.kind | none/native; serial/ble restricted to read-only bench |
| transport.port,address,device | Exact device selection; irrelevant real-device fields rejected |
| duration_s,max_frames | Bounded wall run duration≤3600s, frames≤12000 |
| max_age_s |0.01–0.25s and no looser than risk policy |
| frozen_window_s |0.2–5s identical-pixel suspicion; conservative, not proof of frozen camera |
| dashboard,dashboard_port | Optional loopback-only diagnostics; recording/actuation POSTs denied |
| logging | Bounded process/queue/event/file and shutdown settings |
| faults | Explicit synthetic-only frame-indexed test notifications/injections; unavailable in real input modes |

Logging defaults:64 queued records,262144 bytes/event,32MiB/file,2s drain timeout.
Queue×maximum-event bytes≤16MiB. Full histories/JSON serialization are bounded;
serialization still costs CPU and is included in software-step timing. Filesystem
writes/flushes happen in a separate process. A failed/full/oversize trace is a safety
fault, not permission to continue silently without evidence. The writer can be
terminated if I/O stalls. Summary/source/config finalization is synchronous after
outputs stop; it is not inside critical processing.

Synthetic input is frozen before controller initialization (≤64MiB serialized),
then streamed during processing. Frames are never regenerated independently per
algorithm. The canonical replay accepts synthetic/unavailable geometry only; it
cannot attest real calibration. Real RGB-D recordings reuse prior ingestion and
model contracts but cannot reach native metric guidance automatically.

Operator activation is a separate explicit CLI flag and is recorded. It only
permits eligible **native simulated** commands. Live/real bench activation is
rejected. There is no configurable `physical_ready=true` or `guidance_enabled=true`
shortcut. Prior scientific, calibration, electrical and hardware gates remain open.
