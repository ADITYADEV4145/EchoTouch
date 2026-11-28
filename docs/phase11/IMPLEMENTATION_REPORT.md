# Phase 11 — modular depth, calibration and offline evidence

Started at d1b3189 with a clean checkout. Baseline rerun:410 passed,4 opt-in hardware
skips. Reviewed existing OpenNI C ABI, units, frame/registration objects, robust ROI,
tracking, TUM manifests and Phase10 coordinator before extending interfaces. Acceptance
criteria were written in PLAN.md. No firmware flashing or physical actuation.

## Delivered and verified in software

- Versioned source/frame/calibration contracts; explicit raw encoding/scale/sentinels,
  immutable owned padded rows, dtype/stride/allocation validation, optional validity.
- Unavailable, analytic, JSON/PNG recording and process-isolated existing Astra bridge
  adapters; discovery/lifecycle/status/errors, bounded capture and SDK deadlines.
- One-use bounded RGB/depth pairing, original timestamps, named independent clocks,
  explicit offset estimates/uncertainty/expiry, monotonic output and unpaired accounting.
- Intrinsics/distortion/extrinsics, registered geometry checks, version/source/resolution/
  scale/date/mount binding; candidate checkerboard/stereo/range/held-out residual tools.
- Robust ROI association, occlusion/edge/mixture refusal and explicit measurement,
  calibration and timing proxies. Unknown uncertainty stays unknown.
- Bounded distance histories, asymmetric discontinuity handling, dropout expiration,
  stationary-only radial velocity and conditional TTC. Existing tracks/EvidenceFrame
  reused, history cleared at dropout/source boundaries; no world/cane transform.
- Explicit A/B/C/D hierarchy plus separate synthetic state; A deliberately unqualified.
  No automatic promotion, synthetic-in-live substitution or physical guidance route.

Schemas/API: [DEPTH_API.md](DEPTH_API.md). Methodology and screening thresholds:
[CALIBRATION_AND_METHODS.md](CALIBRATION_AND_METHODS.md). Dataset manifest and exact
commands: [DATASETS_AND_REPRODUCE.md](DATASETS_AND_REPRODUCE.md).

## Results and negative outcomes

24 new depth tests initially pass; full suite434 pass/4 hardware skips. Ruff and
format checks pass. Existing Phase0 and1,170 historical comparisons/936 event records
reproduce. Phase10 synthetic/native integration and exact frozen replay pass, with
all12 fault cases preserving no physical guidance. Existing actual CPU-model replay
processes30 recorded pairs successfully, no errors. These are regression checks,
not independent new hardware validation.

Six analytic planes (three ranges/two repeats) pass the predeclared candidate range
screen; the deliberately doubled-scale negative control fails. A16-frame analytic
sequence withholds an isolated far jump, clears on dropout, and returns the sudden
near value immediately. This demonstrates policy behavior, not hazard sensitivity.
Synthetic checkerboard/stereo projections recover candidate geometry in tests;
held-out residual controls reject a deliberately displaced projection. A blank board
image produces no corners. Simulated initialization failure/hang/read disconnect/hang
return unavailable under bounded parent deadlines and release worker handles.

Actual prior TUM raw depth replay:30/30 pairs approximate, timestamp mismatch
11.784–19.953ms, above the5ms synced threshold. Central diagnostic ROI associations:
11 legacy ambiguous-depth refusals,17 stricter foreground/background-mixture refusals,
2 numerical estimates with unknown calibration/timing uncertainty and publisher-only
alignment. **Zero qualified metric hazards; zero physical guidance.** Numeric depth
statistics are not ground-truth object distances. No hazard labels or independent
range accuracy exist for this smoke recording. One development sequence is not a
held-out physical evaluation. Changing the tolerance to obtain more eligible frames
would be post-hoc policy tuning; it was not done.

V1 initial, V2 CLI/origin review and V3 final validity-mask contract snapshots are
retained in results/phase11_depth_v1, phase11_depth_v2 and phase11_depth_v3. Final source manifest digest:
`b845b2be7bc26daa890dfbd4a21fb048560d068ea33ecc6d6cce363f48eb1d80`.
Public CSV/PNG/SVG reports contain synthetic or aggregate recorded diagnostics only;
raw real images, model weights and full perception traces remain private. Initial
bare-pytest collection failed9 existing root-import modules; documented module
invocation fixes the command, with no tests weakened. CPU durations are descriptive
host measurements, not sensor latency or an optimization comparison.

![Synthetic temporal policy](../../results/phase11_depth_v3/synthetic_temporal.png)

## Remaining limits / readiness

Astra driver timeout, live depth, measured units/accuracy/repeatability, real invalid
behavior, registration, mount/clock qualification, depth endurance and sensor latency
are **NOT VERIFIED**. Read-only camera diagnostics may be developed on genuine hardware;
software success does not close these gates. No new board run is claimed. See
[BRINGUP.md](BRINGUP.md) for evidence needed to qualify a future sensor.

This is a usable offline sensor API and diagnostic fusion boundary. Existing live
RGB runtime is preserved; installing live depth and qualification receipts is still
future work. Publisher-declared recorded geometry can be diagnosed but cannot create
qualified metric hazards through this module. Uncertainty proxies, false near steps,
receding-range delays, coherent-background ROIs and identity errors need real-data
error analysis. No accessibility benefit, safety improvement, novelty, participant
outcome or publication readiness follows from these software results.
