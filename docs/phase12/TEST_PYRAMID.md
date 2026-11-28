# Test pyramid and evidence scope

Use `uv run --frozen --all-extras python -m pytest`; bare pytest may omit repository-root
imports. This is a regression strategy, not a claim of100% line/branch coverage.
Do not count parametrized frames or controller packets as independent study subjects.

| Layer | Concrete outputs / invariants | Evidence / open gate |
|---|---|---|
| Unit | Risk scores, metric labels, chronology, masks/units/calibration and unavailable values | Existing tests plus Phase11/12 contracts |
| Interface | Python/C++ v1/v2/v3 packet identity, CRC, capabilities, simulated bridge failures | test_phase9_wearable and test_phase11_rgbd; no physical wire validation |
| Property-style |75 seeded random raw depth arrays across3 scales;300 seeded one-bit packet corruptions | test_phase12_release compares validity/units/owned copy and exact packet rejection; deterministic randomized loops, not a formal proof or exhaustive fuzzer |
| Integration | Config-selected capture/perception/evidence/native ACK, frozen replay, Phase11 offline fusion | test_phase10_runtime and Phase12 study replay; real physical guidance unavailable |
| Fault injection | Camera/depth loss, invalid geometry/motion, controller reset/lost ACK, frozen frames, overload/log stalls, SIGTERM | Existing12-case phase10.verify plus wearable/stream tests; physical radio/power loss remains untested |
| Recorded regression | Existing hash-checked30 TUM pairs through pinned CPU model; Phase11 timing/ROI diagnostics | No independently annotated accuracy, no invented object labels |
| Performance |200 post-warmup128-candidate host samples; P99<=250ms engineering smoke ceiling | New test_capacity_compute_performance_smoke_budget asserts queue capacity and null physical quantities; loose host regression limit, not target frame/WCET guarantee |
| Lifecycle/native |3 full coordinator restarts and private outputs,100 native boots/10000 malformed packets with zero actuator mask | Actual executable UBSan passes; ASan runtime stalled and is NOT TESTED |
| HIL | Four explicit actual-camera opt-in tests and separate wearable procedures | Current ADB0 devices; skipped/NOT TESTED. Historical Phases6–8 receipts do not validate new release |
| MCU build | Existing exact Seeed core/CLI USB/BLE dry and HAL no-actuation targets, expected rejection of unapproved physical build | Compile-only rerun when local toolchain available; no upload, pairing or motor power |

Loopback permission is needed to exercise the existing dashboard bind test; sandbox
baseline skipped it, and the approved full run tests the actual socket. Coverage
of queued submit/close, process cleanup and native handles is empirical; review race
and resource behavior after platform/SDK/dependency changes. Add a future coverage
budget from measured branch gaps rather than rewarding tests that mirror code.

CI extends the existing Python3.11–3.14 matrix with upstream gate parsing, Phase11
analytic replay and a small Phase12 frozen replay/compare. CI's one-seed-per-split
contract smoke has **no statistical interpretation**. Local execution is not proof
that every remote Python/platform job has completed; inspect workflow status after push.
