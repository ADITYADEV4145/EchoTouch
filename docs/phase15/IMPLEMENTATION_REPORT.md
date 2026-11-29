# Phase15 — independent-channel wearable software

This completes feasible firmware/host/compile work, not a physical wristband qualification.
No board was flashed, motor energized, BLE peer scanned/paired or battery connected.
Current read-only Mac USB discovery returns no child devices; that observation cannot
establish the physical inventory. Missing/unconfirmed XIAO, complete four-driver set,
power/cutoff and assembled harness remain explicit.

## Implementation and reuse

- Actual XIAO Sense sketch at firmware/phase15/wearable, pinned core/FQBN and USB-first
  diagnostic CLI. Default motor power/radio off; physical profile and independent cutoff
  must be reviewed before physical compilation. Native core is the same decision source,
  with injected nonphysical outputs/storage. Firmware reports boot/self-test/driver faults.
- Explicit states and typed v4 commands with the existing40-byte CRC/layout helpers;
  independent channel timelines/amplitudes/priorities/cooldown, bounded patterns and
  conservative aggregate duty accounting. Seven candidate meanings have stable IDs;
  recognition/comfort/directionality have not been evaluated.
- Independent command expiry per channel plus shared source/loop watchdog. One channel's
  fresh command cannot renew another's old source. STOP/DISABLE/emergency override output;
  cancellation can select a pattern ID. Shutdown remains locked until reboot.
- Button debounce/short/long/both/stuck FIFO events; persistent emergency cannot clear
  by handshake/reconnect. Physical storage code consumes a locally provisioned one-boot
  bench token before output permission; missing/unrecognized/storage failure locks. Flash
  atomicity/power-cut behavior is NOT TESTED. No remote provisioning/clear operation.
- Four one-hot mux/DRV RTP channels, initialization/readback and status/reset polling,
  intended independent timer/MCU watchdog cutoff. PID2305 INT is not assumed to be EN;
  cutoff/back-power topology remains unresolved, so no electrical approval is claimed.
- Separate optional secured BLE endpoint, private PIN/MITM/bond checks, atomic bounded
  callback slot, strict fragments/expiry/identity and no automatic PLAY/ENABLE replay.
  Actual pairing/security/radio/VENTUNO BlueZ validation remains open.
- Default-preserving dependency hooks reuse existing Host/framing/SerialLink/BleLink and
  PTY runner; v3 packets/semantics remain separate. Legacy firmware/core and Phase10 real
  hazard permissions remain unchanged. No new production route from perception to motors.

## Verification and preserved failures

Full locked suite: **548 passed,4 hardware skips**, including39 new v4 cases; focused
v4+legacy-v3 suite72 pass. Ruff/format/dependency compatibility, Phase0,1170 historical
comparison runs/936 rows,40-frame native replay/12 faults and30-frame recorded CPU
model replay pass. All five actual target compile checks pass, including expected
physical-build refusal. Exact counts and source hashes are in
[evidence/checks.json](evidence/checks.json) and
[evidence/compile-matrix.json](evidence/compile-matrix.json).
Native and PTY software RTT raw CSV/source package:
[results](../../results/phase15_transport_release/summary.json).
All timing requests are status-only, outputs off,20 warmup+200 measured/path, one Mac
session with uncontrolled load. These are descriptive software samples, not independent
devices/users, optimization evidence, USB latency or electrical/vibration response.
Physical timing/current/power/packet loss/reconnection/journal qualification values
remain null in configs/phase15/hardware_results.json.

Tests exercise concurrent channels/IDs/amplitudes, selective cancellation, corruption/
CRC-valid malformed bounds, stale/wrong identity/session/replay, duty/continuous duration/
wrap, loop/source expiry, driver failure/status reporting, reboot/emergency persistence,
button modes/bounce/queue, lost ACK, explicit reconnect and injected BLE framing/security.
Actual core/MCU compilation does not validate circuitry or haptic perception.

Development failures are retained, not converted to hardware successes. First native
smoke exposed ctypes argument-signature caching; assigning the full signature before
calling fixed constructor flags, with regression coverage. A removed fragment re-export
caused an import error and was corrected explicitly. A test initially assumed both-button
event preceded cancel; FIFO correctly reports cancel then both and now tests both.
Source-changing compilation was correctly invalidated by the hash guard and is not
credited as a release build. Subsequent review added rollover-independent duty history,
terminal shutdown protection, driver-failure rejection and per-channel expiry. Those
are engineering corrections, not claimed experimental superiority.

## Hardware readiness

Offline/native/PTY demonstration and target compile validation are supported. Physical
USB/BLE communication, motor waveforms/cutoff, battery protection, power/thermal/endurance,
enclosure/strain relief and accessibility remain NOT TESTED. Independent cutoff circuitry
and inventory are BLOCKED. No actual firmware is approved for actuation. Real spatial
navigation also remains blocked by Astra depth/calibration, independently of this wristband.

Deliverables: [audit](AUDIT.md), [BOM/wiring/power/diagram](BOM_AND_ELECTRICAL.md),
[protocol/patterns/buttons/security](PROTOCOL_AND_PATTERNS.md),
[reproduction/build/host CLI](REPRODUCE.md),
[exact operator next actions and physical test matrix](BRINGUP_AND_VALIDATION.md).
Next work starts with unpowered inventory/electrical review; flashing and every physical
actuation trial require separate explicit operator approval after the gates are closed.

Compiler footprints (program/global static bytes): usb_dry 56,208/7,588; ble_dry 132,248/14,524; hal_no_actuation 56,416/7,584; storage_compile_only 84,152/11,936. These are compiler reports, not measured runtime heap/stack, power or endurance. Exact receipt: compile-matrix.json.
