# Integration audit and boundary map

Base bade438. One Coordinator remains behind `python -m echotouch.run --runtime-config`.
Schema1 retains legacy behavior and replay; schema2 selects the new explicit contract.
No replacement acquisition, detector, tracker, risk formula or MCU pattern generator.

| Boundary | Reused implementation | Integration / remaining limit |
|---|---|---|
| Acquisition | RGBStream/UVC, identity checks, helper process, existing latest queue | Dedicated capture,640×480/30 requested,2 slots; source owns drop/coalescing/reconnect telemetry. Fresh target NOT TESTED. |
| Inference | IsolatedDetector, pinned YOLOX-Nano/CPU2 threads | One bounded model process. Coordinator awaits its call in a worker thread so safety/delivery can run; actual backend deadlines remain authoritative. |
| Tracking/scene | LivePipeline/RGBScene | Inference→motion/tracking/scene stays serial per frame; no out-of-order tracker queue. RGB image motion is not ego-motion or metric object velocity. |
| Depth/metrology | Legacy declared-unit conversion; Phase14 Profile/Phase11 Calibration | Diagnostics expose raw validity, absent clock/mask/mount/physical qualification. Legacy observations cannot manufacture a qualified DepthFrame/Pair/support mask. No real distance emitted. |
| Temporal risk | Existing HazardEngine/policy | Synthetic metric input uses coordinator engine; real RGB uses existing pipeline engine and abstains. Auto-ACK disabled; actual native delivery feedback returned. |
| Scheduling | Existing virtual wrist/intent admission | Intents, expiry, cooldown/budget/refusals preserved; abstract hash includes hazards, IDs/patterns/priorities, local delivery/refusals and abstentions. |
| Wearable | Phase15 v4 Host/Client/native/SerialLink/BleLink | Native output limited to dry-run; exact physical transports read-only outside explicitly authorized haptic bench action. ACK is receipt only. |
| Delivery | Existing coordinator, new bounded worker | One queued+one active job by default; stale/full/faulted jobs refused. Fresh-frame heartbeats share worker; duplicate packets do not replay activation. |
| Safety | Extended existing Supervisor | Single high-level authority; independent MCU protections remain separate necessary safeguards. No configuration enables guidance. |
| Persistence/UI | TraceLog writer process; existing readonly Dashboard | Bounded queue/event/file limits; backpressure faults. JSON serialization/input hashing still cost CPU. Dashboard cannot enable output. |
| Replay | Existing primitive EvidenceFrame serialization | Exact frozen synthetic observations plus equivalent feedback/policy/operator state. Physical timings deliberately excluded. |
| Deployment | Existing entrypoint + safe service wrapper/template | Manual launch/readiness/export; no install/enable/target changes. |

## Audit findings addressed

1. Inline transport awaits coupled frame processing to delivery. Schema2 gives transport
   an owned queue/task; real capture already runs independently. Offline experiments drain
   after each frame explicitly for deterministic feedback. Live processing never waits for
   an ordinary pattern ACK; current real metric route is unavailable regardless.
2. Synchronous inference/camera reads could block the event loop. Schema2 uses one awaited
   thread call around existing bounded adapters; a measured300ms injected call lets safety
   continue, and its stale result is rejected. This is soft real-time Python, not a hard
   scheduling guarantee under GIL starvation or an uncooperative third-party plugin.
3. v3 shared-pattern wire path did not use Phase15 independent-channel firmware. Schema2
   selects v4; schema1 remains v3-compatible. Neither can silently accept the other version.
4. Source/calibration loss could restore virtual output automatically once data returned.
   Schema2 revokes operator authorization; new session/explicit activation required.
5. Missing frame-to-command causal links and clock scopes obscured latency. New causal
   ledger ties actual endpoints and leaves unavailable physical/sensor timestamps null.
6. Reference hashing and detection replay could read unbounded files/lines. References now
   stream with limits; detection replay lines are bounded and reject duplicate JSON keys.
7. Legacy direct `--mode ...` path remains for compatibility, with physical guidance still
   disabled. It is not the new measurement/qualification route. Use schema2 for new work;
   no new competing runtime was created. LivePipeline's A/B/C debug wrists are not the
   coordinator's output transport and their local status is not a physical delivery.

## Actual target status

The first ADB command failed to start its daemon because listener access was denied by
the sandbox. It did NOT prove the board was absent. User then explicitly deferred all
hardware checks. No ADB/SSH retry, deployment, RGB capture, driver trial, service action,
MCU flash, pairing or physical motor test followed. Phase6/7 prior RGB evidence and
Phase13 failed depth evidence retain their original scope; they are not fresh Phase16
validation. Dataset/model replay is actual host CPU execution, not a new board result.
