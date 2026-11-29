# Phase20 test results

Fresh checks ran on macOS26.5 ARM64/Python3.12 locked environment, starting at clean
b8540e85e7d3880669efd60c4bac00dc56b567be. Verification occurred before the audit commit;
source snapshots preserve parent+dirty context rather than claiming a future clean SHA.
Test-only/hygiene source formatting followed initial checks; full release suite and
source-freezing integration/release reruns are distinguished in the receipts.

| Check | Actual result | Limit |
|---|---|---|
| Initial full sandbox suite |684 PASS,5 skips,98.19s | Four hardware opt-ins plus loopback denied |
| Full suite including loopback after first hygiene tests |688 PASS,4 hardware skips,66.18s | No hardware opt-in enabled |
| Release full suite including four hygiene regressions |**689 PASS,4 hardware skips,64.96s** | Actual loopback exercised; no physical proof |
| Ruff lint / format |PASS;429 files already formatted | Source style only |
| Frozen offline lock / installed dependency compatibility |PASS;40 resolved /26 installed checked | No new vulnerability scan or clean-machine offline install |
| Phase0 fixtures/replay |PASS | Synthetic pixel fixtures |
| Historical Phase3 comparisons |1170 matched runs /936 event rows | Existing outcomes preserved, including adverse result |
| Frozen Phase18 replay |2400 configurations; exact logical trace/input+labels/heldout metrics/episode CSV match | Same host serialized inputs; CPU timings excluded |
| Current Coordinator integration/fault/replay |40 frames,3 native pattern ACKs,17 fault/config controls, abstract/input/policy/operator/feedback match | Native callbacks; resource/camera flags have explicit simulation labels |
| Existing private recorded CPU model replay |30 pairs,198 detection /351 track observations,zero qualified metric commands | One development recording; no real hazard truth or physical latency |
| Release assurance |503 supervisor cases,6 compiled native checks,4 release demos PASS | Supervisor matrix assumes operator revoked; actual revocation separately tested |
| Target firmware compile matrix |5 PASS: USB dry,BLE dry,HAL no-actuation,storage compile,expected physical refusal | CLI1.6.0/core1.1.12/XIAO Sense; no upload/radio/motor trial |
| Wall-clock lifecycle resources |300.00024s,51 successful sessions,PASS; RSS growth7MiB,FD growth0 | Repeated synthetic/native lifecycle, unactivated; own process only; not continuous sensor/thermal/endurance |
| ASan+UBSan host v3/v4 + negative control, macOS |INCOMPLETE: each binary timeout30s in sandbox and once unrestricted | No local ASan PASS; even deliberate failing control never produced diagnostic |
| Diagnostic service contract/live config |PASS | Existing template/config only; no service installed |
| Linux systemd unit syntax locally |UNAVAILABLE | systemd-analyze absent on Mac; CI checks structural fixture separately |
| Fresh ADB discovery |Successful command,zero listed targets | No current board/deployment inspection possible |
| Fresh Mac USB inventory |Empty SPUSBDataType | Does not prove owned inventory absent |
| Historical manuscript source/table export |21 entries/table source verification PASS | No new novelty review, experiment, manuscript conclusion or PDF accessibility claim |
| Remote modernized CI |PENDING at initial audit commit | Follow-up remote receipt must identify exact tested SHA/jobs |

Four explicit actual-camera test skips: Phase6 probe and live capture, Phase7 live model,
Phase10 live runtime. Calibration, motor/cutoff/BLE, power/thermal/mechanical/end-to-end
and participant gates have **no new physical PASS**, rather than additional implied
passes from their software fixtures.

[Structured checks](evidence/checks.json), [fault reports](evidence/faults.json),
[endurance samples](evidence/endurance-samples.csv), sanitizer logs/summary, build summary
and source/package hashes are retained in evidence/. Failed sandbox and unrestricted
ASan attempts remain. Fault report mechanisms distinguish actual native host/controller
errors from explicit simulated health/stop flags. These are not sensor/RF fault trials.

Reproduction commands are in BUILD_AND_CI.md; historical research replay:

```sh
export UV_CACHE_DIR=.uv-cache
uv run --frozen --all-extras python scripts/verify_phase0.py --output results/local/p20-repeat-phase0
uv run --frozen --all-extras python -m phase4.regression --output results/local/p20-repeat-historical
uv run --frozen --all-extras python -m phase18.run --replay results/phase18_study_v1/sequences.jsonl.gz --output results/local/p20-repeat-study
uv run --frozen --all-extras python -m phase12.compare results/phase18_study_v1 results/local/p20-repeat-study
uv run --frozen --all-extras python -m phase16.verify --recording --output results/local/p20-repeat-integration
uv run --frozen --all-extras python -m phase19.verify --output results/local/p20-repeat-release
```

The initial4200-run study and all historical plotting/LaTeX render commands were not
all rerun locally: existing source/table checks, targeted historical regression and
2400-run frozen study replay were used. CI retains the original study/analysis smoke.
This distinguishes **all available unit tests rerun** from rerunning every experiment
or independent validation campaign ever described in the repository.

## Final remote evidence

Both [research CI](https://github.com/ADITYADEV4145/EchoTouch/actions/runs/46223328149)
and [deployment CI](https://github.com/ADITYADEV4145/EchoTouch/actions/runs/46223328246)
passed for **dc065d2dbde67bb0b8c36c5dae04338c3362929f**. Research Python3.11–3.14
jobs each passed687 tests with6 skips (four hardware, two unavailable optional private
recording/model tests). Local689/4 includes those existing private assets. CI ran the
original research study/analysis smoke and frozen Phase12 replay comparison too.
Linux ASan+UBSan v3/v4 host harnesses exited0; the intentional heap-overflow control
exited1 with the diagnostic required by the classifier. Linux systemd-analyze fixture
exited0. [CI receipts](evidence/ci-results.json), [sanitizers](evidence/sanitizers-linux.json)
and [service result](evidence/service-linux.json) bind these narrower software claims.
The macOS timeout attempts remain INCOMPLETE; no physical/SDK/MCU HAL promotion follows.
A subsequent documentation-only receipt commit does not change the tested code.
