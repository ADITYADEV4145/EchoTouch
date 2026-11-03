# Wristband v2 contract and controller handoff

Status: native C++ logic and injected I²C/GATT tested; physical firmware unbuilt.
No BLE controller is approved. The old nRF52840 candidate remains a proposal, not
supplied hardware. Required decision: actual MCU model/revision, BLE stack/security,
RAM/flash, I²C pins, independent timer, hard-disable GPIO/circuit, battery sensing,
button wiring/debounce and protected supply. UNO Q retains its development role.

## Five patterns

Motor indices are logical; wrist orientation/recognition is not validated.

| ID / name | Motor mask | On intervals after start | Priority | Meaning |
|---|---|---|---|---|
| 1 left_obstacle | 0x1 (0) | 0–150 ms | 1 | Left spatial evidence |
| 2 right_obstacle | 0x8 (3) | 0–150 ms | 1 | Right spatial evidence |
| 3 ahead_obstruction | 0x6 (1,2) | 0–150 ms | 2 | Ahead spatial evidence |
| 4 approaching_event | 0x9 (0,3) | 0–80, 160–240 ms | 3 | Supported approaching event |
| 5 perception_unavailable | 0xF (all) | 0–80, 160–240 ms | 4 | Perception unavailable |

Native fixed-duration v2 preserves default timing; duration customization is not
negotiated. Higher priority interrupts and cancels remaining old pulses. Equal or
lower priority is rejected while active. Same-time arbitration occurs on the host.
Amplitude codes are signed positive RTP 1..102 (≤80% of signed full scale), not
measured force. The moving-camera replay sends the existing 0.5 preference as code
63; nominal 0.6 is code76. Actual voltage depends on a verified motor profile.
No claim of pattern discriminability or accessibility effectiveness is made.

## GATT and security

Private base: `b594xxxx-8f28-4ca4-a87b-e1f465bc2d10`.

| xxxx | Role | Access |
|---|---|---|
| 0001 | EchoTouch service | Discoverable identifier, not proof of identity |
| 0002 | Command | Write with response, 20-byte v2 packet |
| 0003 | ACK | Notify/read, 20-byte v2 ACK |
| 0004 | Status | Read/notify, versioned 20-byte status proposed below |
| 0005 | Session | Authenticated write request/read response, 20 bytes |

Require encrypted bonded access, provisioned device identity, authorized host and
supported service/characteristic versions before arming. UUID/MAC, is_connected and
a nonce alone are not authentication. The fake security callback is injected test
trust. Actual Linux/BlueZ bond/encryption evidence and peripheral enforcement are
unimplemented hardware gates. Do not silently permit unauthenticated fallback.
Standard Battery Service 180F/2A19 and Device Information revisions are proposed
board interfaces; neither exists physically here.

Session `<BBHQII>`: version2, kind1(request)/2(response), capability bits (bit0
patterns, bit1 watchdog), nonce u64, session u32, device_ms u32. Request uses zero
session/time. Response echoes nonce and supplies fresh nonzero session. Host rejects
incompatible capabilities, nonce mismatch and round-trip >50 ms. Device clock offset
is bounded by `[device_ms-host_receive, device_ms-host_send]`; expiry uses the lower
bound and ACK acceptance checks the upper bound. Real timestamp-wrap/reboot clock
negotiation remains a board-layer gate; never reuse a cached mapping after reconnect.

Sessions must increase within a controller lifetime; renew before 16-bit command
sequence wrap. Board firmware must provision session freshness across boot/reset
and avoid replay across bonded reconnects, using its actual security/entropy/storage
facilities. Neither durable storage nor random-number hardware is silently assumed.
Native tests reject the current and earlier session IDs. v1 packets are rejected by
the v2 core; existing v1 Python protocol/mock remain untouched.

