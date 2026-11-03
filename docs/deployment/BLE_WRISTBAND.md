# Four-motor wristband and BLE contract — Phase D prototype v1

**Software-only design.** No BLE radio, motor, driver, battery or firmware has run.
The mock is isolated in `deployment/`; it does not send research scheduler output.
Parameters below are conservative prototype test limits, not validated perceptual,
electrical or safety limits. Hardware must enforce tighter limits where necessary.

## Electrical topology and parts gate

Candidate MCU: an nRF52840 module running a pinned Zephyr/Nordic SDK, with a DK for
bench debugging. [Nordic](https://www.nordicsemi.com/Products/nRF52840) documents
64 MHz Cortex-M4F, 1 MB flash, 256 KB RAM, BLE and TWI/I²C. Exact module/board,
antenna keepout, logic/supply limits, battery charger and accessible controls remain
unselected; a bare SoC is not a protected rechargeable board.

Use four ERM motors, each connected **between OUT+ and OUT− of its own DRV2605L**,
never a GPIO and never ground one bridge output. [TI DRV2605L Rev D](https://www.ti.com/lit/ds/symlink/drv2605l.pdf)
documents 2–5.2 V supply and fixed 7-bit address `0x5A` (8-bit B4/B5 are not API
addresses). Set ERM rather than LRA mode; configure rated/clamp voltage, current/load
limits, library/RTP interpretation and calibration for the selected motor. Supply
range alone does not make a 3 V motor safe on a 4.2 V cell. Firmware must translate
the bounded abstract amplitude into a verified actuator profile.

[TI TCA9548A Rev H](https://www.ti.com/lit/ds/symlink/tca9548a.pdf) supports
1.65–5.5 V, up to 400 kHz and address `0x70 | (A2<<2) | (A1<<1) | A0`.
Tie A0–A2 low for `0x70`; channels 0–3 each isolate one `0x5A` driver. Power-on/reset
deselects all channels. Write **one-hot** `1<<channel`, issue the driver transaction,
then deselect (`0`). Never enable two identical-address channels for a read or
individual write. Serialize the whole select/transaction/deselect sequence. Start
at 100 kHz and verify rise times/ACKs before 400 kHz. Four motor starts are sequential;
no simultaneous-onset guarantee is made.

Proposed logic rail is regulated 3.3 V for MCU/mux/pullups; driver supply is separately
selected for the motor. Check every input threshold, partial-power/backfeed path and
breakout pullup, then calculate pullups from capacitance/rise time/sink limits. Each
isolated segment needs appropriate pullups; parallel breakout resistors can overload
the bus. Add vendor-required local/bulk decoupling, REG capacitors, common ground,
short motor current loops, reset control, diagnostic readback and a driver enable
gate that defaults off with pulldowns. A stuck bus must not prevent driver disable.

Power path: protected rechargeable cell → fused/protected load path → selected
regulators/driver rails. Charger must match chemistry/cell and include suitable
charge termination, temperature supervision and load-sharing behavior. Cell
protection does not replace a charger, fuse or MCU brownout supervision. Battery
capacity, motor stall/startup current, regulator peak current and charger heat are
unverified. Measure four-motor startup and faults before selecting a final BOM.
The physical pause should latch driver-disable independent of Linux/BLE; firmware
debounce and a mode button must not clear that pause remotely.

## GATT v1 (proposed private UUIDs)

Base: `b594xxxx-8f28-4ca4-a87b-e1f465bc2d10` (project-private identifiers).

| Characteristic | UUID prefix | Access | Semantics |
|---|---|---|---|
| Service | b5940001 | Primary | EchoTouch transport |
| Command | b5940002 | Write with response, authorized encrypted bonded link | One fixed 20-byte command, no fragments/backlog |
| ACK | b5940003 | Notify, read | Fixed 20-byte application result with session/sequence/device time |
| Status | b5940004 | Read, notify on change and periodic | Fixed 20-byte status frame; mock exports structured local records only |
| Session | b5940005 | Authenticated read/write | Fresh session/clock handshake; capability/version negotiation before ARM |

Also plan Battery Service `0x180F`/Battery Level `0x2A19` (0–100%) and Device
Information Service with firmware/hardware revisions. Battery millivolts, estimated
percent, low battery and measurement age must be distinguished; percent estimation
requires actual cell characterization. UUIDs/properties are a specification, not
advertised services on a physical device.

Status wire format is `<BBIHHBBBBHHH`: version/state (uint8 each), session (uint32),
last sequence/battery mV (uint16 each), percent/mode/active motor mask/flags (uint8
each), battery sample age ms/fault bits/reserved (uint16 each). Flags: bit 0 sequence
valid, bit 1 local pause, bit 2 battery valid; other bits/reserved zero. Unknown
battery clears its valid flag; age saturates at 65535 ms. This status codec and a
real fuel gauge are not implemented by the command/ACK mock; local JSON is not a
BLE packet. Periodic status is initially proposed at 1 Hz plus state changes,
without delaying command ACKs.

Session request/response proposal: `<BBHQII` (20 bytes): version, kind (request 1,
response 2), capability bitmap, client random nonce uint64, server session uint32,
server monotonic time uint32. Requests set the last two fields zero; responses
echo the nonce and assign a fresh nonzero session. The host records request/response
times, rejects wrong nonce/version/capabilities and maps time using RTT with an
explicit uncertainty bound. Use only on an already authorized encrypted connection;
this nonce is not authentication. No ARM until capabilities and clock mapping are
validated. The mock injects this outcome with `connect`, not a radio handshake.

BLE transport encryption, bonding, authorized peer selection and local accessible
pairing are mandatory for the production design. The mock uses an explicit
`authorized=True` trust flag, **not cryptography**. Real handshake exchange, clock
estimation, persistent bond storage and authenticated session setup remain unimplemented;
do not connect a real transport to this prototype until those are reviewed.

## Command schema (20 bytes, little-endian)

Python format `<BBIHIHBBBBH`. Reserved fields must be zero.

| Offset | Field | Type | Meaning |
|---|---|---|---|
| 0 | version | uint8 | 1 |
| 1 | opcode | uint8 | ARM=1, ALERT=2, STOP=3, HEARTBEAT=4 |
| 2 | session | uint32 | Nonzero fresh identifier from authenticated handshake |
| 6 | sequence | uint16 | Strictly increasing within session; renew before wrap |
| 8 | expires_ms | uint32 | Absolute **wrist** monotonic deadline modulo 2³² |
| 12 | duration_ms | uint16 | ALERT only, 1–300 ms |
| 14 | motor_mask | uint8 | ALERT bits 0–3, nonzero; other bits rejected |
| 15 | amplitude | uint8 | ALERT 1–127, abstract calibrated positive drive request |
| 16 | profile | uint8 | 0 only until an actuator profile is validated |
| 17 | flags | uint8 | 0 |
| 18 | reserved | uint16 | 0 |

All non-ALERT commands require zero duration/mask/amplitude. Expiry must be 1–500 ms
in the future under signed modular difference; STOP is permitted even with an old
sequence/expired deadline in the **current** session because it only disables output.
The pulse ends at `min(now+duration, expires)` so expiry cannot leave an active pulse.
Control messages cannot extend a pulse. A sequence wrap or a reused session is rejected.

ACK format `<BBIHIBBHHH` (20 bytes): version, result code, session, sequence,
device_ms, state, battery_percent, battery_mV, fault_bits, reserved. Codes/states are
defined by enums in `deployment/protocol.py`. Application ACCEPTED means logical
admission, **not confirmed mechanical vibration**. Duplicate accepted commands
return DUPLICATE without restarting/renewing anything. Rejected duplicates retain
their rejection. Older sequence or changed bytes for the same sequence are rejected.
The host matches ACK session/sequence and rejects late ACKs.

## State machine and reliability

`DISCONNECTED → authenticated session → DISARMED → explicit ARM → ARMED`.
Pause/muted mode, battery lockout, timeout or driver fault closes output. Disconnect
immediately disables and clears pending state. Reconnect requires a fresh session,
new clock mapping, fresh source, fresh ARM and new commands. No queued old cue plays.
Physical mode changes disarm; reduced mode caps requested amplitude. Fault recovery
requires explicit local repair/new connect, never repeated automatic ARM loops.

Mock defaults: 500 ms communication lease, 250 ms source-freshness limit, 100 ms ACK
timeout and one exact-payload retry. No more than one outstanding host command;
newer desired cues must be re-evaluated after ACK, not queued. Same payload retry
preserves original expiry and sequence. Missing final ACK causes STOP and disarm.
An ACK confirms an operation, not the continued armed state after a later failure.

Mock also limits each motor to at most 400 ms reserved on-time among pulses ending
in the last 1000 ms (a conservative sliding-window rule), with 50 ms minimum off
time. These values require actuator/perception validation. A new accepted pulse
replaces current outputs, never sums amplitudes. Link heartbeat must originate from
a healthy supervisor, not a transport thread that keeps running after sensor death.

The deterministic mock advances a virtual monotonic clock; its watchdog works only
when ticked. Actual firmware needs a hardware timer/watchdog and default-off enable
path that still functions during task/I²C failure. Simulated stop timing is not a
physical stop bound, ERM coast/braking measurement or RF-loss measurement.

Status design includes link/session, armed/paused/mode, active mask, last accepted
sequence, source-health status on host, battery mV/percent/age, brownout/reset cause,
I²C/driver/thermal faults and firmware/protocol version. Health/state has priority
over proximity. No safe user-recognizable fault pattern has been validated.

## Software acceptance tests before firmware

Cover binary bounds/length/opcode/version/reserved bytes, monotonic clock and wrap,
expired commands and in-flight expiry, sequence reuse/reordering/wrap, duplicate
retries with lost ACKs, link loss and timeout, reconnection/new session, pause/mode,
low battery, I²C failure independent disable, one-hot addressing, duty/off-time,
source silence and delayed ACK. Persist a deterministic mock trace separately from
physical results. No real battery level or motor onset is inferred from that trace.

Reconnect attempts use 250/500/1000/2000/4000/8000 ms bounded exponential backoff
with optional ±20% jitter. The mock tests this policy independently; discovery and
bonding must target the authorized peer, not an arbitrary same-service advertiser.
