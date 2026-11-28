# Wearable protocol v3

Preserved interfaces: deployment v1, edge v2 and UNO Linux JSON diagnostics are not
changed or treated as this protocol. v3 requires an explicit HELLO/CAPABILITIES.
CRC detects corruption; it is not authentication. USB is a trusted bench cable;
BLE additionally requires encrypted MITM-protected, bonded communication.

## Forty-byte record

All integers unsigned little-endian; millisecond counters are device monotonic32-bit
with signed modular deadline comparison, horizons≤250ms. Sequence numbers do not
wrap within a session. Host uses a monotonic non-wrapping clock and estimates a
conservative device-offset interval using HELLO round-trip bounds≤50ms.

| Offset | Bytes | Field |
|---:|---:|---|
|0|2|ASCII E9 |
|2|1|Version3 |
|3|1|Opcode |
|4|4|Device ID (FICR word, not a globally unique cryptographic identity) |
|8|8|Boot nonce (hardware RNG on MCU, injected in simulator) |
|16|4|Controller-issued session counter, new on every successful HELLO |
|20|2|Command sequence, increasing1–65535; host renews before65535 |
|22|4|Command expiry or response device clock |
|26|2|Duration ms; CAPS uses firmware version900 (0.9.0) |
|28|1|Pattern ID; button event uses action kind |
|29|1|Motor mask; button event uses button index1/2/both3 |
|30|1|Abstract intensity1–102 for START; zero otherwise |
|31|1|Priority0–2 |
|32|2|START safety flags / response status flags |
|34|4|HELLO challenge / result / fault / button event ID |
|38|2|CRC-16/CCITT-FALSE over bytes0–37, polynomial0x1021, init0xffff, no reflection/xorout |

Request opcodes:1 HELLO,3 START_PATTERN,4 CANCEL_PATTERN,5 STOP_ALL,6 HEARTBEAT,
7 DEVICE_STATUS,12 ENABLE,13 EVENT_ACK. Responses:2 CAPABILITIES,8 BUTTON_EVENT,
9 COMMAND_ACK,10 COMMAND_REJECT,11 FAULT. Local faults disable immediately, appear
in REJECT/status and emit one asynchronous FAULT per changed fault code while
connected. FAULT closes host use; delivery is best effort, never the cutoff mechanism.
Fault status is readable within its session; HELLO clears transient fault state.

HELLO carries random32-bit challenge in value. Device stops first, returns echoed
challenge and fresh device/boot/session, firmware900 and capabilities. It never
enables motors. A replayed HELLO can stop/change a session but cannot reproduce a
previous token or activate output. Requests after negotiation must match all three
identity fields. Session counter exhaustion requires reboot; new boot nonce rejects
previous-boot commands. RNG failure locks the controller out.

Non-START requests have zero pattern/mask/intensity/duration/priority/flags, with
value nonzero only for HELLO/EVENT_ACK. START must use one of five validated table
shapes, a duration no longer than its table maximum, priority0–2 and bounded
intensity. Flag1 is an explicit bench single-channel pulse: pattern1, one-hot mask,
maximum100ms. Unknown flags/fields are rejected and disable output. Response flags:
bit0 dry-run,1 physical-ready,2 enabled,3 fault,4 button-release lockout,5 battery
unknown. Battery percentage/voltage/temperature are not measured by this firmware.

Result values:0 OK,1 DUPLICATE,2 INVALID,3 SESSION,4 STALE,5 LOCKED,6 PRIORITY,
7 DUTY,8 DRIVER,9 SEQUENCE,10 BUSY. Refusals are never successful motor delivery.
ACK means accepted logical execution, not measured physical vibration or recognition.
Response identity, sequence, operation and deadline must match; unexpected/late or
corrupt responses terminate host use and attempt STOP before disconnect.

## Freshness, retries and lifecycle

START/HEARTBEAT require source≤200ms old at host dispatch; expiry is no later than
source+250ms or dispatch+250ms, translated with lower offset bound. Device accepts
future expiry only in(0,250]ms. Heartbeats cannot revive a disabled controller;
ENABLE is explicit. No retained pattern survives reset, disconnect or new HELLO.
Only ENABLE/START/HEARTBEAT can renew the controller lease. Status, event ACK and
cancel do not extend a running pattern past its source deadline. ACK deadline100ms includes dispatch time. Sequence reuse with changed bytes and
old/out-of-order commands disables. Exact accepted duplicates never restart output,
refresh expiry or grant another lease, even after pattern completion. STOP_ALL
bypasses pending traffic and disarms on any CRC-valid v3 STOP, regardless of session
or payload; this intentional safety exception can permit denial of service.

START and ENABLE are never automatically retransmitted. Host exposes at most one
explicit identical-byte retry for status/heartbeat/event ACK/stop within the original
deadline. Client uses conservative close-on-timeout; no automatic reconnect/replay.
A new connection requires a new handshake and enable. Source freshness is not a
side effect of receiving an ACK. Lost STOP still relies on the independent device
expiry and cutoff; software ACK cannot prove a physical stop.

USB CDC115200,8N1 carries raw40-byte records. Parser has a40-byte MCU buffer,
50ms partial deadline, max80 input bytes per loop; invalid frames lock output and
new negotiation is required. Reconnect after a partial frame must allow≥50ms idle
for its discard before retrying a fresh handshake. Host buffer≤80bytes/4responses.

BLE GATT service `b5940009-8f28-4ca4-a87b-e1f465bc2d10`: command000a write-with-response,
status/ACK000b notify, buttons000c notify (same remaining UUID suffix). Each40-byte
record uses three ordered characteristic payloads: A9,fragment_index(0/1/2), then
18/18/4 bytes, giving lengths20/20/6. This fits default ATT MTU23. Missing/reordered,
extra or late fragments invalidate the transaction; no unlimited reassembly buffer.
Reassembly deadline50ms; CRC is verified only for the complete record. Status and
button streams have separate bounded host assemblers. MCU accepts one pending
command, no motor/I²C work in radio callbacks. Physical latency/fragment reliability
remain NOT TESTED.
