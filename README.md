<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/echotouch-dark.svg">
    <img src="docs/assets/echotouch-light.svg" alt="EchoTouch — four tactile channels, one spatial-awareness research platform" width="360" height="86">
  </picture>
</p>

<p align="center"><strong>Spatial perception. Selective feedback. Reproducible research.</strong></p>

<p align="center">
  <a href="https://github.com/ADITYADEV4145/EchoTouch/actions/workflows/ci.yml"><img src="https://github.com/ADITYADEV4145/EchoTouch/actions/workflows/ci.yml/badge.svg" alt="Research verification workflow status"></a>
</p>

<p align="center">
  <a href="#the-research-question">Research</a> ·
  <a href="#milestones-completed">Milestones</a> ·
  <a href="#what-we-have-measured">Results</a> ·
  <a href="#upcoming-milestones">Roadmap</a> ·
  <a href="#try-the-software">Quick start</a> ·
  <a href="#research-library">Documentation</a>
</p>

# EchoTouch

**A research platform exploring how to turn visual and depth observations into timely, understandable tactile notifications for blind and low-vision users.**

A camera can produce many detections. A wearable cannot communicate all of them at once. EchoTouch investigates **which events matter, how uncertain they are, and when a tactile cue should be delivered, combined, delayed or suppressed**.

The long-term aim is a camera near the white-cane handle, a separately carried VENTUNO Q enclosure and a wireless four-motor haptic wristband. The current work combines reproducible scheduling experiments, recorded RGB-D perception, a laboratory dashboard and early device communication tests.

> **Current milestone:** Phase 20 audits all seven hardware/research integration tracks. **689 software tests pass; four hardware tests remain skipped.** A five-minute software lifecycle screen and five firmware compile checks pass. Genuine depth capture, physical calibration, wristband actuation and integrated hardware qualification remain open. [Master status, evidence and remaining work](docs/phase20/MASTER_STATUS.md).
>
> This is an experimental research prototype, not a validated navigation aid. No participant study or real-world mobility benefit has been demonstrated.

*README reviewed: November 27–28, 2026 session. Phase 5 measurements retain their original date; Phases 6–8 include connected-board tests. Each report identifies its evidence and limits.*

## The research question

> **Can uncertainty-aware, context-adaptive scheduling reduce unnecessary tactile feedback while preserving timely communication of important spatial events?**

We treat this as a testable hypothesis. We do not assume that a more complex scheduler is more reliable, or that the integration alone establishes novelty.

| A · Threshold baseline | B · Fixed-priority baseline | C · Adaptive candidate |
|:---|:---|:---|
| Distance thresholds and spatial zones | Object category and distance with fixed priorities | Interpretable risk using spatial evidence, reliable motion, uncertainty, context and notification history |
| Establish a simple reference | Test whether fixed rules are sufficient | Evaluate each feature, calibration stage and scheduling trade-off |

Candidate features are evaluated through ablations and matched-input comparisons. Lightweight learned prioritization and on-device personalization are **deferred until suitable independent labels and validation data exist**.

## How the system fits together

```mermaid
flowchart LR
    S["Input<br/>Synthetic scenes / recorded RGB-D / Astra interfaces"]
    P["Perception<br/>Objects + depth evidence"]
    T["Spatial state<br/>Tracking + uncertainty + events"]
    R["Matched comparison<br/>A / B / C schedulers"]
    V["Implemented output<br/>Virtual wrist + dashboard"]
    U["Measured device link<br/>UNO Q USB / virtual-only service"]
    H["Next hardware gate<br/>MCU + drivers + physical motors"]
    S --> P --> T --> R --> V
    R --> U
    U -. "not yet physically validated" .-> H
    classDef current fill:#163b45,color:#effcf9,stroke:#438e8a
    classDef pending fill:#fff4e5,color:#583b1a,stroke:#bc8440,stroke-dasharray:5 5
    class S,P,T,R,V,U current
    class H pending
```

RGB and depth remain separate until calibration and temporal correspondence are supported by evidence. Unaligned RGB detections receive **no invented metric distances**. Unknown camera motion inhibits directional guidance; a highlighted sampled region is not a verified safe route.

## Milestones completed

**Completed means implemented or measured within the evidence scope shown—not complete hardware validation.**

