# Phase 10 state machine and acceptance boundary

One application entry point: `python -m echotouch.run --runtime-config FILE`.
Without that flag, previous commands remain compatibility paths. Mixing legacy
configuration flags with a runtime config is rejected. Mode selection is fixed for
a run, recorded in config/summary, and changed only by clean restart. No runtime or
HTTP control upgrades a diagnostic run into guidance.

| Mode | Input/output | Activation |
|---|---|---|
| simulation | Existing synthetic noisy tracks → Phase8 → native Phase9 firmware core | Explicit `--activate` permits virtual commands |
| offline_replay | Frozen synthetic measurements, private observations or PNG RGB-D manifest | Only synthetic metric replay may issue native virtual commands; RGB remains unqualified |
| live_perception | Existing RGBStream/isolated CPU perception/LivePipeline | No wearable transport permitted |
| integrated_diagnostic | Supported input + same evidence/transport boundary | Native virtual commands only when supervisor permits; real geometry unqualified |
| haptic_bench | One handshake/status exchange via native/explicit real adapter | Read-only in coordinator; existing Phase9 operator self-test remains a separate bench tool |
| physical_guidance | Unavailable | Constructor refuses before resources start, regardless of operator/config/healthy mocks |

## Central supervision

STARTING→DIAGNOSTIC after initialization. Missing camera/inference/freshness/resources
causes DEGRADED. Missing/unqualified depth or calibration causes GUIDANCE_UNAVAILABLE.
Other incomplete validation requirements cause DIAGNOSTIC. Complete simulated
requirements can reach READY_FOR_VALIDATION, which is **not** physical readiness.
GUIDANCE_ENABLED is explicitly forbidden. Delivery/session/ACK, malformed time/data,
storage or output-queue faults latch FAULT. Shutdown always ends at SHUTDOWN.
Critical recovery requires a new coordinator; no automatic reconnect or command replay.
Benign sensor recovery can restore diagnostic health, but revokes the operator's
virtual activation latch. A new explicitly activated run is required for commands.

Health separately reports camera, depth availability, calibration, inference, track
confidence, freshness, controller, ACK, operator, virtual firmware watchdog and
resources. Raw confidence never overrides missing geometry. A real depth sample in
an offline RGB-D recording does not qualify the runtime's metric-to-wearable route.
READY_FOR_VALIDATION on synthetic inputs only describes the injected virtual setup.

Supervisor transitions are bounded to128, error history128, stage timing windows4096.
Frame/evidence ages use the declared source clock. Envelope `host_emitted_ns` is the
actual host emission time; source timestamps and control/shutdown timestamps must
not be subtracted across clock domains. Simulated native device identity/time are
explicit fixtures for replay, not physical device clock/entropy measurements.

## Evidence and delivery

Existing HazardEngine, EventScheduler and Wrist are reused. Auto-ACK is disabled for
metric integration. A Phase8 `virtual_accepted` event is **local pattern acceptance**,
then typed HapticIntent becomes a v3 Packet, compiled native core processes it, and
actual simulated-controller ACK/refusal feeds HazardEngine.feedback. Only
`native_acknowledged` means that v3 accepted it. Neither event proves physical
vibration, recognition or correct hazard classification. Failed/rejected ACKs are
not credited as delivery. Known proposal-based Phase8 cooldown behavior is retained.

The coordinator serializes frames and command exchanges. At most one command is
in flight; v3 deadlines/identity/duty/watchdog remain enforced. Real serial/BLE are
restricted to read-only bench status. No automatic Phase8 physical guidance route
exists. Shutdown attempts STOP, closes controller/core/detector/camera/dashboard,
then drains or terminates the bounded logging process. Cleanup continues after an
individual close error and is idempotent. Camera close retains its existing bounded
join; physical stop/MCU watchdog latency remains unqualified.

## Failure trace

Every processed frame has a run-scoped correlation ID and unique parent-linked
metadata envelopes for frame, observation, perception, scene, evidence, intents,
commands, ACKs and health where applicable. Envelopes carry version/source/clock,
source timestamp, freshness, outcome, measured duration and queue residence.
Delivery entries include intent/hazard IDs, actual native command bytes/ACK and host
send/receipt timestamps. Existing typed RGB, EvidenceFrame, HapticIntent and Packet
models remain the critical boundaries; legacy dictionaries are exported diagnostics.
Unexecuted stages are labeled as bypassed, not fabricated detector results.

Capture drops are logged with original sequence/epoch and reason: capacity overwrite,
latest-frame coalescing, invalidation or shutdown discard. Logging overflow/failure
stops the run; missing trace records are explicit in counters/completeness, not hidden.
No new image recording endpoint exists; coordinator dashboard is read-only/loopback.
