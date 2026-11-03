# Phase 2 execution and acceptance

The 2026-11-03 Phase 2 user directive supersedes the earlier chest-mounted concept:
the proposed enclosure attaches removably to the upper white-cane shaft. Retain
VENTUNO Q, OAK-D S2, UNO Q in its existing prototyping role, four original motors,
four DRV2605L drivers, TCA9548A and buttons. No replacement board is authorized.
The wireless wrist controller remains an unresolved hardware interface decision;
the earlier candidate controller is not an approved addition to the submitted BOM.
Cane mounting does not resolve radio separation, thermal, mass or mobility gates.

The new directive prohibits pushes without explicit approval. Work locally; preserve
published experiments, audit evidence, manuscript tables and their provenance bytes.
New software behavior is not the implementation that produced the historical study.

## 2A acceptance, defined before implementation

1. Malformed motion flags fail at both direct and JSON replay boundaries; explicit
   false never enables TTC. Validate related track identifier/category types.
2. ACK admission enforces source freshness, packet expiry and ACK timeout without
   relying on a preceding timer callback. Rejection disarms/closes and makes a STOP
   available to the transport loop. Exact retry remains bounded and valid.
3. An empty detection list cannot independently clear a prior unknown state.
   Recovery requires an explicit current source-health assertion, separate from
   object confidence; validated healthy empty observations remain supported.
4. A single isolated near-depth pixel cannot trigger the default sector threshold;
   spatially supported small obstacles remain detectable. Missing/low-confidence
   support stays unknown. Document the minimum detectable support assumption.
5. First run regression tests on the audited implementation and retain failures;
   then run the full suite, Ruff, relevant replay, local CI-equivalent commands and
   immutable-artifact checks. Store fresh outputs under `results/local/phase2a/`.
6. Do not begin 2B with unresolved failures of these criteria. Tests prove software
   contracts, not physical stops or navigation safety.

## Subsequent sequential gates

- 2B: incrementally implement validated detections, robust box depth, association,
  uncertainty and risk-engine adaptation. Pretrained-model execution requires
  verified weights/license/preprocessing and held-out recording evaluation.
- 2C: explicit camera-motion validity/calibration; no object-motion claim from
  uncompensated cane motion and no assumed IMU.
- 2D: bounded scene history, obstacle and candidate free-space regions with unknown
  coverage; no unverified safe-route instruction.
- 2E: versioned matched-budget/failure/calibration/shift/ablation experiments,
  including health-notification accounting; no automatic prediction ground truth.
- 2F: reproducible recorded RGB-D to virtual motors/dashboard integration, with
  measured, estimated and simulated values distinguished.
- 2G: real acquisition/inference/GATT interfaces and device fault diagnostics;
  target compatibility and physical behavior remain hardware-gated.

Each gate reports files, functionality, actual tests/measurements, limitations,
hardware dependencies and the next step. Do not replace historical conclusions
with outcomes from modified code or synthetic recordings described as real data.