| Milestone | What the work produced | Evidence |
|:---|:---|:---|
| **01 · Reproducible foundation** | Synthetic RGB-D input, depth-sector alerts, deterministic replay, logical four-motor output and source/input hashes | [Phase 0 verification](results/phase0/summary.json) |
| **02 · Scheduling research engine** | A/B/C, staged risk scoring, ten scenario families, threshold sweeps, feature ablations and error analysis; **4,200 runs over 200 synthetic sequences** | [Measured research report](results/research_engine/REPORT.md) |
| **03 · Literature and research framing** | **21-paper evidence register**, system comparison, narrowed research gap, mathematical methods and a LaTeX manuscript with explicit missing-experiment sections | [Evidence register](docs/research/EVIDENCE_TABLE.md) · [Manuscript](manuscript/latex/main.tex) |
| **04 · Audit and correctness fixes** | Reproduced weaknesses; tightened motion/identity fields, depth support, source-health recovery and delayed-ACK admission | [Audit](docs/audit/2026-11-03_AUDIT.md) · [Fix verification](docs/phase2/PHASE2A_REPORT.md) |
| **05 · Recorded spatial perception** | Hash-pinned YOLOX-Nano CPU inference, registered RGB-D ingestion, object-depth association, conservative tracking, scene/event representation and virtual wrist feedback | [Phase 3 report](docs/phase3/IMPLEMENTATION_REPORT.md) |
| **06 · Common-budget experiments** | **3,120 separate synthetic runs over 130 sequences**, eight variants and three notification ceilings; adverse calibration and timing outcomes retained | [Phase 3 results](results/phase3_synthetic_v2) · [Methods](docs/phase3/METHODS.md) |
| **07 · Reliability and edge preparation** | **1,170 historical comparisons reproduced**, 936 event records, **1,560 calibration-candidate runs**, motion diagnostics, deployment profiles, native C++ wrist logic and mock BLE | [Phase 4 acceptance](docs/phase4/ACCEPTANCE.md) |
| **08 · Camera and UNO software integration** | Astra-specific acquisition interfaces, calibration-gated fusion, bounded queues, source/inference deadlines, raw recording/replay, shared dashboard and virtual-only UNO USB service | [Software acceptance](docs/phase5/ACCEPTANCE.md) |
| **09 · Early device measurements** | Actual Astra **RGB** capture and **100 real UNO Q Linux USB acknowledgments**; failure attempts preserved separately | [Evidence and limits](docs/phase5/SOFTWARE_HANDOFF.md) |
| **10 · Lab bring-up preparation** | Product-label inventory, exact-device compatibility matrix and staged camera/board/electrical checklist | [Inventory](docs/phase5/HARDWARE_INVENTORY.md) · [Bring-up plan](docs/phase5/BRINGUP_CHECKLIST.md) |
| **11 · Live RGB on the edge board** | Exact Astra identity, bounded shared-memory capture, structured telemetry, fault recovery and private recording/replay; no depth substitution | [Phase 6 implementation and gates](docs/phase6/IMPLEMENTATION_REPORT.md) |
| **12 · RGB perception and tracking** | Actual CPU model comparison, bounded inference process, typed RGB observations, conservative image-space tracking/motion and sustained board measurements | [Phase 7 report](docs/phase7/IMPLEMENTATION_REPORT.md) · [Reproduce](docs/phase7/REPRODUCE.md) |
| **13 · Hazard evidence and virtual delivery** | Bounded temporal evidence, explicit unavailable states, versioned risk policy, virtual intents/ACKs; **720 matched synthetic configuration runs over 80 sequences** with adverse outcomes retained | [Phase 8 report](docs/phase8/IMPLEMENTATION_REPORT.md) · [Methods](docs/phase8/METHODS.md) |
| **14 · Wearable communication software** | Versioned CRC protocol, shared host/native/USB/BLE interfaces, two-button safety logic and XIAO firmware; USB/BLE/no-actuation builds pass | [Phase 9 report](docs/phase9/IMPLEMENTATION_REPORT.md) · [Wiring gates](docs/phase9/HARDWARE_AND_WIRING.md) |
| **15 · Unified diagnostic runtime** | One config-selected coordinator, safety supervisor, bounded logging, end-to-end native ACK traces, fault scenarios and exact serialized replay | [Phase 10 report](docs/phase10/IMPLEMENTATION_REPORT.md) · [Run/reproduce](docs/phase10/REPRODUCE.md) |
| **16 · Calibrated depth architecture** | Interchangeable adapters, strict units, clock pairing, calibration tools, robust association and temporal distance tests; explicit missing-depth behavior | [Phase 11 report](docs/phase11/IMPLEMENTATION_REPORT.md) · [Reproduce](docs/phase11/DATASETS_AND_REPRODUCE.md) |
| **17 · Experimental software release** | 116-entry acceptance matrix, strict/private runtime inputs and logs, manual annotation review, exact frozen study replay, component profiles and uninstalled deployment template | [Phase 12 report](docs/phase12/IMPLEMENTATION_REPORT.md) · [Reproduce](docs/phase12/REPRODUCE.md) |
| **18 · Actual Astra driver investigation** | Exact ARM64/USB evidence and bounded native probe; SDK enumeration passes, device open still times out; no depth frames | [Phase 13 failed trial and next steps](docs/phase13/IMPLEMENTATION_REPORT.md) |
| **19 · Cane-mounted metrology tools** | Traceable profile bundles, masked surface/error checks, intrinsic/stereo/mount/clock/range tools and analytic controls; physical dataset remains empty | [Phase 14 report](docs/phase14/IMPLEMENTATION_REPORT.md) |
| **20 · Independent wearable channels** | v4 firmware, per-channel timelines/expiry, persistent emergency gate, five target build checks and native/PTY diagnostics; physical output remains unqualified | [Phase 15 report](docs/phase15/IMPLEMENTATION_REPORT.md) |
| **21 · Integrated runtime software** | Seven modes in the existing coordinator, v4 delivery queue, supervisor and causal timing; 40-frame native/replay match, 17 scripted fault/config controls and 30 recorded CPU frames; no new physical trials | [Phase 16 report](docs/phase16/IMPLEMENTATION_REPORT.md) · [Evidence](docs/phase16/evidence/checks.json) |
| **22 · Physical reliability preparation** | Optional Linux health feeds the existing supervisor; diagnostic endurance and mass/power/ACK tools; measured mount, power, cooling, cable and maintenance protocols; physical acceptance remains blocked | [Phase 17 report](docs/phase17/IMPLEMENTATION_REPORT.md) · [Build and risks](docs/phase17/BUILD_MAINTENANCE_AND_RISKS.md) |
| **23 · Prospective research replication** | Frozen protocol, independent-label/review tools, ten matched methods, 20 held-out seed blocks, exact serialized replay, calibration shift diagnostics and 1,359 inferred failure cases; adverse outcomes retained | [Protocol](docs/phase18/PROTOCOL.md) · [Results](results/phase18_report_v2/REPORT.md) |
| **24 · Research release assurance** | 29 capability rows, 18-mode FMEA, 503 supervisor controls, native-only release modes, accessible review drafts and reproducible bundle; no physical or participant clearance | [Final audit](docs/phase19/FINAL_AUDIT.md) · [GO/NO-GO](results/phase19_assurance/GO_NO_GO.md) |

