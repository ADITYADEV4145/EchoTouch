# Cable, wireless and sustained-operation protocol

All physical trials below: NOT TESTED in Phase17. Prior physical cable recovery evidence
retains its original Phase6 scope; no new BLE wearing/walking trial is inferred from it.

## Cable inspection and motion matrix

Record exact camera USB cable/hub/connector IDs, lengths, rating, strain relief, routing,
minimum bend radius from cable manufacturer, fixture/assembly photo hashes and baseline
connector play. Inspect insulation, abrasions, conductor exposure, loose sockets and
release path unpowered. Cable must permit cane sweep and emergency handling without
loading fingers/grip, snagging body/clothes or blocking folding/tip action.

| Condition | Measure | Acceptance gate |
|---|---|---|
| Stationary optical clearance and cable slack | Optical frames/IR clearance, all connector/hand envelopes | Actual measured fit, no obstruction |
| Ordinary low-energy fixture sweeps and repeated motion | Excursion/angle/cycles, continuity/events, mount witness displacement | Predeclared non-destructive protocol; no slip/damage or silent data loss |
| Tilt/occlusion/controlled vibration | Frame age, dropout, geometry-invalid evidence, STOP/state timestamps | No unqualified directional cues; calibration remains invalid after motion/slip |
| Bounded cable tension/release | Instrumented force, displacement, connector travel | Force/fixture procedure remains BLOCKED until reviewed |
| Camera unplug/reconnect | Source loss detection, output disabled, restored stream and operator permission | No silent output restoration; independent physical motor-off measurement later |
| Controller reboot/link loss | Central state, MCU expiry, last valid command age | Session/handshake/re-authorization and external output-off proof |

Do not pull connectors by cable, intentionally create a snag on a person, drop the
assembly, load the cane destructively or run vibration/tension tests with guessed loads.

## Wireless reliability report specification

Pairing success is not reliability evidence. Test each actual wrist/carry orientation,
body occlusion, ordinary motion, nearby Bluetooth traffic, signal interruption,
reconnect and controller reboot in separate labeled sessions. No accessibility/mobility
outcome is inferred from these technical trials; human research scope needs review.

Record MCU/radio/firmware, host adapter/BlueZ, peer identity privately, secured link
settings, battery state, distance/orientation and RF conditions. Log unique session +
sequence for each command, host monotonic send/ACK, expiry, retries/refusals, disconnects,
reconnect start/usable handshake, controller boot ID/watchdog events and externally
observed motor onset/off separately. Host ACK latency needs one host clock; MCU timestamps
need independent clock mapping. RSSI is optional/unknown if unsupported.

`phase17.analysis.wireless` analyzes supplied host send/ACK events, rejects sequence
reuse/clock disorder, and separates duplicates, unknown and expired ACKs. ACK fraction
is acknowledged unique commands / unique sends, not link-layer packet delivery or
physical vibration. P50 n>=1/P95 n>=20/P99 n>=100 are descriptive rules only. Sampling
many packets from one session does not create independent wearing-position trials.
Disconnect frequency needs observation duration; reconnect/watchdog/off-latency require
actual paired events/external instruments. None is fabricated from absent records.
Physical BLE result: BLOCKED pending confirmed MCU, four drivers, reviewed power/cutoff
and explicit off-body validation. Existing native/PTY results remain software only.

## Progressive endurance

Proposal stages60,180,300 seconds are tool-supported diagnostic rehearsals, selected
manually after reviewing each preceding result. No automatic escalation. Intended use
and final endurance duration are unknown, so final qualification duration and FPS/P95/
RSS/contact/power limits remain null in `configs/phase17/endurance_plan.json`. They must
be chosen before the physical qualification series; these short stages do not substitute
for that series. Keep failures in the report, resolve causes, rerun with new session IDs.

Use `phase17.session` with schema2 SIMULATION/REPLAY/LIVE_RGB_DIAGNOSTIC, no transport,
activation, dashboard or injected faults. It delegates to the existing Coordinator.
The current runtime caps12000 frames; a faster stream/short recording may end before
requested duration. The report marks incomplete duration FAIL; it cannot claim endurance
merely because runtime exit was successful. Health endpoint tolerance is1.5 sampling
intervals and both scheduled and observed spans are retained. Missing limits/sensors
produce BLOCKED; configured violations/runtime failures produce FAIL. PASS denotes
configured host checks only, never physical qualification.

Collect FPS/frame counts, stage latencies, process RSS, CPU, frequency/temperature,
source disconnects, controller/ACK/watchdog/error events and independent power logs.
The host monitor's RSS excludes isolated detector/logger/OS memory; inspect those PIDs
and system MemAvailable separately for leaks. A two-point RSS change is not a leak.
Compare repeated equal-duration warmed workloads, frame counts and retained allocations
with instrumented process trees before claiming a leak or regression. Use independent
sessions for uncertainty; no frame-wise pseudo-replication or mixed-host optimization claim.
