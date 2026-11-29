# Phase 13 — Astra depth forensic audit and qualification plan

Base9a05f13; clean repository. Read new driver directive, Phase5 bring-up, Phase11
sensor API and Phase12 progress. The267+2 test count in the directive is historical;
current locally verified baseline452+4, remote450+6 with private assets absent.
Re-run relevant checks rather than inherit PASS. Current fresh ADB has0 devices;
no relevant configured SSH alias and named SDK workspace absent on this Mac.
Hardware access requested; continue independent software/evidence work meanwhile.

Acceptance before implementation:
- Preserve production camera API/working RGB and scientific results, no hardware
  substitution, firmware flashing, descriptor edits, global library/kernel changes,
  blind binary patches or repeated identical failed initialization.
- Inspect saved evidence/vendor headers and official sources. Separate facts from
  likely transport/driver hypotheses. Missing bulk-OUT alone cannot prove root cause
  without complete alternate-setting descriptors and actual control-path evidence.
- Add an isolated diagnostic target reusing exact-device bridge conventions. Persist
  granular events before every blocking operation, with bounded parent deadlines:
  enumerated/opened/created/started/valid-frame distinct; DEPTH_VALIDATED unreachable
  from pixels alone without independent known-distance/unit/calibration evidence.
- Depth reads validate dimensions/stride/buffer/format/units/invalid values/timestamps;
  only numeric statistics, no RGB/depth images in public package. Capture no fabricated
  fallback; sensor failure/timeout explicit and cleanup observable. Production physical
  guidance stays disabled. Reuse existing sensor/schema contracts where possible.
- Provide read-only USB/sysfs/all-interface descriptor/dependency/architecture inventory,
  hashes and exact commands; SDK loading/streaming separately explicit and bounded.
  Block changed identity, unsupported host/architecture/library metadata, repeat trials
  without new evidence. Native open/close hangs cannot block the supervisor indefinitely.
- Tests exercise real C++ diagnostic code via a simulated OpenNI ABI plus parent kill,
  device/mode mismatch, corrupt frames/dropout, never hardware-qualified by unit tests.
- Research official alternatives with source/version/architecture/units/calibration/
  latency/power/mount evidence gaps. Generic ARM64 support != demonstrated VENTUNO Q.
  No purchase/replacement and no invented compatibility or physical performance.
- Vendor support package stores minimal redacted evidence/provenance and concrete
  questions; do not send it automatically. All current hardware gates NOT TESTED/BLOCKED
  without genuine receipts. Document each proposed experiment's rollback/risk/criteria.
- Locked full pytest/Ruff/format +Phase0/historical and affected depth/RGB replay,
  exact source/evidence reports, progress/limitations/README, human-identity commit/push.

Connected-target amendment, before any SDK execution: ADB now exposes the user-connected
VENTUNO Q; original checkout bc6e599 is clean and will remain unchanged. Actual kernel
6.8.0-1089-qcom differs from saved6.8.0-1078-qcom. Full current depth descriptors have
bulk IN81/82 and no bulk OUT01 in any captured alternate; saved same-run log nevertheless
contains a successful FW5.8.22 response after that missing-endpoint line. Do not claim
missingOUT is conclusively causal. Both SDK components are verified ELF64/AArch64.
USB raw nodes are not writable by arduino; root previously failed on old kernel.
One fresh, bounded privileged diagnostic on the new kernel is justified as a
kernel/transport comparison, not a repeat based only on reconnect. Use private copied
runtime, exact hashes,35–45s outer timeout, no persistent properties/firmware/global
libraries/udev changes, no haptics. If it fails identically, stop this profile and
proceed to genuinely different supported driver investigation/vendor evidence.
