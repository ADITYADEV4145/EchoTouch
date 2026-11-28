# Phase 6 evidence index

All device runs were executed in this session on the user's connected ARM64 board
with actual Astra RGB. No images or private detection traces are published here.

- `environment.json`: actual target discovery, with the user/product identification
  distinguished from the literal device-tree string.
- `source_manifest.json`: runtime/config/lock file hashes; local and board runtime
  final source digest48ae7c69… match; earlier inference/replay uses manifest_v3. `deployment_snapshots.json` preserves versioned
  deployment ZIP hashes, including the unsuccessful first transport.
- `phase6-sustained-180s.json`: initial pipe/one-buffer actual run,19.19 FPS.
- `phase6-mmap-15s.json`: shared memory/one-buffer actual run,19.22 FPS.
- `buffer-comparison.txt`: real direct CVSession experiment,90 measured frames and
  five warm-up frames per buffer setting, fixed order1/2/4; no statistical inference.
- `phase6-sustained-final.json`: actual180s run containing user-confirmed physical
  removal/reconnection; five failures, one recovery. Not an uninterrupted benchmark.
- `phase6-record.json`: private45-frame recording/retention summary.
- `phase6-inference.json`: actual live CPU detector and virtual pipeline summary.
- `phase6-replay.json`, `replay-verification.json`: actual45-frame replay and exact
  ordering/timing/hash and safety checks. Counts are not accuracy scores.
- `hardware-final.txt`: separately opted-in2 real-camera tests, actual board.
- `tests-local.txt`:295 passed and2 hardware skips, locked local environment.
- `tests-board.txt`:293 passed and4 hardware/optional-asset skips, board environment.

Source ZIPs, RGB arrays, recording manifests/indices and detailed inference traces
remain in ignored local/board run directories. These are laboratory recordings
without independent hazard labels, not a redistributable research dataset.

`clean/` contains the final uninterrupted180s JSONL/summary; `clean-analysis/`
contains reproducible CSV, memory summary and figure. `final-inference.json` is
the final-source37-frame real RGB check. `cleanup.json` records released workers
and the untouched original board checkout.
