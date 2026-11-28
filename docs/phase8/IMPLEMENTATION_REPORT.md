# Phase 8 — hazard evidence and virtual delivery

Implemented November 28, 2026, starting from clean commit `2a8505f`. This phase
extends the research software and validates RGB abstention on the connected board.
It does **not** qualify navigation, depth sensing or physical haptic output.

## Audit and implementation

The existing Track/Snapshot/Risk, EventScheduler A/B/C, virtual wrist, pattern
vocabulary, scenario generator and event metrics remain authoritative. A/B/C are
algorithm names; new intent priorities are context, awareness and urgent. Reusing
those names as urgency labels would silently change the research interface.

Added `research/intelligence.py`: bounded source-scoped evidence histories,
observation-time persistence, diagnostic confidence decay, explicit measurement
and availability gates, three priority labels, hardware-independent intents,
virtual acceptance/ACK/timeout/cancellation and per-motor duration reservations.
Versioned policy exposes risk weights and thresholds. Existing default risk math
is preserved. Repeated, future and regressing observations cannot manufacture
persistence. Source/calibration changes invalidate evidence while retaining output
budgets and global spacing. Histories, candidate count and ACK retention are bounded.

LivePipeline/run/dashboard expose this as **additive diagnostics**. The existing
legacy A/B/C displays and virtual transport remain separate; this phase does not
replace the production delivery path. RGB adapters always export geometry unavailable,
metric scene empty, calibrated probability null and physical output false. No image
flow or detector score is promoted into distance, metric motion or ground truth.

See [state machine](STATE_MACHINE.md), [methods](METHODS.md), [audit](AUDIT.md),
[reproduction](REPRODUCE.md) and [acceptance](evidence/acceptance.json).

## Controlled results — an adverse trade-off

Nine methods receive the same input objects within each run. There are 80 synthetic
sequences, 720 configuration runs, 40 heldout sequences and 32 heldout hazard episodes.
The original eight-method/640-run package is a subset, not additional independent
trials. Policy hash remained unchanged. The ninth, same-score control was added
**after inspecting heldout results** to correct a confounded Stage2/Stage3 comparison;
it is exploratory. No thresholds, weights, labels or split seeds were retuned.

| Method | Missed entirely | Late | False cues | Accepted cues |
|---|---:|---:|---:|---:|
| Threshold | 5 | 23 | 97 | 153 |
| Fixed priority | 3 | 25 | 92 | 151 |
| Temporal only | 2 | 27 | 52 | 111 |
| Risk fixed | 0 | 21 | 16 | 88 |
| Stage2 compound reference | 0 | 19 | 16 | 89 |
| Risk gated | 4 | 19 | 9 | 77 |
| Without outer camera-motion gate | 4 | 19 | 9 | 77 |
| Without deduplication | 4 | 18 | 11 | 109 |
| Same Stage3 score without extra uncertainty gate | 0 | 23 | 15 | 88 |

![Heldout synthetic trade-offs](../../results/phase8_synthetic_v1/analysis_split/tradeoff.png)

Gated minus Stage2 missed-or-late count is +4 (four-seed-block bootstrap interval
[1,7]). This comparison changes scoring as well as eligibility. Holding Stage3
scoring fixed gives 23 versus23 missed-or-late, interval[0,0]; **four late episodes
become complete misses** under gating. False cues fall15→9 and accepted cues88→77.
A zero composite difference is not equivalence or improved safety. See exact
[episode transitions](../../results/phase8_synthetic_v1/paired_transitions.json).

Removing deduplication produces51 repeated-match cues and176 duty refusals. All
methods have zero recorded logical duty violations and zero accepted cues during
sensor-unavailable inputs. These are simulator/virtual-ledger observations, not
physical electrical guarantees. The<1s repeated-match metric does not capture all
unnecessary repeats. The motion-gate ablation's unchanged result exposes limited
scenario discrimination, not proof that motion handling is unnecessary.

The earlier historical23-versus20 result is preserved separately. This phase's
23-versus19 uses different operational settings and episodes; do not combine them.

## Verification and actual target evidence

