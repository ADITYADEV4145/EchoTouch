# Operator-controlled hardware acceptance

**NOT TESTED on a wrist MCU, motor or battery. No flash/actuation authorization has
been given.** Read BOM_AND_ELECTRICAL.md before connecting power. Default firmware is
dry-run. Compile fixtures must never be uploaded. All physical rows below are open.

## Exact next actions

1. Unpowered: physically count XIAO Sense (revision), four actual drivers, four motors,
   mux/buttons, protection/charger/regulator/cutoff/harness. Record part numbers/photos
   privately. At present only two driver packages are supported by evidence; do not
   count the mux as a driver. Do not substitute UNO Q or another XIAO variant.
2. Unpowered: continuity-map buttons/grounds, verify motor labels and connector polarity,
   isolation/pull-ups and shorts. Inspect board schematics. Complete the exact cutoff/
   back-power circuit and current/fuse/cell limits; get an electrical review.
3. When XIAO is present, request explicit approval for a **dry-run USB image only**, with
   motors and battery absent. Confirm selected serial identity/FQBN and clean supply.
   Upload is deliberately not part of this phase's build runner or current commands.
4. Run read-only diagnostics first after the approved flash: handshake/status/buttons/
   reset/unplug; verify every output/cutoff remains off with an external instrument.
5. Only after a reviewed independent cutoff circuit, measured motor voltage/current,
   pinned rated/clamp profile and explicit operator approval: one off-body motor, bounded
   self-test under current-limited bench supply and scope/current probe/accelerometer.
   Keep all other motors disconnected. Stop on any unexpected output/heat/current.
6. Repeat on channels1–3, then independent patterns and STOP/button/watchdog/fault tests.
   Validate the one-boot token/journal under real power interruptions; no remote clear.
   Local token commissioning is a separate explicitly authorized service operation.
7. After wired behavior passes, separately authorize private-passkey provisioning/bonding
   and BLE tests on the actual VENTUNO Linux BlueZ stack. No automatic enable/replay after
   reconnect. Then protected battery/power-path/thermal/endurance and enclosure review.
8. On-body comfort/recognizability/accessibility work follows engineering acceptance and
   appropriate ethics/IRB determination; do not test mobility guidance from these patterns.

## Physical acceptance matrix

| Test | Procedure / required evidence | Current state |
|---|---|---|
| Boot off / self-test | Scope four outputs and cutoff across boot/reset; all driver IDs/config readback | NOT TESTED |
| Motor0,1,2,3 alone | One wired channel per trial, short approved pulse; external current + vibration trace | NOT TESTED |
| Independent patterns | Different IDs/durations/amplitudes on separate channels; verify physical timing/crosstalk | NOT TESTED |
| STOP_ALL / disable / shutdown | Scope command receipt and output/cutoff decay under active worst-case pattern | NOT TESTED |
| Short/long/both/stuck/bounce | Real switches and timestamped events; emergency persists across HELLO/reconnect | NOT TESTED |
| USB unplug | Remove USB while output active; externally time cutoff, not just ACK disappearance | NOT TESTED |
| BLE disconnect/lost packets | Drop link/fragments/ACKs; no unauthorized, stale or duplicate actuation | NOT TESTED |
| MCU reboot | Reboot with pending/active command; new nonce and startup-off, stale packet refused | NOT TESTED |
| Battery/power interruption | Controlled protected supply cuts during token/write/play; journal locked on restart | NOT TESTED |
| Repeated pulses/duty | Freeze request schedule, measure real on-time/current/temperature and refusals | NOT TESTED |
| Firmware continuous/loop lease | Deliberately stall loop/I²C while scoping independent cutoff + watchdog | NOT TESTED |
| Driver faults | Safely simulated missing/failed/reset driver; no dangerous motor short experiment | NOT TESTED |
| Emergency persistence | Power interruption before/during/after emergency save/token consumption | NOT TESTED |
| BLE authentication | Unbonded/wrong-key/revoked/stale-peer control refused on exact stack | NOT TESTED |
| Enclosure/power/accessibility | Strain relief, battery integrity, accessible controls/strap, thermal rise | NOT TESTED |

Record exact firmware/core/host/config hashes, device revision, supply/current limit,
reference clocks/instrument resolution, ambient conditions, raw traces and operator
notes. Keep failures/missing traces; do not replace them with simulator times. Group
trials by session/device; repeated packets are not independent participants.

Measured quantities: command→ACK RTT; command→electrical output and vibration onset;
STOP/fault→physical off time; attempted/acknowledged/applied/observed counts separately;
actual packet-loss evidence, reconnect handshake time, motor waveform/voltage/current,
supply draw, runtime temperature and stability. Each value currently null. An ACK does
not establish any physical response. Set acceptance thresholds before frozen evaluation,
based on actual electrical limits and use requirements, not after inspecting results.
