# Phase17 software controls and refusal evidence

No physical trial was performed. All fixture masses, temperatures, watts and ACK times
in `analytic-controls/inputs.json` are explicitly synthetic. The six checks test
arithmetic/refusal behavior, not actual hardware performance.

- `analytic-controls/`: inputs, expected-result controls, exact code/config/lock source
  snapshot and execution environment. Snapshot records dirty parent commit honestly.
- `runtime-regression.json`: same-input native/replay and17 scripted control reruns;
  separate30-frame actual recorded CPU regression, no real hazard ground truth.
- `short-recorded-endurance.json`: corrected actual host rehearsal; runtime succeeds,
  endurance FAIL because30 frames do not establish a60-second session. No vibration.
- `pending-mechanical.json`: BLOCKED on the deliberately empty actual measurement record.
- `host-discovery.json`: this Mac, not a VENTUNO Q; Linux-only sensors unavailable.
- `readiness.json`: static preflight, no actual target/USB access or validated sensor map.
- `historical-regression.json`:1170 historical comparisons reproduced without editing
  original adverse results. These reruns are not independent new research subjects.

Ruff/test/log hashes and development failure receipts are in
[docs/phase17/evidence](../../docs/phase17/evidence/).
Real camera images and semantic traces remain private; no model/SDK binaries included.
[Reproduce](../../docs/phase17/REPRODUCE.md) ·
[Physical acceptance](../../docs/phase17/IMPLEMENTATION_REPORT.md).
