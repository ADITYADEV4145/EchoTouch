# Phase 10 — unified diagnostic runtime

November28,2026. Started from48c2895 and a clean worktree;371 tests/3 hardware skips
independently rerun. This phase qualifies software orchestration, synthetic/native
integration and recorded CPU perception. It does **not** qualify production physical
guidance. No MCU was flashed or motor energized. A fresh ADB scan found zero targets;
new board/camera validation remains NOT TESTED rather than borrowing older results.

## Architecture and completed scope

`echotouch.run --runtime-config` selects the coordinator behind the existing entry
point. Prior commands/results remain compatible. Reused RGBStream/latest-frame
capture, IsolatedDetector, LivePipeline/RGB tracking, HazardEngine/EventScheduler,
VirtualWrist, v3 Host/Client/transports and compiled native controller. No replacement
tracker, risk formula, haptic pulse generator or competing live CLI was introduced.

Added strict versioned configuration, six separated modes, centralized health/state,
explicit operator activation, lifecycle/cleanup, source/config/effective-policy
checksums, bounded process-owned logging, typed metadata envelopes, correlation IDs,
per-input drop reasons, optional read-only loopback diagnostics and deterministic
serialized-input replay. Existing typed RGB/EvidenceFrame/HapticIntent/Packet models
remain the critical payload contracts; legacy diagnostic exports stay JSON.

Metric integration disables Phase8 auto-ACK. Local virtual acceptance becomes a
v3 command to the actual **native compiled firmware logic with injected pins**;
its ACK/refusal feeds hazard feedback. Three such accepted commands are observed
in the baseline. Neither local acceptance nor a native ACK is physical vibration.
Real RGB/recorded depth do not gain an unqualified metric-to-motor route. Real
serial/BLE in this coordinator are restricted to read-only bench status. The prior
operator-gated Phase9 electrical self-test remains unchanged.

Capture retains its sole existing bounded latest queue and runs independently of
inference. Queue drops include original sequence/epoch and explicit overwrite,
coalescing, invalidation or shutdown reason. Persistence is a separate process with
bounded queue/event/file sizes and a terminable shutdown; per-record writer residence
is measured there. Saturation/failure stops operation explicitly. JSON serialization
still costs CPU and is included in software timing; it is not claimed zero-cost.

See [state machine](STATE_MACHINE.md), [configuration](CONFIGURATION.md),
[reproduction](REPRODUCE.md) and [acceptance](evidence/acceptance.json).

## Tests and failure analysis

Final full locked suite: **410 passed,4 explicit hardware skips**, including actual
loopback dashboard access with the required local-network permission. Ruff/format,
JavaScript syntax, Phase0 replay and all1,170 historical outcomes/936 event rows pass.
No historical experiment was rewritten. Tests include deterministic full replay,
operator inhibition, physical-mode refusal, invalid/duplicate config, stale/time/
identity handling, source confidence/geometry gates, native ACK loss/reset/disconnect,
real software queue saturation, logging stalls, graceful signal shutdown, cleanup
failure, safe restart and read-only dashboard. A real wall-clock270ms injected
perception delay proves post-inference stale input rejection without a physical camera.

Development failures retained:

- Initial transport-fault tests injected atframe4 before a command existed. The
  harness was corrected toframe22, an observed baseline command opportunity, without
  changing risk weights/thresholds/input labels or pretending the earlier test reached
  that path. These are test-coverage changes, not algorithm tuning.
- Actual loopback binding was denied by the filesystem/network sandbox. That test
  now skips explicitly in such a sandbox and was separately/full-suite exercised
  with permission. The final reported run includes it.
- Cleanup tests reproduced a segmentation fault: late transport close called an
  already freed native controller. Added Python handle guards/idempotent disconnect;
  the same cleanup test now passes. Cleanup continues after individual close errors.
- An early failed-dashboard test leaked a logging worker because startup was outside
  its test cleanup scope. Corrected the test's finally handling and terminated only
  identified task-owned workers. Final signal/cleanup tests show those paths stop.
- Existing output directories and changed configuration references are refused;
  initialization errors cannot overwrite old summary/results.

