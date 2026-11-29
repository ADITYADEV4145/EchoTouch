# Phase 12 experimental software release candidate

Base d7ef0b4. Reviewed actual Phases6–11 code, acceptance receipts, dependencies,
interfaces, firmware, logs and manuscript. Planned acceptance before implementation.
This release candidate is for reproducible **software diagnostics and experiments**;
hardware and human-mobility readiness remain blocked.

## Changes

Targeted hardening preserves earlier APIs/default outputs: shared size-bounded strict
JSON parsing below runtime/model/policy; duplicate/nonfinite/bool schema/threshold
refusal; bounded binary replay-line reads before allocation; private0700 owned runtime
output. Existing modules/legacy experiments remain available. No broad refactor,
firmware upload, service installation, pairing or motor power.

Added manual annotation init/validate/hash-bound review, recording/session leakage
checks, independent-reference fields and disagreement gates. These tools cannot
attest human truth or prevent omitted review records; **no real labels were invented**.
Added upstream gate inventory, controlled frozen-input study, deterministic property
invariants, restart and performance tests, raw component/model/native timing exports,
static offline dashboard and safe headless preflight/launcher/systemd template.
Extended existing CI with public analytic and frozen-replay smoke commands.

## What ran

- Baseline433 passed/5 skips: sandbox also denied loopback. Full approved release
  suite **452 passed/4 actual-camera skips**, actual dashboard socket exercised.
  Added18 tests (including parametrized cases),75 random depth arrays and300 CRC
  mutations; assertions inspect actual values, output masks, refusal and cleanup.
- Locked Ruff/format and installed dependency compatibility checks pass. Compatibility is separate from the advisory scan. PyPA pip-audit2.10.1 initially
  found42 advisories affecting Pillow12.3.0. Only Pillow was upgraded to13.0.0;
  follow-up scan:25 third-party packages,0 known advisories,0 skips. Full patched
  suite, actual model/depth replays and frozen logical outcomes pass. No exploit or
  unknown-vulnerability freedom is claimed. Before/after receipts are retained.
  No line-coverage percentage claimed.
- Phase0, **1170 historical comparisons/936 event records** reproduce. Existing
  Phase10 native baseline/frozen replay and all12 fault cases pass,3 actual software
  controller ACKs; no physical guidance. Actual pinned CPU model processes30 private
  TUM pairs successfully. Phase11 analytic/real-recorded diagnostics reproduce and
  retain all physical gates NOT VERIFIED.
- USB dry, BLE dry, HAL no-actuation firmware compile cases pass; unapproved physical
  build fails with its expected electrical-validation error. CLI1.6.0/core1.1.12,
  exact firmware hashes retained. No upload/provisioning or real BLE/motor measurement.
- Native C++ UBSan and plain executable pass100 software boots/10000 unauthorized
  malformed packets with zero actuator masks. **ASan NOT TESTED**: its runtime stalled
  both in sandbox and a10-second unrestricted attempt. No memory-safety proof claimed.
- Fresh read-only ADB scan:0 devices. Current-host preflight records target/device
  gates unavailable despite valid local model/provider; it does not claim board readiness.
- LaTeX supplement builds to20-page manuscript after fetching missing standard TeX
  resources. Final changed page visually checked; historical evidence sections remain
  scoped to their original measurements. Research-assistance disclosure preserved.

## Controlled study and negative findings

Final public study: results/phase12_study_v5 and replay_v5, ten methods on90 synthetic
sequences,900 configurations;50 held-out sequences from five blocks share40 hazard
episodes/method. Same serialized observations,4/60s virtual notification budget,
unchanged policy. No training or held-out threshold tuning. Reused generator templates
are not independent real recordings. Legacy Phase5 C shares the budget but not newer
eligibility/duty/ACK gates; this is an integration contrast. All methods/ablations are
reported, with exploratory block-bootstrap intervals and per-sequence denominators.

| Held-out method | Missed /40 | Late /40 | False accepted cues | Cues/min |
|---|---:|---:|---:|---:|
| Distance threshold |8|29|149|29.70|
| Fixed priority |6|31|142|29.55|
| Temporal persistence |3|33|78|21.75|
| Legacy Phase5 C, matched budget |3|30|103|26.85|
| Fixed risk |4|22|25|16.20|
| Context risk, no uncertainty |4|23|29|16.35|
| Uncertainty gated |6|26|20|14.10|
| Same score, no eligibility gate |3|29|30|16.20|
| No motion gate |6|26|20|14.10|
| No dedup |6|25|30|20.55|

