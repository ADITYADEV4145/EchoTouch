# Physical build, maintenance and risk register

Physical build acceptance is BLOCKED. These are staged instructions and records, not
an assertion that an assembled prototype has passed. Preserve the conventional cane.

## Build order

1. Inventory actual PCB/camera revisions, four separate motors, driver count, mux,
   buttons and cable/connector labels. Record current identity evidence; do not count
   repeated photos twice. Confirm missing MCU/two additional drivers/power/cutoff parts.
2. With supplies removed, measure cane/camera/hand/cable/enclosure envelopes and masses;
   complete the mechanical record. Prepare dimensioned CAD only from actual geometry.
   Validate tool access, optical clearance, connector/cable travel and fan airflow by
   CAD/physical fit before claiming an enclosure fits. No STL is manufactured here.
3. Review exact power/charge/rail/cutoff schematic, wiring, polarity and back-power
   behavior. Check continuity/shorts unpowered, button contact pairs and 3.3V pull-ups.
   Verify connectors and independent physical isolation; keep exposed H-bridge wiring
   insulated. Existing Phase15 candidate map is not an approved power schematic.
4. Start compute/camera diagnostics using the existing validated supply arrangement.
   Record identity/OS/USB/profile/model/hash and inspect thermal/fan behavior. Keep
   guidance unavailable. Resolve Astra depth-open failure before metrology claims.
5. Rehearse controller status/dry-run with motors absent before separately authorized
   off-body single-motor current-limited tests. Physical firmware/bench gates remain
   Phase15/16 procedures; this run flashes nothing and powers no motors.
6. Only after those pass: reviewed four-channel output, independent cutoff/watchdog,
   BLE loss/recovery and energy/thermal instrumentation. Use externally observed motor
   states; software ACK is insufficient. Battery work follows actual supplier/schematic
   review; no arbitrary pack is selected.
7. Validate unoccupied fixture motion/cable/optics first, then separately reviewed
   handling. No participant relies on this prototype for navigation. Formal human
   research requires institutional ethics determination and collaborator involvement.

Each stage gets device/assembly IDs, source/config hashes, instruments and calibration,
operator/date/ambient, procedure revision, preconditions, raw data hashes, anomalies,
PASS/FAIL/BLOCKED and reviewer notes. A preceding BLOCKED/FAIL forbids stage escalation.
Keep recordings/identifiable footage and serials/peer identifiers private.

## Maintenance and service

Before each session: inspect conventional cane function, tip/grip/folding joints,
mount witness marks and locked angle, cable/strain relief, insulation, connectors,
fan/vents and accessible stop/power controls. Confirm batteries/supplies show no damage,
swelling/leakage or abnormal heat. Confirm correct profile/firmware, status and sensor
freshness. Unknown assembly state means no actuation/guidance.

After each session: stop runtime, confirm output off independently when hardware exists,
complete orderly host shutdown, isolate power and then service. Record wear/slip/
thermal/reset/disconnect events. Do not retighten or replace parts without recording the
failure. Mount adjustment/replacement, impact or camera change invalidates corresponding
calibration; rerun qualification. Replacement cables/power/fan/firmware require affected
regression and physical tests. Store clean/dry per actual component instructions;
no waterproofing or cleaning-chemical compatibility is established. Maintenance periods
and retirement cycles remain TBD from actual use/wear, not guessed lifetimes.

## Prioritized risk register

Severity is qualitative engineering triage, not a calculated occurrence probability.
All physical mitigations below require measurement; software controls do not close them.

| ID / priority | Hazard and evidence | Control / verification | Current gate |
|---|---|---|---|
| R1 critical | Cane grip/sweep/tip/emergency handling obstructed; no actual fit data | Separate carried compute, measured hand/cane envelope, unoccupied fixture then reviewed handling | BLOCKED |
| R2 critical | Wrong voltage/polarity or cell/USB backfeed; no approved supply/cutoff assembly | Exact power schematic, supplier documents, keyed connectors, unpowered checks, limited bench and external cutoff | BLOCKED |
| R3 critical | Motors persist after host/I²C/radio failure; no waveform proof | Independent energy isolation plus MCU TTL/watchdog; instrument loss/reset/stall/output-off externally | BLOCKED |
| R4 high | Camera/USB loss silently retains output | Existing source freshness/permission revocation, configured monitor faults, physical unplug/recovery on new assembly | Software controls PASS; physical NOT TESTED |
| R5 high | Fan blockage/enclosure/contact overheating; no surface/ambient data | Preserve stock cooling, mapped sensors and reviewed limits, independent case/ambient probes and equal-workload tests | BLOCKED |
| R6 high | Cable snag, abrasion, unintended cane force/connector damage | Measured slack/retention/release, protected routing, bounded unoccupied-fixture tests | BLOCKED |
| R7 high | Mount slips; wrong angle/depth creates misleading metric cue | Witness marks, repeat installation measurements and Phase14 invalidation; no motion compensation claim | BLOCKED; guidance unavailable |
| R8 high | BLE loss/reboot/expired or duplicated command | Session/CRC/TTL/ACK/watchdog/native tests; actual body/RF/reconnect trials and motor proof | Software only; physical BLOCKED |
| R9 high | False healthy state from unknown/stale sensor or wrong units | Exact labels, bounded reads, unknown values, mandatory-sensor BLOCKED and stale sampler FAULT | Fixture tests; target mapping NOT TESTED |
| R10 medium | Backlog/memory/log saturation during sustained load | Existing bounded queues/writer and limits; target process-tree/endurance tracing, incomplete-run FAIL | Software controls; target NOT TESTED |
| R11 high | Confusing/excessive cues or inaccessible control | Existing duty/scheduler limits, accessible control design with collaborators, recognition/fatigue evaluation under reviewed protocol | Participant evidence absent |

No residual-risk acceptance, mechanical safety certification, BLE reliability, battery
runtime or mobility benefit is established. No destructive testing is authorized.
