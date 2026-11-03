# Deployment evidence status — 2026-11-03

## Completed software/document checks

- Official product/runtime documentation reviewed; source URLs, access limits,
  contradictions and CAD hashes retained. This is not device compatibility testing.
- 129 local tests passed: 58 original research tests, 49 protocol fault tests,
  6 CAD parser tests and 16 bench-evidence/telemetry tests.
- Ruff lint/format passed. The separate deployment test command uses `python -m
  pytest` so the prototype package resolves without modifying the research package.
- The virtual protocol trace regenerates exactly, including lost ACK deduplication,
  source-silence STOP and disarmed reconnect. It contains injected battery/clock
  values, not physical observations.
- Phase 0 fixture/replay verification passed with outputs redirected to a temporary
  directory. Source, lock and original result hashes passed manuscript evidence checks.
  No measured research code/config/artifact was changed by this deployment work.
- Manufacturer STL bounds and associated STEP millimeter declarations were inspected.
  This is not CAD assembly fit or physical dimension validation. The conceptual
  OpenSCAD tray has not been rendered; it requires full board/fan height first.
- Hardware ledger validates structurally: **11 not_run, 0 pass, 0 fail**. No physical
  tests were attempted; an unrun test is neither a successful nor failed experiment.

## Open integration gates

No target OS/ABI, DepthAI wheel/source build, camera boot/streaming, QNN model/HTP
placement, live tracking/context, BLE bonding/GATT, status codec, real clock sync,
firmware, driver calibration, motor response, power, thermal or long-duration result
exists for EchoTouch. The MCU/module, exact motors, charger/cell/regulators, full
mechanical stack and acceptance limits remain to be selected/verified.

The current Arduino datasheet instructs ≥20 cm device-to-user separation. Chest
mounting requires manufacturer clarification/integration assessment. A CAD concept,
chip temperature rating or software test does not resolve that instruction.

Software clocks, timeout values and mock enable gates do not establish real-time
stop guarantees or acceptable physical exposure. Hardware adapters remain isolated
and unimplemented until strategy/bench evidence is reviewed. CI is configured;
no remote CI pass or completed wearable deployment is asserted.