The gated method reduces false cues against some alternatives but worsens deadline
failures against simpler risk scoring. Equal32 composite failures versus same-score
ungated conceals **6 vs3 complete misses**. No general superiority or safety benefit.
All methods avoid accepted obstacle cues during injected sensor-unavailable ticks;
legacy emits unavailable status on change (5/55 ticks), newer engine reports it each
tick (55/55). Do not mistake these differing signal semantics for55 missed diagnoses.

A new replay test initially failed: NumPy scalar generation versus Python-number
replay caused last-bit cue score differences despite identical input hashes.
Normalize **all** methods through decoded primitive serialization; no measurement
rounding or result editing. Final logical trace/input-label hashes and event outcomes
match exactly. Earlier versions remain archived, not counted as extra subjects.
Historical Phase8 bitwise generation and complete-miss failed gates remain FAIL.
Initial component benchmark setup failed before measurement (missing required config);
its explicit failure record is retained and the corrected V2 run is separate.

![Synthetic held-out comparison](../../results/phase12_report_v2/comparison.png)

## Performance evidence

Final host200 post-warmup128-candidate scheduler/evidence samples: P50 **4.908ms**,
P99 **7.676ms**; queue maximum5, no duty violation. The predeclared250ms ceiling is a
loose **host regression smoke** limit, not a target real-time or WCET guarantee.
Recorded30-frame CPU model inference P50/P99 **8.310/9.337ms**; preprocessing
**1.013/1.101ms**, decode **1.759/3.911ms**. Recorded file decoding is not capture.
These are descriptive runs on this host, not an optimized/unoptimized comparison.

Isolated16-object host P50/P99: tracking .158/.196ms; risk scoring .036/.044ms;
scheduler step (including snapshot construction) .071/.083ms. Components use different
inputs from128-candidate benchmark and their percentiles must not be added.
Native3-command ACK median .059917ms is **in-process software**, not BLE/USB/vibration.
Controller latency denominators remain3. Full raw P50/P90/P95/P99, CPU/memory/queue
fields and logs are exported. Actual capture/depth/physical actuation, power,
temperature, reconnection and endurance are null/unverified; Mac current RSS can be
unavailable, and peak RSS is not a stability measurement.

## Readiness and next actions

Software demonstration/offline reproducibility: PASS within stated scope. Exact
current target deployment/service/HIL: NOT TESTED. Independent recorded hazard
comparison, live calibrated depth, physical actuation/stop and human trials: BLOCKED.
ASan remains NOT TESTED; the patched dependency inventory passes its known-advisory scan. Thesis methodology and
negative results can be reviewed; completed hardware/participant or publication
readiness is not claimed.

Full machine-readable final matrix includes Requirement, implementation status,
automated/hardware/performance evidence, remaining risk and owner/next action.
Allowed statuses: PASS, FAIL, NOT TESTED, BLOCKED, NOT APPLICABLE. See
[evidence/acceptance.json](evidence/acceptance.json),
[evidence/acceptance.csv](evidence/acceptance.csv),
[AUDIT_AND_FAILURE_REGISTER.md](AUDIT_AND_FAILURE_REGISTER.md),
[SCENARIO_MATRIX.md](SCENARIO_MATRIX.md), [REPRODUCE.md](REPRODUCE.md),
[METRICS_AND_PROTOCOL.md](METRICS_AND_PROTOCOL.md), [DEPLOYMENT.md](DEPLOYMENT.md),
[ANNOTATION_PROTOCOL.md](ANNOTATION_PROTOCOL.md) and [SECURITY_AND_SAFETY.md](SECURITY_AND_SAFETY.md).
No services were installed/enabled; obtain explicit operator authorization before that step.

Security remediation sources: [official Pillow13 release notes](https://pillow.readthedocs.io/en/stable/releasenotes/13.0.0.html)
and [PyPA pip-audit](https://pypi.org/project/pip-audit/). The version scan covers
installed third-party Python packages, not first-party code, drivers or firmware.
Historical source archives contain the older vulnerable lock and must not be deployed.
Use the patched current checkout/V5 evidence. Raw scans and package inventories:
[evidence/dependency-audit.json](evidence/dependency-audit.json).

Remote verification follow-up: the research workflow initially inherited a shallow
Git-history failure, and nominal matrix jobs could run the repository's pinned3.12.
Fixed full checkout and job-wide UV_PYTHON with a real-interpreter assertion. Actual
3.11.14/3.12.12/3.13.12/3.14.3 now pass450 tests/6 explicit device/private-asset skips
each; deployment contracts pass. Local452+4 includes the two licensed asset checks.
Both original failure and corrected jobs remain in the116-row matrix and
[CI_FOLLOWUP.md](CI_FOLLOWUP.md). No hardware success follows from these jobs.
