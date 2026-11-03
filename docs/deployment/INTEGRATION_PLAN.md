# Deployment integration plan and acceptance gates

This deployment track is separate from the measured research engine. Phase A is a
document review, not a validated strategy. No live camera, runtime, radio, motor or
body-worn use has been tested. Dates and proposed timing limits are engineering test
parameters, not demonstrated safe warning requirements.

## Work phases

| Phase | Deliverable | Exit criterion | Current evidence |
|---|---|---|---|
| A | Official compatibility matrix and contradictions | Each requested spec has a product source or an explicit unknown | Documentation review complete; physical compatibility unproven |
| B | Compute allocation, interfaces, fault boundaries | CPU reference and chosen accelerated route pass timestamp, geometry, numerical and freshness checks on board | Design only |
| C | Model conversion/optimization experiment | Same inputs/labels show measured accuracy, runtime, memory, power/thermal tradeoffs; no hidden fallback | Protocol only; no model/board benchmark |
| D | BLE wire contract and deterministic software mock | Fault-injection tests cover expiry, replay, ACK loss, reconnect, pause and sensor silence | 49 protocol fault tests pass; radio/firmware pending |
| E | Mechanical/power envelope and CAD checklist | Correct revision STEP fit plus actual-part, thermal, power, optical and body-use checks | Concept/requirements only; ≥20 cm restriction unresolved |
| F | Bench test definitions and evidence recorder | Raw physical logs, calibrated instruments and independently reviewed limits support each pass | 11 physical categories unrun; evidence validator/telemetry analysis tested |

## Bench order

1. Record board SKU/revision, image release/hash, OS/kernel, `uname -m`, Python/ABI,
   free RAM/disk, installed SDK/provider/backend/firmware versions and radio firmware.
   Reconcile published conflicts with Arduino before relying on disputed limits.
2. Use a current-limited, rated bench supply; preserve fan/standoffs. Check input
   and camera-connector voltage under boot/load with external measurement. Board
   power already includes USB camera power; do not add camera watts twice.
3. Connect the exact USB OAK-D S2 via a short certified SuperSpeed cable to USB-A.
   Verify enumeration before/after device boot, negotiated speed, permissions,
   depth units/intrinsics/extrinsics, timestamp synchronization and valid-depth rate.
   Do not use a USB-only webcam API as a substitute for DepthAI stereo controls.
4. Choose a pinned DepthAI release in a **separate deployment environment**. Run
   vendor minimal device/stereo examples and save logs. USB disconnect or missing
   frames must yield sensor-unknown; source silence needs a host monotonic watchdog.
5. Establish one CPU perception reference with licensed, hashed weights and exact
   preprocessing. Compare OAK/RVC2 conversion and Qualcomm QNN only after supported
   tools/backend are identified. Require visible provider/node placement, no silent
   accelerator-to-CPU fallback and agreement against independently annotated data.
6. Verify Linux LE central/GATT client against chosen wrist peripheral, negotiated
   MTU, encrypted/bonded write authorization, ACK and status delivery. Run mock tests
   before any real motor firmware; then use instruments to measure physical onset.
7. Test health priority, disconnect/reconnect, source silence, fan/power faults and
   sustained load with motors off-body. Do not connect the proposed deployment path
   to research behavior until these contracts and a reviewed strategy pass.
8. Review independent evidence and explicitly approve a production adapter change
   as a later phase. Preserve research source/config/result hashes. Body-worn work
   additionally requires resolution of manufacturer separation instructions.

## Acceptance before implementation touches research

The camera-to-track adapter must prove registered metric geometry and monotonic
time; variable-rate tracking must quantify velocity/association and ego-motion
reliability. Context must be measured rather than copied from synthetic labels.
Risk-module scores retain their current interpretation: not collision probability.
The live supervisor must stop expired output under source silence, link failure,
perception failure and pause, independent of scheduler cooldown. Do not treat
software tests or a selected NPU provider name as physical integration evidence.

Existing synthetic study stays immutable. New adapters and hardware results will
have separate versions, output directories and replay comparisons before merging.