## Reproducible synthetic/native integration

Public package: `results/phase10_integrated_v1`. Source digest:
`3d1b4e873f7a82cf05ba53206cb0306d0bb151daeb6dfabb833db8eac9120a40`.
40 noisy synthetic measurement frames, existing approaching template/seed10100,
no independent ground-truth labels passed to the runtime. Perception is explicitly
bypassed here, not simulated model inference. A second run reads the exact exported
JSONL bytes. Input and logical-decision digests match, including actual v3 START
bytes. Run UUIDs, host timings, queue occupancy and writer-residence measurements
are intentionally excluded from logical equality. Same-host replay is tested;
cross-platform frozen replay is not. The historical Phase8 cross-platform seeded
input-hash failure remains unchanged.

Twelve fault cases plus baseline/replay produce14 configurations/560 processed
frames from one shared40-frame template. These are not560 independent experiments.
Camera/depth/frozen/inference/resource/overflow cases inject explicit simulated
health/measurement conditions. Disconnect, ACK loss, reset and output-queue saturation
exercise actual host/native transport code. Separate tests exercise actual IPC
logging pressure and a timed perception stub. No physical cable/radio/sensor fault
is claimed. Every case logs its injected condition and explicit outcome; none
reaches GUIDANCE_ENABLED. Critical faults latch, and benign recovery does not
restore the revoked activation latch automatically.

## Measurements and their limits

The final scenario, recorded run and full tests overlapped on one Mac ARM64 session;
CPU load is uncontrolled. Percentiles are descriptive correlated samples, not
hard deadlines or independent-subject statistics. Synthetic source time and native
fixture time are distinct from measured host CPU time. Camera exposure and physical
actuation timestamps are absent.

| Baseline synthetic/native software segment | n | P50 ms | P95 ms | P99 ms |
|---|---:|---:|---:|---:|
| Observation to decision |40|0.087688|0.163069|0.192671|
| Decision to command, including enable when needed |3|0.013209|0.100284|0.108024|
| Command to native simulated-controller ACK |3|0.072041|0.089292|0.090826|
| Input software step through logging enqueue |40|0.252792|0.441307|0.521021|

Three ACK observations are particularly insufficient for tail-reliability inference.
Queue residence in an unqueued in-process stage is zero; capture residence and
logging-worker residence are separately reported. Model/tracking timings are nested
within pipeline time and must not be summed twice. Fault-detection timings in the
package are host processing/timeout measurements after injected conditions, not
physical fault-to-stop latency. Simulated sensor recovery is time to the next healthy
input, not recovered safe guidance.

Actual previously acquired TUM recording/model:30 RGB-D pairs processed with the
pinned CPU model, zero runtime errors, no native commands/physical output. Depth
was present but calibration for this new metric delivery boundary remained
unqualified. Host-receive-to-observation terminology in replay describes validation
work only; it is not measured camera acquisition. Observation-to-decision P50/P99
13.903000/49.382655ms; full software-step P50/P9914.489125/49.802148ms. Peak parent
RSS163,479,552bytes was observed. It is peak memory, not a current-RSS plateau or
proof of long-duration stability; child model memory is not included in that figure.
No accuracy, hazard recall or mobility benefit is inferred from processing success.

## Remaining acceptance gates

Actual Phase10 edge/camera smoke: NOT TESTED (no ADB device). An opt-in Linux Astra
runtime test and exact command are supplied. Earlier Phase6–8 hardware results retain
their own source/version/scope. Actual wearable electronics, EN cutoff, four-driver
inventory/profile, BLE security/link performance, independent watchdog, motor onset,
power/thermal/endurance and user studies remain unqualified/deferred. Physical motor
and camera-to-actuation latency fields stay null. Long-duration memory stability is
not established by bounded containers or these short recordings.

The software diagnostic coordinator is ready for the documented lab bring-up.
The complete physical assistive system is not production-qualified. Integration is
an engineering contribution; it establishes neither algorithmic novelty nor a safety
improvement. Prior adverse uncertainty-gating outcomes and all research limitations
remain visible.
