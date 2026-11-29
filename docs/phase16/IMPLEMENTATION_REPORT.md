# Phase16 — existing runtime integration

Extended the existing Coordinator behind `echotouch.run --runtime-config`; no unrelated
runtime was introduced. Schema1/old firmware/results remain compatible. Schema2 brings
seven explicit modes, v4 controller adapters, delivery isolation, independently scheduled
safety monitoring, causal telemetry, source-bound replay and operator bench workflows.
**New hardware validation was deferred by the user. No board deployment, camera capture,
MCU flash, motor energization, pairing or service installation was performed.**

## What changed

Acquisition remains the existing identity-checked RGBStream/latest queue; inference
remains the pinned isolated model; tracking/scene/risk/scheduling remain LivePipeline/
RGBScene/HazardEngine. Camera reads and processing run as one-at-a-time awaited worker
calls, leaving the event loop available to supervisor/transport. The owned delivery
queue has bounded residence/capacity, current permission/freshness checks, serialized
heartbeats and native v4 ACK/refusal feedback. Source/calibration/controller faults
revoke operator authorization; recovery never silently resumes output.

The authoritative supervisor adds READY_FOR_BENCH/BENCH_ACTIVE and explicit warning/
emergency/evidence inputs. Guidance remains impossible even with fabricated healthy
booleans or JSON profiles. Missing live RGB-D capability is rejected before attempting
the known-failing SDK. Real/recorded legacy depth is normalized only for validity
inspection; missing source/clock/mask/mount/physical calibration is explicit and metric
distance remains null. No bounding-box/image-size substitute or new risk model.

The existing entrypoint supports default read-only physical diagnostics and separate,
explicit single-motor haptic bench actions. Real actions require exact device/ready-clear
status, electrical-review flag and bounded interactive TTY confirmation, followed by a
fresh handshake and STOP in finally. `--activate` stays native-only. The physical path
was tested with virtual pins/declared capability fixtures, not a physical device. The
service wrapper accepts only unactivated live RGB with transport none; template uninstalled.

Causal ledgers bind frame/source/age/model/tracks/raw confidence/depth/hazard/decision/
suppression/intent/command/delivery status. Actual T1–T7 host boundaries are labeled;
recorded event clocks are not mixed with host elapsed time and T8 stays null. Input,
policy/method, operator state and feedback equality are checked separately from abstract
patterns/priorities/expiry/refusals. Different inputs cannot pass solely because both
produce empty decisions. Reference files and detection-replay records now have bounded
streaming reads. Existing log backpressure/deadline/fault behavior is preserved.

## Evidence

- Full locked suite: **592 passed,4 hardware skips**, including actual loopback test.
 44 added integration tests. Ruff/format and dependency compatibility pass.
- Reproducible same-input native run:40 frames,3 pattern ACKs, queue high-water1/pending0.
 Exact abstract/input/policy/operator/feedback replay comparison passes. Native callbacks
 are nonphysical. Heartbeats/status are separate from pattern-delivery counts.
- Seventeen scripted fault/config controls pass; actual native stale/duplicate/reset/
 disconnect/missed-ACK behavior is distinguished from simulated camera/resource/stop
 flags. Additional tests exercise real bounded queue saturation,300ms blocked processing,
 real subprocess SIGTERM, guarded bench workflow and sparse-clock/percentile checks.
 These are software mechanisms, not camera unplug, host exhaustion or motor fault trials.
- Actual pinned CPU replay:30 real TUM RGB-D pairs,198 detection and351 track observations,
 zero qualified metric commands. No real hazard labels or independent physical distance
 truth; no accuracy/mobility inference from these counts. The host supervisor runs during
 this processing. Full real semantic traces remain private.
- Historical Phase0/1170 comparisons/936 rows and legacy40-frame/12-fault replay are
 checked separately; older adverse research results were not edited.

Exact receipts/source hashes: [evidence/checks.json](evidence/checks.json).
[Public synthetic evidence](../../results/phase16_software_release/summary.json) and
[analysis CSV/figure](../../results/phase16_analysis/report.json) retain their scope.
Latency figure shows same-host recorded computation only. P99 is null for n<100;3
native pattern ACKs cannot support a reliable tail estimate or camera-to-vibration metric.
One host/session/recording and concurrent load do not support optimization, independence,
confidence intervals or scientific superiority claims.

Development failures remain documented: first v4 integration omitted queued heartbeats
and hit the MCU lease (correctly refused); the bounded worker now renews only from fresh
frames. Fault tests exposed retained operator permission after temporary depth/calibration
loss; this was fixed, not relabeled successful. A slow-pipeline test stub omitted mandatory
RGB metadata and was corrected. A test referenced an absent decode import; fixed without
changing the capacity assertion. Analysis-only changes/source packaging are separately
identified; no experiment is claimed to have run a future clean Git commit.

## Readiness and next work

Ready for offline/native/recorded software demonstration and controlled tool rehearsal.
Fresh VENTUNO live RGB, real RGB-D, physical controller/cutoff/latency/power/thermal/
endurance and user/accessibility acceptance remain NOT TESTED/BLOCKED. The initial ADB
attempt could not start its daemon due to sandbox permission; it did not establish board
absence. User deferred further hardware work, so no retry/deployment was attempted.

Next: perform the documented read-only target readiness/live RGB run in a reviewed
workspace; resolve actual Astra depth with causal driver evidence; independently qualify
metrology; verify the wristband inventory/circuit/firmware and supervised motor behavior.
Only then consider a separately reviewed guidance qualification implementation. Current
physical guidance remains unavailable, not merely disabled by a changeable default.

Details: [audit](AUDIT.md), [modes/safety/timing](MODES_SAFETY_AND_TIMING.md),
[launch/reproduce/deploy](REPRODUCE_AND_DEPLOY.md), [hardware matrix](HARDWARE_ACCEPTANCE.md).
