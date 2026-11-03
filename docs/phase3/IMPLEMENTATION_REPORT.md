# Phase 3 implementation report

2026-11-03. Starting local revision `97ef7f9`. All changes in this phase remain
**uncommitted and unpushed**, as instructed. No submitted hardware was replaced or
added. No physical device, human participant or actual cane was tested.

## Outcome and acceptance

The deterministic **offline software milestone** is implemented and exercised on
real recorded RGB-D input, with the restricted evidence described below. This is
not a validated navigation device, ground-safety estimator or end-to-end live system.

| Acceptance criterion | Evidence |
|---|---|
| Real recorded input produces a structured scene |30 actual TUM RGB-D pairs through genuine pretrained CPU inference |
| Motion/uncertainty explicit |Unknown-motion epochs, depth quality/ambiguity, bounded histories and calibration provenance |
| Navigation-relevant events generated/tested |Observed obstruction/entry/persistence, uncertain apparent change, gated approach/crossing, explicit failure tests |
| Events reach A/B/C |Identical object/depth-surface Snapshots; source/coordinate semantics logged |
| Alerts activate virtual wrist |Real replay emits patterns for A/B/C; trace and four-motor dashboard |
| Baseline comparisons reproducible |3120 synthetic runs; repeatability test and full-study non-timing comparison |
| Failure cases documented |Injected image-integrity failure, missing depth, motion inhibition, arbitration/budget and calibration shift |
| Applicable automated tests pass |207 local tests; lint/format, environment and replay checks |
| Manuscript matches implementation |Separate extension supplement compiles; historical numerical table unchanged |

Learned prioritization and online personalization are not implemented because no
defensible independent real relevance labels exist. Optional learning is not used
to disguise completion of the deterministic pipeline.

## Step 0 and implemented stages

Step0 initially found real detection, PNG ingestion and integrated simulation missing;
the previous178 tests covered fixes/post-detection geometry only. Those prerequisites
were implemented before claiming the scene integration. The original source motion
flag, ACK, recovery and depth-support regressions still pass.

- 3A: typed current-view objects/uncertainty,32 depth-evidence cells, candidate sampled
  prefixes, bounded16-point/128-ID temporal memory, and explicit coordinate epochs.
- 3B: separate observed/predicted/uncertain/failure events; gated collision and corridor
  prediction. Corridor-entry time is not labeled TTC. Real motion stays unknown.
- 3C: conservative candidate-region interface; suppresses guidance without independent
  source/motion/body/ground evidence. All actual recording outputs are unavailable.
- 3D: transparent synthetic label/calibration protocol and A/B/C/Stage2/ablations.
  Learned D deferred. No raw prediction is promoted to ground truth.
- 3E: versioned bounded sensitivity/intensity/duration/frequency/context preferences;
  explicit file selection/rollback, no silent updates or online training.
- 3F: five experimental patterns, priority interruption, common budget, explicit
  suppression and simulated four-motor timelines. Recognition is untested.
- 3G: new versioned common-ceiling synthetic study, shift probes, calibration,
  scenario-level failure tables, latency, paired family intervals and five figure pairs.
  Real accuracy/efficacy, complex cane motion and participant experiments remain open.
- 3H: real CPU model-size/latency/throughput/process-memory profile and a device-
  independent inference adapter. VENTUNO/DepthAI/QNN/BLE/firmware remain target gates.
- 3I: methods, claims, dataset specifications and compiled manuscript supplement.

## Actual recorded-data smoke

Final output: `results/local/phase3-real-v4/` using
`data/phase3/tum-fr1-xyz-smoke-v2/manifest.json`. Official archive/license/format and
model URLs/pins are in `configs/phase3_assets_v1.json`. All imagery/weights/previews
stay ignored locally. The real subset spans approximately2.9s, is development smoke
only, and is not representative of cane mobility or a held-out efficacy experiment.

| Observation | Measured result |
|---|---:|
| Recorded frame pairs processed |30 |
| Estimated detections across frames |198 |
| Usable estimated object-depth observations |154 |
| Guidance unavailable |30/30 frames |
| A/B/C scheduled logical cues |24 /10 /24 |
| A/B/C emitted virtual patterns |12 /5 /12 |
| Model artifact |3,659,407 bytes |
| Model startup |137.11ms |
| Detector median |13.75ms |
| Full compute median /p95 |30.82 /41.18ms |
| Sequential compute throughput |26.03frames/s |
| Whole-process high-water RSS |245,219,328 bytes |

Python3.12/macOS arm64, ONNX Runtime1.31.1 CPU provider, one inference thread. This
short local run includes first-frame effects and has no latency confidence bound;
compute excludes PNG decode/JPEG/dashboard IO and all physical communication/motor
latency. RSS is process-wide, not model-only memory. Earlier local runs remain
intact and show timing variability. No VENTUNO Q, accelerator, power or thermal
measurement follows. Detection/depth/ID/hazard accuracy is **unavailable**, because
there are no independent labels.198/154 are output counts, not performance scores.

