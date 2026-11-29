# Wire protocol v4 and pattern semantics

Separate v4 endpoint; v1/v2/v3 remain supported by their existing implementations.
40bytes, little-endian: E9 magic[0:2],version4[2],opcode[3],device u32[4],boot u64[8],
session u32[16],sequence u16[20],device expiry/status-time u32[22],duration u16[26],
pattern u8[28],mask u8[29],amplitude u8[30],priority u8[31],flags u16[32],value u32[34],
CRC16-CCITT-FALSE[38] over first38bytes, seedffff. CRC is error detection, not authentication.

| Opcode | Meaning |
|---:|---|
|1/2|HELLO/CAPABILITIES; challenge echo, MCU boot nonce/new session, firmware ID1500 in duration |
|3|PLAY_PATTERN: selected mask1..15; independent per-channel timeline/amplitude, duration bounded by ID |
|4|CANCEL_PATTERN: value=pattern ID1..7,0=all; cancels matching channel patterns, no lease renewal |
|5|STOP_ALL: cancel outputs and bench permission; CRC-valid stop wins regardless of session/authentication |
|6|HEARTBEAT: fresh host source required; expiry still≤250ms MCU horizon |
|7|GET_STATUS/STATUS: duration=state enum0..6; value=fault code; does not renew permission |
|8/9/10/11|BUTTON_EVENT/ACK/REJECT/FAULT |
|12/13|ENABLE_BENCH_OUTPUT/EVENT_ACK; explicit enable only, no navigation enable opcode |
|14/15/16|DISABLE_OUTPUT/SHUTDOWN/WATCHDOG_EXPIRED |

Aliases retain recognizable API names. Invalid size/version/CRC/opcode/payload, changed
sequence reuse and unauthorized commands stop output. Identity/boot/session match,
strict increasing sequence and signed modular≤250ms deadline checks apply. Identical
last-command duplicates ACK without replay/lease renewal. STOP/DISABLE are deliberately
safe even with stale identity; they cannot enable. Re-handshake before sequence wrap.
Reboot creates a new nonce and no active command survives. Shutdown cannot be undone
by protocol errors or another HELLO; reboot is required and still starts off.

Flags: bit0 dry-run,1 physical-ready (not certified),2 bench permission,3 fault,
4 emergency,5 battery unknown. Reserved response fields checked. ACK reports receipt,
never actual current/vibration. Device ID is an identification field, not attestation.

## States and MCU enforcement

BOOT→SAFE_IDLE→CONNECTED after self-test/HELLO; explicit enable→BENCH_TEST.
ENABLED is reserved and **unreachable** for navigation. STOP/DISABLE→CONNECTED,
disconnect→SAFE_IDLE, failures→FAULT; SHUTDOWN terminal until reboot. No boot/HELLO/
button/status/reconnect path plays a motor. Driver/NVM failures can be permanent.
Four channels enforce their own starts/durations/priorities and200ms cooldown. A
multi-channel request is atomic: no partial acceptance on one channel's refusal.
Aggregate held-output time is charged conservatively in a1000slot ring, capped400ms;
continuous-on≤150ms, amplitude1..102 RTP counts (not a calibrated percentage), source
lease≤250ms, active loop gap>20ms disables. Accounting stays bounded≤1000iterations
and does not reset through HELLO. Gaps/rollover violations fail closed. Real jitter,
I²C stall cutoff, TIMER4≈20ms mechanism and MCU WDT≈500ms require external HIL timing.

## Initial library — not perceptually validated

| ID | Candidate meaning | Default mask | Maximum ms | Shape |
|---:|---|---:|---:|---|
|1|Left|1|150|Single pulse |
|2|Right|8|150|Single pulse |
|3|Front/center|6|150|Single pulse |
|4|High-priority attention|15|240|80on/80off/80on |
|5|Guidance unavailable|15|200|Three40ms pulses separated by40ms |
|6|System ready|6|120|40on/40off/40on |
|7|User-requested status|15|40|Single short pulse |

Shorter requested durations truncate; cancellation stops immediately in controller
logic, subject to unmeasured hardware delay. Priority0..2 determines preemption only
on overlapping selected channels; equal/lower priority refused. Different channels
can play different IDs/durations/amplitudes concurrently. Defaults are candidate
placement mappings, not established user directions. No automatic startup/status
vibration. UI/controller READY and GUIDANCE_UNAVAILABLE must never imply safe travel.

## Buttons and persistent emergency

Active-low30ms debounce; status short release emits event1; cancel press event2 stops;
≥800ms either-button long event3, both event4,≥5000ms stuck event5 stop and latch.
A both press also reports its cancel transition first. Eight-event bounded FIFO,
unique IDs, three delivery attempts100ms apart; overflow/undelivered events fault.
Buttons never enable or clear the emergency latch. HELLO/reconnect cannot clear it.

Physical storage uses a two-byte journal E4,1=locked. Missing/unrecognized/read/write failure
locks/faults. An independently authorized LOCAL commissioning operation may provision
E4,0 as a one-boot bench token; firmware consumes it to E4,1 and verifies readback BEFORE
allowing that boot's bench permission. Thus later reboot starts locked even if power
was lost before an emergency write. No remote clear/provision command exists. The
storage compile fixture checks actual APIs; native tests inject persistence. Real
flash atomicity/endurance/power-loss behavior remains NOT TESTED; independent fail-off
hardware is still necessary. Never flash the storage compile fixture.

USB control assumes a trusted, physically controlled bench cable/host; CRC/device IDs
do not authenticate a hostile USB endpoint. Interactive CLI approval is a host workflow,
not a cryptographic hardware-presence guarantee. The MCU independently enforces its
bench-token/emergency/output bounds. No general hostile-host security certification.

## BLE boundary

Service b5940015-8f28-4ca4-a87b-e1f465bc2d10; command0016,status0017,button0018 same suffix.
20/20/6-byte ordered fragments use A9,index then≤18bytes payload,50ms total bound,
one pending packet, bounded host queues. Callback/loop slot has a nonblocking atomic
try-lock; contention faults instead of overwriting pending bytes. Actual RTOS/radio
stress remains untested. USB and BLE share the controller, with one owner and explicit
HELLO ownership change while stopping output. Loss removes permission; reconnect never
replays PLAY/ENABLE.

BLE off by default; private per-device passkey, encrypted MITM GATT and secured/bonded
connection checks. Host requires exact peer/device plus Linux BlueZ Paired/Trusted/
Connected verification. macOS/Windows physical control fails closed. OS bonding alone,
CRC or advertising name cannot authenticate control. Provisioning/bond revocation is a
separate approved operation. See retained Phase9 BLE_SECURITY.md. No pairing, radio
scan or physical connection was performed here. RSSI/battery are unknown; ACK/timeout/
identity logs are software diagnostics, not measured packet loss or radio quality.
