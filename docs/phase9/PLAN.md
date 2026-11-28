# Phase 9 plan and pre-implementation acceptance

Start40a5777, clean repository. Preserve Phase8's338-test baseline, A/B/C and
all earlier wire versions. No MCU is flashed, no GPIO/driver is energized without
explicit operator authorization and electrical validation. XIAO availability and
four-driver inventory remain unconfirmed; do not infer them from the edge board.

Audit: legacy firmware/core/wrist.cpp implements native v2 five-pattern timing,
watchdog and conservative aggregate duty; edge/wire.py and transport.py provide
v2/ACK/security boundaries; deployment/mock.py has one-hot mux and v1 controller;
uno.py/uno_service.py are Linux virtual diagnostics, not USB MCU firmware.
Reuse those contracts/helpers where compatible. A new negotiated v3 is required
for device boot identity, CRC framing, buttons and explicit arbitrary motor masks;
never reinterpret legacy20-byte records silently.

Acceptance before major changes:
- Fixed-size bounded CRC protocol, matching host/MCU test vectors, endian/limits,
  session/boot/sequence/freshness; invalid packets stop and lock out.
- Reuse existing native pattern timing and duty core through an explicit extension;
  preserve v2 tests/default behavior. New v3 hardware wrapper, default dry-run build.
- Four one-hot mux channels0–3 at0x5a, explicit EN cutoff, rated-motor profile
  unavailable by default; compile fail/lockout when electrical gate unconfigured.
- Nonblocking main loop, bounded queues/parser, independent watchdog, shutdown,
  duration/duty/priority/dedup, cancellation and startup lockout. No network callback
  controls I2C directly. Physical timing independently NOT TESTED.
- Two active-low debounced buttons, status/cancel/long-disable, both-press lockout,
  event IDs/ACK and bounded retries; no button enables motors.
- Same host API for native simulator, USB CDC and optional secure BLE; no arbitrary
  nearby pairing or automatic reconnect/replay/enable. Physical diagnostics read-only
  unless operator explicitly enables a bench-test session.
- Native tests, full locked pytest/Ruff/format, Phase0/historical replay; actual
  target compile if toolchain obtainable, otherwise explicit NOT TESTED.
- Simulated timing separate from measured software/actual transport. No invented
  serial, BLE, motor, battery, power or safety figures. Preserve all negative results.
- Stage reports, wiring, procedures, progress; human-identity commit/push; no AI author.
