# Reliability audit and failure register

Priority reflects potential to invalidate safety/research conclusions. This is a
source/test audit, not a penetration test, electrical certification or clinical review.
Full upstream gate inventory: results/phase12_upstream_v1/upstream_acceptance.csv.
All83 entries retain original status/source hash, normalized status, risks and owner.
45 historical PASS,31 NOT TESTED,2 FAIL,5 BLOCKED; historical PASS is not current-device
requalification. Two failed Phase8 gates remain FAIL, including worse complete misses.

| Priority / finding | Evidence / correction | Verification / owner / residual risk |
|---|---|---|
| Critical: no qualified live metric depth/alignment | Astra legacy timeout, Phase11 live gate; retain unavailable physical guidance | NOT VERIFIED hardware; sensor lead must resolve exact driver and measure units/alignment/clock/mount |
| Critical: physical output and emergency-off not established | Wearable hardware deferred; controller/native ACKs cannot prove vibration/cessation | Electronics lead: instrumented one/four-motor, independent disable/watchdog, power and link-loss bench gates |
| High: proposed scheduling can worsen safety-related outcomes | Phase8 gated4 complete misses vs same-score0 despite equal23 composite failures; new study also retains adverse results | Research lead: independent labels, error analysis, budget/control matching; no superiority claim |
| High: serialized replay differed in last-bit cue scores | Phase12 regression found NumPy scalar vs Python float arithmetic with equal measurement hashes | Fixed: evaluate decoded JSON primitives before every method; no rounding; V1 retained, exact V2 replay required |
| High: model/policy parsing weaker than runtime config | Duplicate keys/nonfinite accepted by json.loads, boolean schema/numeric threshold admitted | Fixed: shared bounded strict parser, numeric types; regression rejection tests; signed/authenticated configs not implemented |
| Medium: event-size validation occurred after line allocation | metric_inputs text iterator could allocate full allowed file before per-event rejection | Fixed: bounded binary readline; oversized event rejected before decode; metadata/file TOCTOU is not full adversarial filesystem defense |
| High privacy: runtime output inherited public umask | Real semantic/track traces could identify activity despite no image logging | Fixed: owned runtime leaf directory0700; launcher umask0077; existing archives untouched; same-user access still possible |
| Medium: duplicate abstractions / legacy paths | Legacy A/B/C, Phase8 evidence and Phase11 diagnostic geometry intentionally coexist | Preserve historical entry points/contracts, avoid rewriting; future qualification must not bypass newer gates through old paths |
| Medium: virtual queues/logging failure and teardown | Process-bound trace, capture and inference; earlier use-after-close defect fixed Phase10 | Existing fault and cleanup tests; no formal concurrency proof, power-loss log durability or crash-consistent filesystem guarantee |
| High: unknown calibration / real association labels | TUM publisher defaults; approximate timing; coherent background ROIs and ID swaps possible | Manual annotation/review tool added; zero new real labels/accuracy; vision lead must validate independent reference/association |
| Medium: performance/coverage inference | Many passing tests and short CPU benchmarks; runtime current RSS may be null on Mac | Report measured stage quantiles, explicit hardware gaps; no line-coverage percentage, WCET or endurance claim |
| High: BLE trust/security not measured | Compiled MITM/bond gates and pinned BlueZ APIs; mocks/native only | Radio lead: real provisioning/revocation/replay/security tests; CRC is not cryptographic authentication |
| Medium: model/dependency/firmware supply chain | uv.lock, provider/model/source checksums, private provisioning; local package compatibility passes | Installed inventory scan passes after Pillow13.0.0; target drivers/signature attestation and unknown vulnerabilities remain outside scope |
| Medium: ASan runtime unavailable | Sanitized executable did not complete within10s, including unrestricted attempt; plain and UBSan builds pass | ASan NOT TESTED, not a discovered firmware-memory defect or memory-safety proof; rerun on qualified Linux build host |
| Critical for human trials: no participant/supervised readiness | Sensor, actuator, bench, ethics/accessibility gates open | PI: no human mobility trials before independent safety/ethics review, consent and supervised protocol |

Architecture review: retain acquisition/perception/risk/transport boundaries; no sweeping
refactor. The new strict JSON helper sits below runtime and model/policy to avoid a
circular import. The compatibility exports preserve existing import paths. Existing
C++17/v1/v2/v3 interfaces remain intact; the new native harness supplies a zero-actuator
callback and unauthorized commands only. No MCU image is flashed or paired.

Dead-code review found legacy paths used by replay/tests, not proven removable code;
no automated whole-program reachability claim. Thread/async review covers single
owner lifecycle, signal handlers, queue caps and cleanup-error continuation; tests
cannot prove all race/interleaving properties. Existing dashboard binds loopback and
has no activation endpoint. Phase12 HTML report is static, escaped and offline.

Initial Phase12 baseline433 pass/5 skips included sandbox-denied dashboard bind;
rerun with loopback permission is required before release. Earlier Phase11 reported
434+4 and does not substitute for this current check. The ASan stall and original
replay-hash failure remain disclosed even after other checks pass.

Dependency finding during release review: the first PyPA scan returned42 known
advisories affecting Pillow12.3.0, including image-decoder memory issues. The old
upper bound<13 excluded the fixed release. Changed only that constraint to>=13,<14,
locked13.0.0, reran all452 tests/4 hardware skips and actual image/depth/model replay.
The repeated installed third-party inventory has0 known advisories/0 skipped packages.
The original failure remains in the final matrix; it is corrected in the current lock.
No exploit reproduction, compromised-image claim or firmware security inference.
