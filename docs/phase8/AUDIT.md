# Phase 8 audit and remaining risks

| Priority | Finding and evidence | Correction / verification | Research implication |
|---|---|---|---|
| Critical | Real Phase8 live/replay have zero depth frames; no independent hazard labels | Preserve explicit RGB abstention; qualify exact camera depth/registration before metric commands | No real hazard recall or navigation claim |
| Critical | Same-score uncertainty gate converts four late episodes to complete misses (events.csv, paired_transitions.json) | Keep adverse result; independently define acceptable false-cue/miss trade-offs before policy selection | Candidate is not shown safer; do not enable physical guidance |
| High | Synthetic oracle IDs, one-frame false positives and trajectory-derived labels favor persistence/motion | Independently annotated sessions, persistent false positives, ID errors, label-window sensitivity; split by recording/participant | Rankings are conditional on generator design |
| High | Legacy scheduler records proposal cooldown/history before wrapper delivery can refuse | Retained for baseline compatibility; future change must separate attempt and accepted-delivery clocks, test duty/controller-refusal retry, rerun comparisons | Refused proposals can delay another attempt; no receipt-based retry guarantee |
| High | Regeneration gives different input hashes across architectures (cross_platform.json), despite matching outcomes | Preserve failure; add frozen serialized-input loader with schema/byte validation before exact cross-platform comparisons | Seeds alone do not establish bitwise input portability |
| High | Priority aging only breaks equal-urgency ties; finite budget/urgent load can starve others | Expose expiration; add sustained mixed-priority load evaluation before making a fairness guarantee | No universal anti-starvation claim |
| Medium | Stage2 vsStage3 ablation changed scoring and gates simultaneously | Added disclosed post-hoc same-score control; preserved original results | Exploratory correction, not prospective confirmation |
| Medium | Raw confidence and depth std are uncalibrated; weighting does not create a probability | Export probability null; independent calibration labels/splits required | No calibrated risk, learned adaptation or clinical thresholds |
| Medium | Per-motor reservation counts duration, including cancelled pulses; simulator ACK is immediate | Bench current/onset/stop/ACK tests on actual electronics, then participant pattern study | No physical duty, comfort, recognition or delivery latency validation |
| Medium | No root LICENSE file found during audit | Repository owner must select licensing before claiming redistribution terms | Source availability does not establish a permissive license |

Engineering tests are verified software behavior; synthetic hazard outcomes are
simulation only. Real Astra RGB abstention was tested on the connected user-identified
VENTUNO Q; actual depth, QNN, BLE/motor electronics, power, thermal endurance and CAD
fit remain NOT TESTED / blocked by unqualified hardware paths. The physical camera
is available; missing validation must not be described as absence of the camera.
