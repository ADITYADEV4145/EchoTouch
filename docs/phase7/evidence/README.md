# Evidence index

- `providers.json`: actual target runtime/provider discovery; QNN absent.
- `benchmark.json`, `benchmark_frames.csv`, `paired_inputs.json`: actual paired
  Nano/Tiny one/two-thread cases,45 frames each. Counts are not independent trials.
- `phase7-live-optimized.json`, `live_latency.csv`, `live_diagnostics.jsonl`:
  actual180s RGB/inference/tracking run; telemetry contains no pixels.
- `live-analysis/`: derived CSV, finite memory/thermal summary and inspected figure.
- `phase7-replay.json`, `phase7-output-replay.json`, `verification.json`: actual
  recorded-input and explicit recorded-output functionality; no ground-truth labels.
- `phase7-tiny-deadline.json`, `phase7-tiny-final.json`: unsuccessful Tiny live
  deadline runs before/after correcting CLI failure reporting; preserved separately.
- `qnn-unavailable.json`: actual explicit provider failure before camera acquisition.
- `phase7-stress.json`: actual Nano on27 transformed-recording frames. These are
  synthetic degradations of a real recording, not natural-condition accuracy data.
- `phase7-final-smoke.json`: interim source-matched105-frame real RGB check.
- `hardware.txt`, `inference_fault_hardware.txt`: opted-in actual board tests;
  `tests-local.txt`, `tests-board.txt`: full suites with explicit hardware/asset skips.
- `source_manifest_measured.json`, `source_manifest_final.json`: runtime/config/lock
  hashes for measured long run and final source. source_manifest_smoke.json records
  the interim105-frame smoke. They deliberately
  differ because the failure-summary fix and analysis tools followed the long run.
- `cleanup.json`: no remaining owned processes; original board checkout unchanged.
- `figures/model_latency.png`: actual aggregate timing; `synthetic_overlay.png`:
  scripted illustration only, not a screenshot or camera evidence.
- `acceptance.json`: explicit scope/status for every acceptance and deferred gate.

Weights, RGB/NPZ recordings, private model-output traces and development source ZIPs
remain in ignored local/task-owned board paths. No footage is redistributed here.

`persistent_release.json` records the installed final source path/hash and real RGB
smoke, after restoring legacy registered preview without a detector. No startup
service was enabled.
