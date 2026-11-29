# Phase15 — wearable firmware and bench acceptance

Base b56a729, clean. Read user directive, master/progress and Phase9 implementation.
Reuse existing POSIX SerialLink/BLE authenticated link,40-byte field layout/CRC helpers,
MCU board/core/pins, one-in-flight host conventions and compile runner patterns.
Preserve all v1/v2/v3 interfaces/results. New v4 endpoint isolates changed semantics.

Acceptance before implementation:
- Four independent MCU channel timelines with per-channel priority/cooldown/amplitude,
  bounded patterns, aggregate duty and continuous-on limits, freshness/lease/gap watchdog.
- Explicit BOOT/SAFE_IDLE/CONNECTED/BENCH_TEST/ENABLED/FAULT/SHUTDOWN; no autonomous
  navigation enable. HELLO/reconnect cannot clear emergency latch. All reboot paths off.
- Typed version4 commands/ACK/reject/fault/button/status/watchdog, boot/session/sequence
  binding, duplicate/changed-packet/version/CRC/expiry guards; STOP_ALL always cancels.
- Persistent emergency-store interface; invalid/missing persistence fails closed. Real
  storage/power-cut behavior remains hardware NOT TESTED. No remote clear operation.
- Compile actual XIAO sketch USB-first, optional secured/bonded/MITM BLE; no upload or
  actual scan/connect/motor actuation. Wired/BLE share tested parser/state machine.
- Reuse electrical inventory evidence without multiplying packages/photos. MCU/battery/
  charger/regulator/protection/cutoff not assumed present. PID2305 EN not exposed in
  manufacturer pinout; no approved independent cutoff circuit yet. Physical build blocked.
- Add deterministic native/PTY/BLE fault tests, reproducible numeric artifacts, actual
  cross-compile receipts when toolchain exists. ACK means receipt only. Physical metrics
  remain null. Full locked pytest/Ruff/format, historical/affected replays, docs/progress.
- Commit/push under user's configured identity, no AI authorship. No hardware flashing,
  circuit energization, pairing/provisioning or physical test without explicit approval.
