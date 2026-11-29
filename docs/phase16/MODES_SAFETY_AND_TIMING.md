# Modes, safety and causal timing

Schema2 accepts the seven names below (uppercase names or canonical lowercase values).
A session's config is immutable; mode changes require restart, new startup gates and
handshake. Schema1 legacy modes remain separate. Unknown keys/types/unsafe combinations,
physical-guidance requests and JSON physical-output overrides are rejected.

| Mode | Required input/resources | Permitted output |
|---|---|---|
| SIMULATION | Synthetic source/policy; compiler for native adapter | Explicit --activate permits native dry-run only |
| REPLAY | Pinned recordings/model or frozen synthetic EvidenceFrames | Synthetic native dry-run only; real recordings keep metric route unavailable |
| LIVE_RGB_DIAGNOSTIC | Exact RGB adapter/model/dependencies | No wearable transport/output |
| LIVE_RGBD_DIAGNOSTIC | Actual depth/clock/unit/profile acceptance | Currently blocked before SDK initialization; known Astra failure must not be retried blindly |
| HAPTIC_BENCH_TEST | Exact v4 controller; separate explicit action | Status-only default; native pulse with --activate or --bench-pulse. Physical pulse requires reviewed electrical setup, ready/clear MCU, exact ID and interactive confirmation |
| INTEGRATED_BENCH_TEST | Explicit scene/model/source and controller | Native synthetic integration; physical controller read-only and only with live input, never offline data |
| VALIDATED_GUIDANCE | Independent physical acceptance not yet available | Unavailable in both config and Supervisor; no override |

Startup writes config/source/model references and startup.json gates. Exact v4 version,
boot/session/identity and status are checked; emergency/fault inhibit enable. Physical
watchdog, calibration, depth and power/thermal-warning adapter remain NOT TESTED/BLOCKED/
unsupported as appropriate. Native proof/self-reported capabilities are not independent
motor/cutoff validation. A placeholder profile cannot make geometry qualified.

## One authoritative supervisor

STARTING→DIAGNOSTIC after startup. Healthy virtual metric data can reach
READY_FOR_VALIDATION (explicitly still unqualified for physical guidance). Haptic-only
bench reaches READY_FOR_BENCH before operator action permits BENCH_ACTIVE. Camera,
inference, age/resource failures degrade; missing depth/calibration gives
GUIDANCE_UNAVAILABLE. Critical corruption/controller/ACK/queue/emergency/warning failures
latch FAULT; recovery requires a new session. SHUTDOWN is absorbing. Direct transitions
to GUIDANCE_ENABLED are always refused. No camera reconnect/model result/status query
re-enables a revoked operator latch.

The supervisor consumes camera/depth/calibration/freshness/inference/tracking/controller/
ACK/operator/watchdog/resources/hazard evidence and typed emergency/power/thermal warnings.
No verified power/thermal-warning adapter is installed; missing telemetry is not evidence
of safe temperature/battery state. Real RGB/legacy depth cannot emit metric distances.
The independent v4 MCU still enforces its own physical-local constraints.

Haptic-only physical diagnostics are a distinct, trusted-bench operation, not guidance.
`--activate` never enables a real transport. A dedicated `--bench-pulse N
--electrical-reviewed` additionally needs exact expected device, physical-ready/clear
status,30s-bounded interactive TTY confirmation and a fresh post-confirmation handshake.
The action is one60ms/51-RTP-count pulse, STOP in finally; no perceptual/intensity claim.
The field physical_output marks the requested physical command path, not observed
vibration; physical_output_measured stays false. Logs distinguish possible/requested
output from actual T8 measurement. No such physical action was run in Phase16. Source
units/depth are irrelevant to a supervised off-body electrical bench pulse; they never
become qualified by that exception. The existing Phase15 electrical/cutoff gates apply.

## Scheduling, queues and shutdown

The supplied RGB profile has2 latest slots and bounded5 reconnect attempts/0.5s backoff;
old frames are coalesced/dropped with original sequence/epoch. Only one processing call
is in flight. Model process deadline200ms, source age≤250ms. Delivery queue defaults1
pending+1 active (configurable1–4); admission timeout100ms (10–150ms allowed), supervisor
period20ms (5–50ms allowed). Existing MCU lease/duty/continuous limits remain independent.
These are provisional engineering limits inherited/constrained from prior work; they
have NOT been empirically tuned on the current board or validated for mobility use.
Host recorded CPU measurements inform feasibility only.

No processing thread is allowed to start a second camera/inference call while one is
pending. Adapters must honor their bounded contracts; Python cannot terminate an
arbitrary uncooperative thread. Logging has a separate process,64 queued events/default,
256KiB/event and32MiB/file, terminable bounded close; JSON serialization remains measured
host CPU work. Queue/log saturation latches a fault. Reconnect is bounded; PLAY/ENABLE
never automatically replay. STOP has priority over pending work. Signal handling revokes
permission and schedules urgent stop; close cancels/drains worker/supervisor before
freeing controller/detector/camera/log resources. MCU watchdog remains necessary if the
host/event loop dies. Real shutdown timing remains unmeasured.

Offline synthetic processing explicitly drains delivery per frame so equivalent feedback
is available at the same policy boundary. This intentional replay synchronization is not
claimed live wireless throughput. Real source acquisition remains independent of transport.

## Correlation and timestamps

Every frame ledger contains frame/epoch/source/config reference, source/sensor clock
and timestamp where reported, age, model/perception status, raw confidence/track IDs,
depth/calibration/abstention, hazard/decision/intent IDs, scheduler decisions/refusals and
command IDs. Delivery events refer to the same frame ID and command ID; camera-health
changes link to the last processed frame. Drop events preserve discarded source IDs.
Real semantic traces remain private; public raw traces are synthetic only.

T0 is host receipt for live sources, never inferred exposure. Recorded/synthetic event
timestamps are separate; T0 is null when they cannot share host clock. T1 actual detector
host-call start; T2 its return (including preprocessing/RPC/postprocessing); T3 after
existing scene/motion/tracking; T4 hazard/supervisor decision complete; T5 actual enqueue;
T6 host transport dispatch (wire transmission unobserved); T7 validated software ACK;
T8 physical vibration onset is null. Synthetic stages bypass detector/scene rather than
inventing measurements. A selected actual input point/field is not an object-distance truth.

Report camera/host-receipt-to-processing/inference only with commensurate endpoints;
report detector call, post-inference scene, decision, enqueue/dispatch/ACK separately.
Never sum different synthetic/recorded paths into end-to-end physical latency. P50 if
n>0, P95≥20, P99≥100 are descriptive reporting cutoffs, not statistical guarantees.
Frames/packets within one session are dependent; no participant inference, CI or
safety/superiority claim follows. Raw timestamps/durations and sample counts are retained.
