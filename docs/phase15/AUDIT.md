# Existing-system audit and reuse

Base b56a729. Phase9 already supplied actual XIAO source, USB/Bluefruit implementations,
40-byte CRC/session protocol, buttons, timing/duty core, compile runner and host tools.
Phase10 uses the older native/mock path; Phase14 deliberately withholds real metric
hazards. No new connection from hazards to physical motors is authorized here.

| Existing part | Reuse | Gap addressed |
|---|---|---|
| v1/v2/core and v3 controller/firmware | Preserved unchanged | Shared v3 pattern cannot represent independent concurrent channel timelines |
| v3 field layout/endian/CRC and button structures | Same layout/helpers, v4 byte and separate GATT | New cancel/disable/shutdown/watchdog/status semantics cannot silently change v3 |
| One-in-flight Host | Added default-preserving packet/pattern/firmware/status hooks | v4 subclass, bench-only permission and explicit version checks |
| POSIX SerialLink | Default-preserving framer injection | v4 packets over same bounded real byte I/O |
| BLE security/link | Default-preserving UUID/fragment hooks | Separate v4 endpoint; existing Linux-only security verifier reused |
| NativeLink/Client | Unmodified | Same client/clock/lost-ACK/close interface |
| Phase9 native/PTY runner | Default-preserving factory parameters | v4 benchmark uses same method, not a hardware comparison |
| MCU HAL/config/toolchain | Same pins, strict electrical build gate | Independent RTP amplitudes, status/reset polling, persistent one-boot token and callback-slot ownership |
| v3 button lock | Preserved old behavior | v4 emergency cannot clear through HELLO/reconnect; physical storage path compile checked |

Actual photograph evidence supports four PID1201 motors, at least two PID2305 driver
packages, one PID2717 mux, two buttons. Repeated pictures are not extra drivers.
XIAO/battery/regulator/protection/cutoff and circuit remain unconfirmed. Target VENTUNO Q
is established by Phase13, but no wrist radio/MCU is newly connected or tested.

ACK means controller receipt, not vibration. No physical test, user-recognition result,
BLE radio qualification or approved electrical cutoff follows from this software audit.
