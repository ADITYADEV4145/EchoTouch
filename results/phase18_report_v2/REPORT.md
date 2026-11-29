# Phase18 measured synthetic replication

2400 configuration runs over 240 sequences; 200 heldout sequences, 20 seed blocks, 160 hazard episodes per method. Known templates, not new real environments.

| Method | Missed | Late | False cues | Cues/min |
|---|---:|---:|---:|---:|
| Distance threshold | 29 | 107 | 520 | 28.20 |
| Fixed priority | 23 | 114 | 490 | 27.86 |
| Temporal threshold | 15 | 121 | 262 | 20.32 |
| Legacy Phase5 C | 12 | 94 | 359 | 26.02 |
| Fixed risk | 6 | 91 | 89 | 16.05 |
| Context risk (Stage2) | 9 | 84 | 98 | 16.12 |
| Uncertainty gated | 24 | 89 | 63 | 13.88 |
| Same score, no extra gate | 8 | 101 | 95 | 15.82 |
| No motion gate | 24 | 89 | 63 | 13.88 |
| No deduplication | 20 | 90 | 63 | 19.72 |

Paired block differences (first minus comparator); conditional95% intervals:

- H1: failure_rate, -0.250000, interval [-0.318750, -0.187500]; 20 blocks.
- H2_false: false_cues_per_min, -1.200000, interval [-1.537500, -0.900000]; 20 blocks.
- H2_miss_guard: missed_rate, 0.100000, interval [0.075000, 0.118750]; 20 blocks.
- H3_burden: alerts_per_min, -13.987500, interval [-14.700000, -13.200000]; 20 blocks.
- H3_failure_guard: failure_rate, -0.150000, interval [-0.206250, -0.093750]; 20 blocks.

No confirmatory superiority decision is made. Miss and late outcomes remain separate; the historical23-versus20 adverse result is not replaced. Negative/guard-violating contrasts remain in the table. These conditional template findings do not establish real hazard accuracy, user recognition, mobility safety, accessibility benefit or alert fatigue reduction.

Failure database: 1359 missed/late cases across all splits; cause candidates are inferred and overlapping, requiring independent review.

Probability calibration concerns development-fitted estimates of synthetic measurement correctness, not heuristic risk, raw confidence or hazard probability. Real/hardware/participant metrics remain unavailable. No physical timing is inferred from virtual delivery.

See protocol, raw traces, block metrics, coverage/deadline sensitivity and case evidence.
