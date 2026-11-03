# UNO Q diagnostic protocol v1

Transport: official USB/ADB duplex `shell -T`, Python3 stdio JSONL; one outstanding
request, maximum command line 4096 bytes, bounded response buffer8192 bytes and
maximum response line4096. Not compatible with or a replacement for existing BLEv2.
Service readiness is a JSON event, followed by explicit hello negotiation.

Hello: `{"protocol":"echotouch.uno","version":1,"op":"hello","nonce":"32-hex"}`.
Response echoes nonce, supplies session, device monotonic milliseconds, board
identity, physical_ready=false, and virtual state. The host checks exact UNO Q
identity, protocol/version, session length and round-trip clock bracket≤100ms.
A local process fixture reports unverified_host and is rejected by the real client.

Other requests carry protocol/version/session, increasing integer `seq`, `op`,
`mode:"virtual"`, and `expires_ms` in the negotiated device clock. Operations are
arm, pattern, heartbeat, status and stop. Pattern names reuse the exact existing
five-pattern vocabulary. Equal/lower priority cannot interrupt an active pattern.
Responses include result, session/seq, state, device_ms and measured processing_ns.
Accepted results, duplicate, priority_suppressed and stopped are interpreted
explicitly; unknown or late/mismatched responses close the host connection.

Exact duplicates return current state without restarting the pattern. Changed
content at the same sequence is rejected. Previous sessions and reordered commands
are rejected. Stop always clears output for a matching session. Arm is explicit;
commands cannot enable physical mode. A new hello clears armed/pattern state.

Source freshness:250ms from capture, not after inference. Host watchdog checks
source age and closes stale links; ACK deadline100ms. Device command expiry is at
most250ms ahead, plus a500ms lease; the earlier bound stops virtual output. A
10ms input poll enforces expiry even during partial JSON input. Reconnection
requires a new process/transport and handshake; no automatic actuation replay.

This is a **virtual-only Linux service**: no GPIO/I²C library is imported and
physical_output is always false. It does not implement/claim an MCU interrupt
watchdog, electrical cutoff, BLE security or a physical duty controller. OS/process
stalls cannot be bounded by these tests. Future MCU integration must preserve a
separate independent timeout and reuse the validated controller/duty rules; do not
turn this diagnostic service into a GPIO driver by setting a flag.