## Synthetic comparison and adverse results

Final artifacts: `results/phase3_synthetic_v2/`. Preliminary v1 is retained; v2 corrects
overlapping figure labels and reproduces the non-timing metrics.130 sequences ×8
variants ×3 ceilings =3120 runs. The50 held-out sequences contain40 synthetic hazards.
Each8s sequence has a common allowed2/4/8 total patterns; health counts against that
allowance. Actual achieved counts differ, so do not describe these as identical
delivered rates. Labels are independent analytic synthetic truth, not real annotations.

At ceiling4:

| Method | Missed | Missed-or-late | Total patterns | Health patterns | False proximity cues |
|---|---:|---:|---:|---:|---:|
| A |2 |35 |197 |5 |90 |
| B |1 |35 |194 |5 |95 |
| C Stage2 |1 |20 |149 |5 |32 |
| C Stage3 |2 |23 |177 |39 |45 |

Stage3 does not beat Stage2 on these endpoints. Poor-depth Brier worsens from0.636
to0.862 and camera-motion from0.575 to0.791 after fitting on development families
that exclude those conditions. The interpretation is distribution-shift failure,
not evidence that a more complex uncertainty model is automatically better.
At ceiling2, A/B each miss12 hazards; C misses7 and Stage2 misses2. Strong feedback
limits can remove important events. Sensor-failure cases remain failures; scheduling
cannot recover absent observations. Full metrics retain unsuccessful variants.

Statistical units are the fixed ten families; intervals resample family means after
paired seed averaging. They describe template-mixture sensitivity and support no
population p-value or participant inference. Active-window labels can penalize early
warnings. Logical ID/direction matching overestimates what is established about
human interpretation, especially combined cues and shared frontal patterns.

## Verification and files

207 local tests pass, including actual pinned-model inference on recorded frames,
source/invalid-depth regressions, projection/tracking, coordinate epochs, synthetic
yaw inhibition, crossing-versus-collision timing, preferences, budgets, interruption,
source failure, model tensors, PNG synchronization/hash checking and study repetition.
An intentionally corrupted second-frame checksum produces FAILED.json, partial trace
and unavailable output; it never writes a success summary. No original image was
corrupted. Unit tests do not download assets; real smoke tests skip explicitly when
optional local assets are absent. No new remote CI ran without a push.

Ruff lint/format, frozen offline lock and installed-package consistency pass. Seven
Phase0 replay cases pass under a new path. Historical manuscript exports verify
against original measured commit `0e42db363b13fcf4f29020bd0212daa48952d1a8`; original
results, tables, audit evidence and review extraction remain byte-identical. New
optional inference dependencies intentionally change the current lock, preserved
separately from the historical lock in Git and source snapshots. The current LaTeX
project compiles successfully; no standalone PDF layout/accessibility certification.

Dashboard frame controls and A/B/C selection were inspected in the in-app browser,
including visible recorded frames, estimated boxes, decision reasons and motor state.
Scientific figure layout was inspected; duplicate labels prompted separate v2 output.
No recording/model/previews are staged. No commit, push or publication occurred.

Major files:

- `src/echotouch/vision/{detector,recording,scene,navigation}.py`: real perception
  prerequisites and typed spatial/event interfaces.
- `src/echotouch/spatial_runtime.py`, `tactile.py`: A/B/C integration, failure,
  preference and virtual wrist behavior.
- `src/echotouch/perception.py`: shared supported-depth helper; existing behavior
  preserved by all Phase2 regressions/replay checks.
- `phase3/`: acquisition/subset preparation, demo/dashboard, synthetic experiments,
  figures and exact executable source snapshots.
- `tests/test_{detector_recording,scene_navigation,spatial_runtime,tactile,real_assets,phase3_experiments,phase3_evidence}.py`.
- `configs/phase3_*`, current architecture/progress/limitations, phase3 methods/
  claims/reproduction and `manuscript/latex/phase3_extension.tex`.
- `pyproject.toml`, `uv.lock`: optional inference dependencies;
  `.github/workflows/ci.yml`: module-based test invocation for repository tools.

## Remaining work and readiness

Ready for an **offline developer demonstration** and controlled synthetic analysis.
Not ready for unsupervised mobility, physical cane/wrist use or an effectiveness
publication. Priorities: independent real annotation/recording splits and detector/
tracking accuracy; moving-cane calibration/observability and motion reference; ground/
body-frame evidence; longer diverse recordings; haptic co-design/ethics/recognition;
target OS/ABI/DepthAI/QNN/BLE/firmware and physical latency/power/thermal/mechanical
verification. Radio separation and cane weight/optics/thermal compliance remain open.
No unapproved computing board or IMU is assumed.

The full source snapshot in each run preserves executable bytes without a commit.
See [reproduction](REPRODUCE.md), [methods](METHODS.md) and [claims](CLAIMS_LEDGER.md).