Phase reports preserve their original dates and historical status wording. The software and evidence through this preparation milestone are committed in this repository; older “local/uncommitted” notes describe their phase-start state.

## Phase 8: fewer cues can conceal missed hazards

**338 local tests pass; 336 pass on the board.** Hardware/optional-asset skips are
reported separately. The three original algorithms remain intact; nine comparison
settings share input events and delivery limits.

![Synthetic hazard and false-cue comparison](results/phase8_synthetic_v1/analysis_split/tradeoff.png)

In the same-score comparison, uncertainty gating reduces false cues **15 → 9**,
but changes **four late alerts into four complete misses**. Both settings have23
missed-or-late episodes. These are32 synthetic hazard episodes across40 heldout
sequences, not real mobility outcomes. The added matched control is explicitly
post-hoc. See [results and limitations](docs/phase8/IMPLEMENTATION_REPORT.md).

Actual board checks cover81 live RGB frames and45 replay frames with no unsupported
spatial intents, plus a76-frame persistent-release smoke. Real RGB has no validated
depth here, so the hazard engine abstains. Host/board outcomes match; regenerated
input byte hashes differ by tiny floating-point values and are reported as a failed
portability check. [Exact gates](docs/phase8/evidence/acceptance.json) ·
[Remaining risks](docs/phase8/AUDIT.md) · [Reproduce](docs/phase8/REPRODUCE.md)