- Local baseline315 passed/3 skipped; final338 passed/3 skipped.
- Connected ARM64 board:336 passed/5 explicit hardware/optional-asset skips.
- Phase0 replay and all1,170 historical comparison outcomes/936 event rows match.
  Extended configuration metadata means this is not byte-identical whole-trace output.
- Locked Ruff, formatting and dashboard JavaScript syntax pass.
- Tests include loss mid-alert, shutdown, contradictory/stale evidence, repeated
  timestamps, bounded overload/history, multi-hazard arbitration, duty/reset,
  ACK duplicate/rejection/timeout, resolution, capabilities and deterministic replay.

Actual source-matched board live check:81 processed RGB frames/82 estimated
detections in8.202s, zero model/capture faults; bounded queue dropped100 frames.
Actual private recording replay:45 frames/37 estimated detections. Automated checks
of all81+45 frames found zero unsupported spatial intents. These validate abstention,
not hazard accuracy. Initial123-frame live and initial45-frame replay evidence are
retained; the initial live run overlapped other CPU work and is not an isolated
performance measurement. No Phase8 physical disconnect experiment was repeated;
Phase6's actual cable-recovery evidence retains its original scope.

A separate target synthetic128-candidate/200-measured-step CPU smoke gave
P50 19.314ms, P99 29.981ms, current/peak RSS36,876,288bytes and maximum pending5.
CPU utilization was99.897% in a busy loop. This is engine cost, not exposure-to-motor
latency, a hard real-time guarantee or a long-duration memory/thermal qualification.
The board used its existing Python3.12.3/ONNX Runtime1.31.1 CPU environment; no
accelerator, model or environment upgrade occurred.

## Reproducibility qualification

Host and board reproduce all576 event rows, labels and every non-timing metric
across720 configurations. **Bitwise regenerated-input portability FAILS**: all80
input hashes differ;1691 numeric entries differ by at most4.440892098500626e-16.
Both use NumPy2.5.4; Python versions differ3.12.9/3.12.3. Differences occur in
confidence and coordinates; their exact library/runtime cause is not established.
No rounding or hash substitution was used. Within each platform all methods still
receive the identical sequence. Strict cross-platform equality requires replaying
one frozen serialized input stream, not merely regenerating from seeds. This phase
does not implement that interchange loader. See [comparison evidence](evidence/cross_platform.json).

Measured source digest: `c10f3ad19c7e401f8ef90349e2ddeb54657276e569f2bf01ba0ea8ea74bc1be1`.
Public packages contain code-only source archives, CSV, policies, input/label hashes,
seed splits and summaries. Full decision traces remain private/local and can be
regenerated; they contain noisy inputs and separate label data in the runner wrapper.
Early private `synthetic_truth` provenance wording was corrected to `synthetic_metric`:
observations are noisy measurements, not latent labels. Outcomes remained unchanged.

Final source differs only in `phase8/analyze.py` (split missed/late plotting and
figure provenance). The isolated persistent release has a separate digest and
manual startup; [release evidence](evidence/persistent_release.json) records its
actual smoke. Previous releases and the original checkout are preserved. No model
weights, RGB frames, secrets or private recordings are committed.

## Readiness

Software demonstration: **PASS within virtual research scope**. Simulated metric
hazard evaluation: reproducible exploratory outputs, with adverse results retained.
Real RGB: acquisition/inference/abstention verified; real spatial-hazard accuracy
**NOT TESTED**. Hardware integration: depth/registration, firmware transport and
physical actuators remain unqualified. Controlled mobility/participant research:
not ready without independent labels, co-design, hardware verification and ethics
determination. Thesis methods/results can cite these scoped software experiments;
no completed wearable validation or peer-reviewed efficacy claim is supported.

Final isolated release: `/home/arduino/projects/EchoTouch-phase8-80267aeb7685`,
source digest `80267aeb768515b3b795a4d70c08f98b864e89994593bc105fe5681ec988551c`.
Its76-frame actual RGB smoke passed; startup remains manual, physical output false,
and final inspection found the original checkout clean and no owned camera/inference
processes. No long-duration Phase8 hardware stability claim follows from that smoke.
