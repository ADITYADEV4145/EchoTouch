# Software acceptance — 2026-11-03

This checklist closes the software-only increment requested before hardware work.
It does not close full Phase5 physical integration requirements.

| Check | Actual evidence | Outcome |
|---|---|---|
| Locked environment | `uv sync --frozen --all-extras --offline`; `uv pip check` | Passed locally, Python3.12/macOS arm64 |
| Full regression suite | `evidence/tests.txt` | 269 passed; includes `tests` and `deployment/tests` |
| Lint/format | `evidence/ruff.txt`, `format.txt` | Passed |
| Adapter contracts | Phase5 camera/framing/recording tests | Passed with injected samples; native RGB separately probed |
| Native depth bridge | C++17 strict-warning syntax against vendor2.3.0.86 headers | Passed syntax only; runtime blocked |
| HTTP dashboard | `evidence/http-smoke.json`; actual browser inspected with recorded frame | Passed state, depth pixels/unknown, recording, malformed/origin rejection |
| Full entrypoint | `results/phase5_offline_v5` exact source archive | 30 frames,198 detections,30 depth frames,zero errors; no physical output |
| Prior comparisons | `results/local/phase5-regression/summary.json` | 1170 matches,936 event rows; no policy metric changes |
| Historical manuscript evidence | `evidence/historical-replay.txt` | 21 literature entries and original measured table verified |
| Archive preservation | `evidence/protected-verification.json` | 110 prior files unchanged; previous main preserved byte-for-byte in history |
| Manuscript | Desktop compiler, explicit main.tex | Successful compilation; no PDF accessibility certification |
| Actual UNO transport | `results/phase5_uno_v2` source-frozen100 ACKs | Measured USB/Linux service only; physical=false |
| Actual camera | RGB probe; later live EOF retained | Color capture verified; depth and sustained integration not accepted |

Earlier failed console-script test collection and the initial incomplete main-only
191-test run are retained separately. Final discovery now includes deployment
checks by default, giving269 tests. No test was deleted to reduce failures.

The final repeated smoke run v5 processed the same30 frames with198 detections and
no runtime errors. Its throughput15.024fps differs from v4's12.005fps; neither is
selected as a superiority result. The fixed figure/manuscript deliberately uses
v4, with both runs retained. Results vary with initialization/load; there is no
real-time guarantee or independent hazard accuracy claim.

Next work: actual supported depth runtime/calibration, sustained sensor failures,
verified power/circuit, one motor and MCU cutoff, four channels, then independently
annotated bench trials. Physical output remains unavailable until those gates pass.
