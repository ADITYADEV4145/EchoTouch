# Security, privacy and mobility gates

## Software controls and remaining risks

- BLE: preserve Phase9 secured/bonded/MITM GATT and exact-peer BlueZ checks, no implicit
  connect/enable/START replay. Tests use native/fake links. Actual pairing, key lifecycle,
  revocation, radio loss and authentication resistance remain NOT TESTED. No provisioning
  secret is committed. CRC checks corruption; it is not authentication.
- Freshness: source/boot/session/sequence/deadline checks plus timeout/cancellation and
  explicit enable survive software tests. Native faults are not actual MCU reset or
  physical link-loss cessation. Compromised authenticated peers remain a threat.
- Diagnostics: existing loopback-only, read-only runtime endpoint cannot activate
  guidance; static Phase12 report has no network service or mutation controls. Loopback
  is not a multi-user authentication boundary; trusted local users can access diagnostics.
- Configuration: bounded strict JSON rejects duplicate/nonfinite/oversize inputs;
  boolean schema/threshold mistakes rejected, model provider/checksum enforced. This
  is not a signed secure-boot/configuration attestation system. Local same-user file
  replacement/TOCTOU attacks are not fully mitigated.
- Privacy: real frames and per-frame semantic traces stay private. Leaf directories0700,
  launcher umask0077, no new raw recording logging; source ZIPs contain code/config and
  analytic fixtures only. Same-user processes/admins can read private directories.
  Use approved encrypted storage and operator retention policy; do not pretend a
  permissions change retroactively secures old publicly readable archives.
- Retention: default diagnostic config bounds output/frame/time, but logs accumulate
  across launches. Operator reviews/removes private runs according to consent/data
  policy; no automated deletion of research evidence was added. Review system journal
  and backups separately. Do not commit identifiers, keys, models or raw footage.
- Dependencies: uv.lock and model/source hashes pin provenance; uv pip check verifies
  installed compatibility, **not CVE freedom**. The installed inventory passes a current known-advisory scan after Pillow13.0.0;
  platform driver/firmware signatures and independent penetration review are NOT TESTED.
  No newly downloaded firmware or unverified model is installed by Phase12.

## Human-mobility go/no-go checklist

All must have independently reviewed evidence, not just a passing unit suite:

1. Exact supported sensor/driver, calibrated metric units/accuracy/repeatability,
   clock and RGB-depth registration, invalid behavior and cane-mount validity.
2. Real motor output, independently instrumented watchdog/cutoff and emergency disable,
   startup/disconnect/reset/replay behavior, safe power/battery and physical wiring.
3. Distinguishable accessible status/alert patterns; physical pause reachable with
   cane grip, pattern confusion and notification burden assessed with intended users.
4. Controlled bench obstacles and instrumented onset/cessation latency, sensor faults,
   sustained power/thermal/stability, mechanical fit/weight/strain/optical clearance.
5. Independent reviewed recorded labels and frozen session-based evaluation protocol;
   complete miss, lateness and adverse uncertainty outcomes disclosed.
6. Supervised protocol, applicable ethics/IRB determination, informed consent/privacy,
   participant accessibility, stop criteria and responsible research supervision.

Current decision: **no human mobility readiness**. The system is an experimental
software/bench platform, not a validated medical or mobility safety device. No
physical-output or participant gate is closed by these new tests. Owners: sensor
lead, electronics/radio lead, mechanical lead and PI respectively, recorded in the
final acceptance matrix. No operator service installation authorization is inferred.

The Phase12 advisory scan was completed after the initial audit draft:42 reports
affected Pillow12.3.0. Updated only Pillow to13.0.0 based on official release notes;
full tests/replays pass and the repeated25-package scan reports0 known advisories,
0 skips. Initial failure retained. This closes the installed-inventory advisory check,
not target firmware security or unknown-vulnerability risk. Do not use old snapshot
locks for deployment. See evidence/dependency-audit.json for exact scope/tool/version.
