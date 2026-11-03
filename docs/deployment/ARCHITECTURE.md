# Deployment architecture — Phase B design

Status: proposed bench architecture; not connected to the research pipeline.
Product evidence and unresolved support conflicts are in COMPATIBILITY_MATRIX.md.

## Data path and allocation

`OAK-D S2 → DepthAI host acquisition → one perception backend → metric tracking
→ risk/scheduler → freshness supervisor → Linux BLE client → wrist controller`

| Location | Responsibilities | Exclusions / rationale |
|---|---|---|
| OAK RVC2 | Sensor capture, factory-calibrated stereo, confidence/invalid-depth output, RGB-depth alignment, ISP/image preparation. Optionally converted detector and device object IDs if that route wins comparison. | Do not recalculate stereo on VENTUNO. Onboard IDs are not validated velocity/ego-motion estimates. Do not assume every network/operator converts because marketing says custom models. |
| VENTUNO Linux CPU | DepthAI USB acquisition/control, timestamp/geometry checks, metric association/velocity and ego-motion reliability, risk and scheduler, bounded queues, fault supervision, BLE/BlueZ client and logs. CPU perception is the reference route. | Existing scheduler is lightweight host code, not an NPU workload. No synthetic context/truth in live messages. Board STM32 is optional bench supervisor, not an extra perception processor. |
| Qualcomm HTP/NPU | Optional one detector after exact BSP/QAIRT/runtime/op validation; quantized compatible graph. Capture execution placement and transfer costs. | Do not also run a production OAK detector on the same frame. CPU reference/dual-run comparison is allowed only as a labelled bench experiment. Do not invoke cloud inference in the operational path. |
| Wrist BLE MCU | GATT server, session/sequence/expiry checks, local driver calibration, one-hot I²C multiplexer writes, bounded pulses and duty, battery/status, hardware pause/mode, independent watchdog/driver disable. | No object perception, inference or collision scoring. No replay of a backlog after reconnect; no host dependence for stopping a motor. |

## Interfaces to validate before a production adapter

1. Frame: session/capture sequence; camera/host monotonic timestamps plus estimated
   sync error; calibrated RGB/depth dimensions/intrinsics/extrinsics; depth unit;
   invalid mask; raw depth confidence meaning and conversion. OAK depth is typically
   integer millimeters in the selected mode, but read the configured node/unit rather
   than hardcoding. Confidence is not automatically observation probability.
2. Perception: model/version/hash, source sequence/time, boxes/classes/scores, exact
   letterbox/crop/inverse mapping and execution backend. Depth sampled in registered
   coordinates with robust support/occlusion checks. Unsupported classes stay unknown.
3. Tracking: right/forward meters, timestamp, age, association quality, motion estimate
   and reliability. IDs reset on camera/session reset. Camera motion disables trusted
   TTC unless ego-motion compensation is validated. Lost depth does not become zero.
4. Scheduler: unchanged research event contract only through a later reviewed adapter.
   Reject stale observations and keep sensor health separate from proximity. The
   deployed policy/stage must be selected on new evidence; Stage 3 is not assumed best.
5. Supervisor: clock on the host independent of incoming frames; closes the output
   gate on sensor silence, inference failure, stale model result, radio failure,
   pause or unavailable heartbeat. The wrist is the final bounded-output authority.

The software mock tests transport/supervision independently; it does not prove
camera-to-track conversion or modify scheduling decisions.

## Asynchrony, freshness and resource ownership

Use capture and inference workers with bounded latest-frame slots (at most one
waiting frame per stage initially). Drop superseded frames and count them; never
accumulate seconds of old frames to preserve nominal FPS. Keep RGB/depth pairing by
capture ID/time; mismatched pairs become unknown, not silently re-used depth.
Separate lightweight tracking/scheduling from potentially blocking inference and
USB/BLE calls. Watchdog uses an independently scheduled monotonic timer.

Instrument capture→host arrival→preprocess→inference→postprocess→tracking→risk→BLE
write→application ACK→driver trigger→physical vibration. A GATT write response is
not an application ACK, and an application ACK is not proof of physical vibration.
Use an accelerometer/current probe plus synchronization signal for physical onset.
DepthAI timestamp sync estimates are vendor figures, not an EchoTouch time bound.

Clock offsets must be estimated with a round trip and uncertainty. Wrist expiry uses
its own monotonic clock; host maps into it only within a measured error budget.
Reject a command that cannot fit its remaining freshness budget. Camera reconnect,
wrist reconnect or host clock discontinuity clears pending work and requires a new
session/clock handshake. Wall-clock/NTP corrections never extend a motor lease.

Avoid copies only after ownership is explicit; a worker must not mutate a shared
NumPy buffer retained by another stage. Measure USB/device memory, host RSS and
runtime arenas separately. Bounded queue size does not imply bounded kernel/driver
latency; report missed deadlines and dropped frames under contention.

## Initial decision and contingency

First prove USB stereo/acquisition and a CPU reference off-body. Compare one OAK
detector route against one Qualcomm route, including total capture-to-cue time and
power. If the supported Qualcomm build is unavailable, explicitly record that route
as unsupported; a CPU run is not an accelerated result. Unsupported perception or
unreliable freshness closes alerts and exposes health status rather than presenting
the environment as clear. No user-tested fault-cue vocabulary exists yet.
