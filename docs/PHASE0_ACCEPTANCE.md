# Phase 0 acceptance contract

Written before implementation, 2026-11-02 (America/Chicago).

Assumptions: no connected wearable is available for validation; meters and monotonic
sequence-relative seconds are the internal units. RGB and depth are registered in
synthetic data only. Four image sectors are a provisional encoding, not validated
physical bearings. No learned model is necessary for this baseline.

Acceptance criteria:

1. A typed iterable RGB-D source returns registered RGB, depth and confidence arrays;
   invalid shapes, invalid timestamps and impossible confidence values fail explicitly.
2. A seeded scene generator produces reproducible approach, retreat, empty, multi-obstacle,
   noisy and missing-depth frames. Ground truth is separate from runtime observations.
3. Four horizontal sectors yield nearest valid positive depth; invalid depth never
   becomes free space. Insufficient valid coverage yields an unknown state.
4. The distance baseline alerts at or below the configured threshold; it has no risk,
   tracking, cooldown or adaptation claims. Unknown states have separate status events.
5. Each motor can be controlled independently. A simulator exposes an event timeline
   and sampled state, respects pulse timing, and stops at expiration.
6. An integration test verifies exact expected alert timing and sector mapping, unknown
   feedback and recovery. Replay rejects reversed timestamps. NPZ round trips preserve arrays.
7. A locked Python environment, CI definition, executable demo, raw output provenance
   and a local computational timing report are present. CI execution is not implied.
8. Hardware evidence, related-work limits, metric definitions, manuscript framework
   and a gated Phase 1 plan are documented. No human or device performance is inferred.

The baseline and simulator are research software, not a mobility safety system.
