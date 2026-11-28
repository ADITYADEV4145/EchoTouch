# Adversarial scenario matrix

PASS below means the specified software invariant passed under explicit injected or
recorded inputs. It never means the corresponding physical condition is qualified.
Every real optical/radio/electrical condition still needs independently annotated or
instrumented sessions. Historical source receipts are linked in upstream_acceptance.csv.

| Scenario / input | Truth availability | Expected behavior / acceptance | Measurable evidence / remaining failure gate |
|---|---|---|---|
| Stationary obstacle / planar generator | Synthetic latent trajectory | Same observations across methods; preserve actual missed/late counts, no physical warning | Phase12 events/metrics; real stationary accuracy NOT TESTED |
| Moving approach / generator | Synthetic future truth | Motion requires support; TTC unavailable on unknown camera pose | Phase11 temporal tests; actual radial/TTC accuracy NOT TESTED |
| Multiple objects / crowded family | Synthetic oracle IDs | Bounded128 candidates, per-motor duty<=.5s/2s in new engine | Phase8 multi-hazard tests and Phase12 profile; real identity accuracy NOT TESTED |
| Crossing trajectories / generator | Synthetic directions | Correct sector required; do not credit wrong-direction cue | Existing metrics+Phase12 crossing events; physical recognition NOT TESTED |
| Sudden appearance / injected near step | Analytic range | Return new near value immediately, clear motion history | Phase11 sudden_near test/CSV; coherent false-near readings remain a risk |
| Partial occlusion / generator and explicit occlusion flag | Synthetic or caller declaration | Refuse flagged ROI; missing support not fabricated | Phase11 ROI tests; no automatic occlusion classifier/real recall claim |
| Low light / prior transformed RGB | No independent real hazard labels | Abstain from metric output; transformed inference diagnostic only | Historical Phase7 stress; natural low-light robustness NOT TESTED |
| Bright backlight / future recording | None yet | Report degraded/unknown; no fabricated range | Real labeled backlit evaluation NOT TESTED; not claimed simulated physical light |
| Reflective surface / invalid-depth injection | Synthetic invalid mask only | Invalid NaN, reject inadequate support; no zero-distance cue | Phase11 validity tests; actual reflection response BLOCKED by depth driver |
| Camera shake / unknown-motion injection | Synthetic camera-motion label | No supported metric velocity/TTC from unknown motion | Phase8 camera/Phase11 mount tests; physical shake accuracy NOT TESTED |
| Sudden cane movement / mount drift metadata | Declared orientation/residual only | Refuse exceeded/unknown required mount domain | Phase11 mount tests; no calibrated cane/world transform |
| Sensor dropout / fault and depth missing | Known injection times | Clear stale tracks; degrade C/D; inhibit physical output | Phase10 camera_loss/missing_depth and Phase11 dropout; historical RGB unplug receipt only |
| False positive / noisy synthetic distractors | Latent nonhazard trajectories | Account for false cues instead of claiming all detections valid | Phase12 false-cue counts; detector false-positive rate NOT TESTED |
| Stale RGB / frozen capture fault | Injected timestamps | Reject expired/frozen observations, no new spatial cue | Phase10 frozen/time-age tests; actual frozen-stream rate NOT TESTED |
| Stale depth / delayed frame | Analytic host time | Reject age>.25s; do not reuse previous map | Phase11 Validator and filter tests; physical age accuracy NOT VERIFIED |
| Controller disconnect / native/mock transport | Injection ground truth | Fail/cancel, no implicit enable or stale replay | Phase9 link and Phase10 disconnect cases; actual BLE stop-time NOT TESTED |
| Excessive alerts /128+ candidates, volume fault | Synthetic | Enforce bounded queue, budget/duty, explicit refusals | Phase10 excessive_alerts/resources and Phase12 performance; not unconditional fairness |
| Contradictory evidence / mixed ROI and conflicting tracks | Synthetic | Refuse mixture/ambiguous identity; retain reason | Phase8 conflicts/Phase11 mixture tests; coherent background can still pass |
| Corrupt transport /300 one-bit mutations | Exact mutated bytes | CRC rejection for all tested mutations; zero accepted parse | Phase12 property test; CRC is not authentication |
| Bluetooth loss / fake Bleak disconnect | Injection only | Timeout/disarm; fresh explicit session; no automatic START replay | Phase9 mock BLE tests; actual pairing/radio delivery NOT TESTED |
| Controller reset / boot nonce fault | Native simulated controller | Old session rejected, commands withheld | Phase9 reboot and Phase10 reset; MCU watchdog/electrical reset NOT TESTED |
| Stale/replayed messages / byte fixtures | Defined age/sequence/boot | Reject changed duplicate/old boot/source expiry | Phase9 protocol tests; no claimed replay resistance against compromised pairing keys |
| Unexpected shutdown / SIGTERM/log stall | Owned subprocess | STOP/close and visible incomplete evidence, bounded teardown | Phase10 signal/cleanup/writer tests; battery-pull cessation NOT TESTED |
| Invalid config / duplicates,NaN,oversize,bool schema | Exact invalid inputs | Refuse before acquisition/activation | Phase12 strict JSON/model/policy/replay tests |
| Repeated boots /3 runtime restarts +100 native boots | Software-only | Closed resources, private output per run, no retained actuation | Phase12 lifecycle tests +native UBSan10000 malformed packets; board boot endurance NOT TESTED |
| Resource exhaustion / queue/event/file caps | Explicit limits | Reject and surface failure; no silent loss/success | Existing bounded trace/process tests; hardware OOM/power cycling NOT TESTED |
