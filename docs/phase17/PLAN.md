# Phase17 — physical reliability preparation and health instrumentation

Base cec7b09. New layout: camera near cane handle, VENTUNO Q carried separately,
cabled camera and wireless wristband. This supersedes compute-on-cane concepts, not
historical experiments. User previously deferred hardware checks; no fresh target,
physical measurements, wiring, actuation or service installation is part of this run.

Acceptance defined before implementation:
1. Preserve existing Coordinator and default/schema1 replay behavior. Optional bounded,
   read-only Linux health sampling must report absent sensors as unknown. Exact labels,
   units, monotonic time and telemetry provenance; no arbitrary temperature safety limit.
2. Feed configured resource/thermal/power violations and mandatory sensor loss to the
   existing supervisor; revoke permission and stop output. No auto-recovery/unlock.
   Never infer mount/calibration validity from host health.
3. Progressive diagnostic-only endurance harness reuses Coordinator, rejects real
   transport/activation and flags duration/frame-limit truncation. No automatic stage
   escalation; final intended-use duration and physical thresholds remain unapproved.
4. Analyze traceable measured masses/positions, same-domain power samples, and keyed
   wireless sends/ACKs without duplicate inflation or clock mixing. Missing evidence
   blocks conclusions. Synthetic controls explicitly separate from physical results.
5. Mechanical/mount/BOM/power/thermal/cable/BLE/motion/maintenance/build/risk documents
   contain measurement forms, stop criteria and PASS/FAIL/BLOCKED gates; no invented
   geometry, battery choice, CAD-fit, thermal performance or BLE qualification.
6. Official power references verified with conflicts noted. Run locked pytest/Ruff and
   affected native/frozen/recorded/historical replay, retain failures; meaningful human
   identity commit/push with no AI author/trailer.