Command `<BBIHIHBBBBH>` (20 bytes, little endian): version2, op (ARM1, ALERT2,
STOP3, HEARTBEAT4), session u32, sequence u16, expiry device_ms u32, reserved u16=0,
reserved mask u8=0, amplitude u8, pattern ID u8, flags=0, reserved u16=0. Non-alert
commands require zero amplitude/pattern. Expiry must be strictly future and ≤250 ms;
ALERT lifetime also cannot exceed source-capture validity. Only exact last-command
retransmission is a duplicate; modified/reordered sequence is rejected. Duplicates
do not restart output or refresh expiry. Current-session STOP is honored regardless
of old sequence/expiry to fail quiet; wrong-session STOP is rejected.

ACK `<BBIHIBBHHH>`: version2, result, session, seq, device_ms, state, battery_percent,
battery_mv, faults, reserved0. Results preserve v1 codes: accepted0, duplicate1,
invalid2, wrong_session3, stale4, paused5, low_battery6, out_of_order7, needs_arm8,
rate_limited9, driver_fault10. Native core supplies result/state; mock battery
100%/4000mV is a fixture, not sensor output. Result9 is explicitly **unactuated**,
with fresh-source heartbeat permitted; other rejection/fault ACKs fail closed.

Tested status codec layout `<BBIHHBBBBHHH>` is version, state, session, last seq, battery mV,
percent, mode, active mask, flags, battery age ms, faults, reserved. Flags: bit0
sequence valid, bit1 local pause, bit2 battery valid. Board must mark unknown/stale
battery rather than claim a measured value. The Python status codec rejects invalid fields and treats battery ages over1000ms
as stale. ADC conversion and the periodic peripheral status producer remain
controller implementation tasks; this codec does not constitute physical battery reporting.

## State and deadline handling

Disconnected→secure connection/version/session→disarmed→ARM→armed. Local pause,
low battery, expiry, host silence or STOP disarms; local resume does not auto-arm.
Driver fault latches through disconnect and requires controlled local reset, not
radio recovery. Connection loss disables all motors, discards pending commands and
requires a fresh session/clock handshake and fresh source before rearm. Use bounded
backoff (existing `deployment.mock.ReconnectPolicy`), not queued replay of old alerts.

Host has one pending command and 100 ms ACK deadline. Source age is checked again
in the ACK callback, even if the watchdog has not ticked. On failure send STOP,
disconnect, and rely on the independently running controller lease if STOP is lost.
Native core has a 500 ms host lease and at most 250 ms command expiry; silence stops
at the earlier applicable deadline. Tick must be driven independently on a real MCU.
A 400 ms rolling 1000 ms aggregate motor-on cap uses fixed 1000-byte storage.
Priority cannot bypass duty/expiry limits. These are conservative engineering
limits for simulation, not established human comfort/medical limits.

## Electrical HAL and missing circuitry

Official [DRV2605L datasheet](https://www.ti.com/lit/ds/symlink/drv2605l.pdf):
2–5.2 V supply, fixed address0x5A. Four devices need isolated mux channels.
[TCA9548A datasheet](https://www.ti.com/lit/ds/symlink/tca9548a.pdf): supply
1.65–5.5 V, address0x70..0x77 according to straps, ≤400kHz. Straps/pull-ups/logic
levels must be checked on actual boards; no final wire/pin assignment is supplied.

HAL selects one channel, programs rated voltage0x16/clamp0x17 from a **verified**
motor-specific profile, clears LRA bit7 in feedback0x1A, configures signed RTP and
ERM open-loop in Control3 **0x1D**, sets mode0x01=5 and writes RTP0x02. It reads
status0x00 fault bits and deselects channels after access. It never programs OTP.
Register values in tests are invented test fixtures, not electrical recommendations.

EN shutdown must be validated: a shared EN re-enable may expose stale RTP values
before sequential writes complete. Hardware initialization therefore defaults to
blocked and requires an independent electrical approval plus motor part/evidence.
The approval flag is a software gate, not proof. Do not attach real motors until
startup, reset, stuck-bus and brownout output have been observed electrically.
Protected battery, charging/regulation, hard power isolation, current limits, pull-ups,
EN/reset behavior and two accessible debounced buttons are additional design items.
No bill of materials is represented as already supplied or verified.
