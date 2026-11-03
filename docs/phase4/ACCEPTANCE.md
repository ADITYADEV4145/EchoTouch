# Phase 4 acceptance checklist

Software preparation evidence only; hardware readiness is explicitly blocked.

| Criterion | Evidence | Status |
|---|---|---|
| 1 Regression analysis | 1,170 hash-matched runs; 936 event rows; 574 non-timely event rows across policies/splits/budgets | Verified replay; upstream causality unobservable |
| 2 Calibration/moving camera | 1,560 candidate runs; known-geometry tests; 30-frame ORB/PnP replay | Simulation/recorded data; no validated motion accuracy or fallback |
| 3 DepthAI adapter | Injected validation/reconnect/recording tests, isolated SDK3.11 API probe | Software tested; actual device nodes/USB/calibration blocked |
| 4 Target profile | JSON profiles, read-only diagnostics, official matrix and isolated dependencies | Prepared; actual target unexecuted |
| 5 Firmware architecture | C++17 native core, strict-warning build and pattern/fault tests; register HAL | Simulation; MCU/board timer/electrical design missing |
| 6 GATT specification | v2 command/ACK/status/session codecs, fake client, mock link, freshness tests | Simulation; physical security/peripheral implementation missing |
| 7 End-to-end | 30 frames through actual detector to native controller/motor masks | Recorded CPU + simulated BLE/actuation; 3 duty refusals explicit |
| 8 Failure handling | Timestamp/depth/model/queue/ACK/disconnect/silence/priority/session tests | Deterministic software tests; no physical watchdog guarantee |
| 9 Reproduction | CLI scripts, frozen lock, assets, CSV/JSONL, PDF/PNG, source/result manifest | Local reproducibility; no new data labels |
| 10 Manuscript match | Phase4 supplement + figures, historical main preserved; successful compilation | Draft verified to compile; no publication-readiness claim |
| 11 Quality | Test log and Ruff check/format evidence | Applicable local checks; no target/toolchain matrix execution |

Release gates: exact approved wrist MCU and secure BLE stack; verified ERM/EN/power
circuit; actual VENTUNO OS/SDK/camera output calibration; independent host/device
watchdogs; ≥20 cm separation resolution; mechanical/thermal/electrical bench tests;
independent real hazard labels and ethics-approved participant evaluation as needed.
These gates are not waived by mock tests or manufacturer capability claims.