## Phase 9: the wearable software is ready for a wired bench

The host and controller now share a40-byte CRC protocol with explicit enable,
freshness, ACKs, STOP, faults and two-button events. The firmware reuses the existing
pattern/duty core. USB and optional secured BLE use the same host interface.

| Verified software | Still requires hardware |
|:---|:---|
| XIAO USB/BLE target builds; unapproved physical build rejected | Flash/boot behavior and actual secure pairing |
| Four logical channels, buttons, watchdog/duty and transport fault tests | Four drivers, motor ratings, accessible cutoff and current margin |
|200 serial-adapter exchanges over a host pseudoterminal, median2.55ms | Actual USB/BLE/electrical/mechanical latency |

These timing results are software-only. The selected XIAO and complete motor
assembly have not been qualified. Current driver documentation does not confirm
accessible EN on the photographed revision; that cutoff gate must close before
physical enable. [Protocol](docs/phase9/PROTOCOL.md) ·
[Try without hardware](docs/phase9/REPRODUCE.md) ·
[Hardware test procedures](docs/phase9/HARDWARE_TEST_PROCEDURES.md)

## Phase 12: a release people can examine

The release includes strict input parsing, private runtime logs, independent manual
annotation/review tools, source-matched replay, component profiling and a headless
Linux deployment template. **No service was installed or enabled.**
[Linux CI passed on actual Python 3.11–3.14](https://github.com/ADITYADEV4145/EchoTouch/actions/runs/46204146928).
The release also fixes the old Pillow dependency pin; the patched 25-package
advisory scan reports no known advisories, with its scope documented in the report.

![Synthetic baseline and ablation comparison](results/phase12_report_v2/comparison.png)

The 10-method study reuses 90 synthetic sequences. On 40 held-out hazard episodes,
uncertainty gating has **6 complete misses and 26 late alerts**, versus **4 and 22**
for fixed-risk scoring. Fewer false cues do not establish a safety improvement.

[Full acceptance matrix](docs/phase12/evidence/acceptance.csv) ·
[Failure register](docs/phase12/AUDIT_AND_FAILURE_REGISTER.md) ·
[Annotation workflow](docs/phase12/ANNOTATION_PROTOCOL.md) ·
[Deployment gates](docs/phase12/DEPLOYMENT.md)

## Phase 11: depth with explicit evidence limits

The new sensor API preserves raw units, timestamps and calibration provenance across
Astra, recorded and synthetic sources. It rejects stale or mismatched measurements,
keeps uncertain RGB-depth pairs approximate, and clears metric history on dropout.
Calibration tools generate reviewable candidates; they cannot enable live guidance.

![Synthetic distance-filter checks](results/phase11_depth_v3/synthetic_temporal.png)

This figure is **synthetic**. The existing TUM development replay supplies real raw
depth diagnostics, with **zero qualified metric hazards** under the new checks.
The next physical milestone is resolving Astra depth initialization, then measuring
units, alignment, repeatability and latency on the actual target.

[API and architecture](docs/phase11/DEPTH_API.md) ·
[Calibration methods](docs/phase11/CALIBRATION_AND_METHODS.md) ·
[Hardware gates](docs/phase11/BRINGUP.md)

## Phase 10: one diagnostic runtime

```text
Existing camera/replay → perception and tracking → hazard evidence
                                               ↓
                       safety supervisor → native command → ACK
                                               ↓
                               bounded traces and diagnostics
```

Synthetic integration freezes40 measurement frames, sends three accepted native
commands and reproduces the same input bytes and logical decisions in replay.
Twelve fault cases exercise explicit degradation/fault outcomes. The real recorded
CPU path processes30 RGB-D pairs while its metric-to-wearable route remains inhibited.
These are software and recorded-data results, with physical output disabled.

Run the headless simulation from the repository root:

```sh
uv run --frozen --all-extras python -m echotouch.run \
  --runtime-config configs/phase10/simulation.json --activate \
  --output results/local/runtime-demo
```

`--activate` permits native simulated output only. Physical guidance cannot be
enabled through config, CLI or the read-only dashboard. The fresh ADB scan had no
board; new real-device and long-duration validation remain open.
[Architecture/state machine](docs/phase10/STATE_MACHINE.md) ·
[Exact gates](docs/phase10/evidence/acceptance.json) ·
[Reproduce without hardware](docs/phase10/REPRODUCE.md)

## What we have measured

| Evidence class | Observation | What it establishes—and its limit |
|:---|:---|:---|
| **Software verification** | **452 passing tests locally**; earlier Phase 8 **336 passing on ARM64**, with explicit hardware/asset skips | Tested software contracts, including deployment tests. Real-camera checks run separately; unit tests do not validate physical electronics; Phase 12 has no current board/depth validation. [Phase 12](docs/phase12/IMPLEMENTATION_REPORT.md) |
| **Real recorded RGB-D** | **30 TUM frame pairs → 198 estimated detections**, zero runtime errors in the final software smoke run | Recorded perception-to-scheduling integration. Detection counts are not accuracy scores; TUM calibration is not Astra calibration. [Run](results/phase5_offline_v5/summary.json) |
| **Actual camera RGB** | **79 frames at 1280 × 720** during a three-second native probe | Historical color-only probe. New sustained RGB and recovery evidence is in [Phase 6](docs/phase6/IMPLEMENTATION_REPORT.md); actual Astra depth remains unverified. [Report](docs/phase5/SOFTWARE_HANDOFF.md) |
| **Actual RGB perception** | **2,199 observations / 180 s**, **12.2/s**; inference median **39.16 ms** on two CPU threads | One board/run; zero confirmed live tracks, no identity/accuracy labels. Raw capture remained ~30 FPS. [Phase 7 evidence](docs/phase7/IMPLEMENTATION_REPORT.md) |
| **Actual UNO Q USB** | **100 ACKs**, median **1.1543 ms**, p95 **2.5117 ms** round trip | One board/run, Linux diagnostic service, virtual output. This is neither BLE nor physical motor latency. [Raw summary](results/phase5_uno_v2/summary.json) |
| **Portable controller + mock link** | 30-frame replay with **three explicit duty-limit refusals** | Native logic exercised with virtual timing and mock BLE; no MCU flash or physical motor test. [Run](results/phase4_recorded_v7/summary.json) |

### A finding that changed the research direction

The more complex candidate did **not** consistently outperform simpler scoring. In a held-out synthetic comparison with the same ceiling of four patterns per eight-second sequence, Stage 3 missed or delivered late **23 of 40 hazards**, versus **20 of 40** for Stage 2. Poor depth and camera motion exposed calibration failures.

![Held-out synthetic comparison by scenario family: Stage 3 has more missed-or-late hazards in poor-depth and intermittent-detection scenarios than Stage 2; both fail sensor-failure cases.](results/phase4_analysis_v4/regression.png)

*Descriptive synthetic results: five seeds per family, not independent users or real recordings. Full counts and conditions: [Phase 3 analysis](docs/phase3/IMPLEMENTATION_REPORT.md#synthetic-comparison-and-adverse-results) and [Phase 4 methodology](manuscript/latex/phase4_extension.tex). No automatic calibration fallback was enabled.*

## How we do the research work

The difficult work is making claims traceable, finding failures and deciding what the evidence actually supports.

- **Compare identical observations.** A/B/C receive matched inputs; budgets, cue definitions and event deadlines are recorded so reduced feedback cannot hide missed hazards.
- **Investigate mechanisms, not just totals.** Feature ablations, calibration strata, per-event traces and common-budget trials expose when complexity helps or hurts.
- **Keep failed experiments.** Configuration-lock failures, live helper disconnects, transport timeouts, rate refusals and unsuccessful model variants remain in the evidence trail.
- **Build failure behavior explicitly.** Test stale frames, timestamp disorder, missing depth, bounded queues, late ACKs, expired sessions and reconnect epochs. Do not carry old observations forward as current evidence.
- **Freeze what produced a result.** Locked dependencies, pinned model hashes, checked recording manifests, source snapshots, versioned configs, CSV/JSONL traces and regeneration scripts accompany experiments.
- **Respect statistical independence.** Frames from one recording are correlated. Synthetic template resampling is reported as template sensitivity, not population evidence or a participant study.
- **Separate predictions from labels.** Pretrained detections and estimated trajectories are never automatic ground truth. No real hazard precision/recall is claimed without independent annotations.

See [methods](docs/RESEARCH_ENGINE_METHODS.md), [decisions](DECISIONS.md) and [limitations](LIMITATIONS.md) for the reasoning behind these choices.

## Upcoming milestones

**Now → qualify the sensor and electronics. Next → collect independent evidence. Then → evaluate accessibility and research claims.**

| Order | Next milestone | Evidence required to close it |
|:---:|:---|:---|
| **1** | **Actual Astra depth** | Supported legacy OpenNI runtime on the selected host; real depth frames, exact units, invalid-pixel behavior and known-distance checks |
| **2** | **RGB-depth calibration and live pipeline** | Measured intrinsics/extrinsics and timing; sustained live RGB-D processing; disconnect/reconnect and sensor-failure tests |
| **3** | **XIAO MCU bring-up + one motor** | Verified wiring/power, explicitly authorized flash of compile-tested firmware, physical pause, independent cutoff and instrumented motor onset/off timing |
| **4** | **Four-motor haptic assembly** | Confirmed four-driver inventory, mux routing, current margin, bounded duty, pattern behavior and link-loss response |
| **5** | **Portable prototype qualification** | Power, thermal and endurance measurements; cable strain, CAD fit, cane-mount stability and applicable radio-separation requirements |
| **6** | **Controlled recorded/bench evaluation** | Independently annotated sessions, frozen development/held-out splits, matched-budget A/B/C comparisons, misses/false alerts and uncertainty analysis |
| **7** | **Accessibility and participant evaluation** | Accessible controls and pattern design, appropriate ethics/IRB determination, consent and a justified evaluation protocol |
| **8** | **Thesis and publication** | A manuscript supported by completed measurements, defensible prior-work comparison, reproducibility materials and explicit remaining limitations |

Learned prioritization, personalization and Qualcomm accelerator qualification are later, evidence-dependent work—not prerequisites to make the current deterministic system look complete. No completion dates or acceptance promises are assumed.

### Current hardware versus intended deployment

| Current bench inventory | Status |
|:---|:---|
| **Arduino UNO Q + Orbbec Astra Pro** | Observed devices used for the integration track. Camera RGB and UNO Linux USB were measured; real depth and MCU/motor behavior remain open. |
| **Four Adafruit PID1201 motors** | Four packages visible; physical operation untested. |
| **DRV2605L driver boards + TCA9548A mux** | At least two distinct PID2305 driver packages and one PID2717 mux confirmed visually. Four drivers are not yet confirmed; the mux is not a third motor driver. |
| **Two push buttons** | Visible; contact mapping, pause circuit and behavior unverified. |
| **VENTUNO Q + Astra Pro** | User-identified connected target; Ubuntu 24.04.4 ARM64 and real RGB capture verified during Phase 6. Qualcomm device-tree string is recorded in the report. OAK-D S2 remains unconfirmed. |

A protected battery/power assembly and a separate wrist BLE controller are not confirmed. Physical output remains disabled. Consult the [inventory](docs/phase5/HARDWARE_INVENTORY.md), [compatibility matrix](docs/phase5/COMPATIBILITY_MATRIX.md) and [bench protocol](docs/phase5/BENCH_PLAN.md) before hardware work.

## Try the software

### 1 · Run a hardware-free demonstration

Use Python within the declared **3.11–3.14** range and `uv`. Local validation has used Python 3.12/macOS arm64; CI defines a Linux Python-version matrix. These commands require no camera or motor assembly:

```sh
uv sync --frozen --all-extras
uv run --frozen --all-extras python -m pytest -q
uv run --frozen --all-extras echotouch-demo \
  --scenario approach --output results/local/approach-demo.json
uv run --frozen --all-extras python scripts/verify_phase0.py \
  --output results/local/readme-phase0-check
```

Use a new output path for each run. If the global cache is restricted, prefix commands with `UV_CACHE_DIR=.uv-cache`.

### 2 · Explore the experiments or recorded-data dashboard

<details>
<summary><strong>Synthetic A/B/C study — no external dataset required</strong></summary>

```sh
uv run --frozen --all-extras python scripts/evaluate_research.py \
  --output results/local/research-repeat
uv run --frozen --all-extras python scripts/analyze_research.py \
  --output results/local/research-repeat
```

Produces the 4,200-run synthetic study, metrics and analysis under a new path. Read the [experiment methods](docs/RESEARCH_ENGINE_METHODS.md) before interpreting the results.

</details>

<details>
<summary><strong>Recorded RGB-D perception and dashboard — optional assets required</strong></summary>

Acquire the hash-pinned model and permitted TUM subset using [Phase 3 reproduction](docs/phase3/REPRODUCE.md). Once the manifest and model exist locally:

```sh
uv run --frozen --all-extras python -m echotouch.run \
  --mode offline-virtual \
  --manifest data/phase3/tum-repeat/manifest.json \
  --output results/local/recorded-demo-new --duration 60 --port 8765
```

While the run is active, open `http://127.0.0.1:8765`. The 30-frame smoke sequence finishes quickly and closes its server; trace, timing and source artifacts persist. For a persistent static recorded dashboard, follow the `phase3.demo` workflow in the reproduction guide.

The dashboard exposes detections, raw depth, estimated object distances, uncertainty, A/B/C decisions and virtual motor states. Camera and UNO commands are in [Phase 5 reproduction](docs/phase5/REPRODUCE.md). Missing calibration keeps spatial distances unknown; physical mode is gated.

</details>

Do not commit identifiable footage, raw personal recordings, model weights or secrets. Local assets belong in ignored `data/` and `results/local/` directories; respect each dataset and model's terms.

## Research library

| Start here | What you will find |
|:---|:---|
| [Research question and prior work](docs/research/RESEARCH_GAP.md) | Established ideas, close precedents and the narrower contribution under investigation |
| [21-paper evidence register](docs/research/EVIDENCE_TABLE.md) | Verified publication links, system details, findings, limitations and relevance |
| [Research engine methods](docs/RESEARCH_ENGINE_METHODS.md) | Algorithms, labels, metrics, calibration, ablations and statistical scope |
| [Synthetic measured report](results/research_engine/REPORT.md) | Successful and unsuccessful comparisons with raw artifact links |
| [Current software handoff](docs/phase5/SOFTWARE_HANDOFF.md) | Implemented, simulated, measured and blocked requirements |
| [Architecture](ARCHITECTURE.md) · [Progress](PROGRESS.md) | Interfaces, units, historical phase records and engineering milestones |
| [Audit](docs/audit/2026-11-03_AUDIT.md) · [Limitations](LIMITATIONS.md) | Reproduced weaknesses, readiness gaps and unresolved claims |
| [LaTeX manuscript](manuscript/latex/main.tex) · [Build guide](manuscript/README.md) | Exploratory manuscript, phase supplements and compilation workflow |

```text
src/echotouch/      Perception, spatial state, risk, scheduling and virtual output
phase3/ · phase4/   Reproducible studies, calibration and reliability experiments
phase5/            Device diagnostics and virtual-only USB transport benchmarks
firmware/          Portable controller logic; not validated flashed hardware
configs/           Versioned experiment, asset and deployment configurations
tests/             Software contracts and regressions
deployment/tests/ Transport and deployment checks
results/           Versioned research evidence, including unsuccessful runs
manuscript/        Research writing, source verification and figures
docs/              Methods, literature, audits and engineering evidence
```

The manuscript retains research-assistance disclosures. No participant outcomes, novelty claim or publication acceptance is implied. No project license has been selected; obtain permission before external redistribution.

### Latest sensor investigation

The VENTUNO Q sees the Astra Pro, but the isolated depth driver trial still fails
before streaming. Software regression checks pass; physical calibration stays blocked.
See [driver evidence and next steps](docs/phase13/IMPLEMENTATION_REPORT.md).

### Calibration and cane-mounted measurement

The Phase14 calibration milestone added hardware-bound profiles, surface measurements,
clock and mount checks, and repeatable analysis tools. **Its test run passed509 tests,
with four hardware skips.** Physical depth/calibration is still blocked, so these checks
do not establish accuracy or enable cane guidance.

| Completed in software | Next physical milestones |
|---|---|
| Calibration and timing tools; masked surface checks; explicit uncertainty/failure reports | Resolve Astra depth driver; collect independent calibration and distance references |
| Analytic controls and session-based analysis | Validate alignment, clocks, mount stability and moving-cane sensitivity |

[Implementation and measured scope](docs/phase14/IMPLEMENTATION_REPORT.md) ·
[Lab protocol](docs/phase14/HARDWARE_PROTOCOL.md) ·
[Reproduce the software](docs/phase14/REPRODUCE.md)

### Wristband firmware and bench tools

Four channels now have independent pattern timing, amplitudes and command expiry.
The new firmware includes stop, duty/watchdog and emergency-latch handling, with USB
and optional secured BLE host tools. **548 software tests pass; four hardware tests
remain skipped.** XIAO target builds pass; no board has been flashed or motor powered.

The physical next steps are to confirm the MCU/four-driver inventory, review the
independent cutoff and power circuit, then run explicitly approved off-body tests.
[Implementation and evidence](docs/phase15/IMPLEMENTATION_REPORT.md) ·
[BOM and wiring](docs/phase15/BOM_AND_ELECTRICAL.md) ·
[Bring-up checklist](docs/phase15/BRINGUP_AND_VALIDATION.md)

### Integrated runtime and the next lab session

The software now connects acquisition, perception, risk scheduling, controller delivery
and telemetry through the existing coordinator. A frozen-input comparison checks what
was decided and acknowledged, while separate timing records show where host processing
time is spent. These are software and recorded-data checks; physical vibration latency
has not been measured.

![Recorded CPU stage timing: 30 dependent frames](results/phase16_analysis/recorded_latency.png)

Next are fresh VENTUNO Q RGB diagnostics, resolving the Astra depth-driver failure,
independent calibration, and reviewed off-body wristband tests. Moving-cane guidance,
physical endurance/power/thermal measurements and participant evaluation remain ahead.
[Launch and reproduction](docs/phase16/REPRODUCE_AND_DEPLOY.md) ·
[Hardware acceptance gates](docs/phase16/HARDWARE_ACCEPTANCE.md)

### Phase 18: fewer false cues can mean more complete misses

| Policy | Complete misses | Late episodes | False cues |
|---|---:|---:|---:|
| Same score, without the extra uncertainty gate | 8 | 101 | 95 |
| With the uncertainty gate | 24 | 89 | 63 |

These are **160 synthetic hazard episodes per method**, from 200 held-out sequences
in 20 seed blocks using known templates. They are not real recordings or participants.
The independent annotation workflow is ready; qualifying real hazard labels are absent.

![Synthetic comparison: keys follow the linked report table order](results/phase18_figures_v2/comparison.png)

Global calibration also hides poor-depth and camera-motion failure. The next research
step needs independent labels and continuous, meaningful moving-camera hazard data.
[Results and conditional intervals](results/phase18_report_v2/REPORT.md) ·
[Failure evidence and limits](docs/phase18/INTERPRETATION_NOTES.md) ·
[Reproduce](docs/phase18/REPRODUCE.md)

### Research demonstration readiness

| Activity | Current decision |
|---|---|
| Offline/native software demonstration | GO within its documented software scope |
| Fresh live RGB diagnostics | Supported code; target NOT TESTED in this release |
| Qualified physical subsystems and integrated bench | NO-GO: depth failure and missing physical evidence |
| Physical safety and fault acceptance | NO-GO: independent output/cutoff evidence missing |
| Institutional clearance and participant evaluation | NO-GO: institution, office and PI TBD; materials are drafts |

[Install and reproduce](docs/phase19/RELEASE_GUIDE.md) ·
[Bench validation](docs/phase19/BENCH_PROTOCOL.md) ·
[Accessible study drafts](docs/phase19/study/PROTOCOL_DRAFT.md)

No participant is recruited by this repository, and no prototype cue is validated as
a safe route. Software ACKs and simulated vibration remain separate from physical
output and user understanding. The negative Phase 18 findings above remain unchanged.
