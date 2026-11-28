# Reproduce the experimental software release

Use the source checkout and existing frozen uv.lock, Python>=3.11 and a C++17 compiler.
No board, radio, motor or cloud connection is needed for synthetic verification.
Run commands from the repository root; every output directory must be new.

```sh
UV_CACHE_DIR=.uv-cache uv sync --frozen --all-extras
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m pytest -q
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff check .
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras ruff format --check .
UV_CACHE_DIR=.uv-cache uv pip check
uv run --frozen --all-extras python -m phase12.audit \
  --output results/local/phase12-upstream-repeat
uv run --frozen --all-extras python -m phase12.evaluate \
  --output results/local/phase12-study-repeat
uv run --frozen --all-extras python -m phase12.evaluate \
  --replay results/local/phase12-study-repeat/sequences.jsonl.gz \
  --output results/local/phase12-replay-repeat
uv run --frozen --all-extras python -m phase12.compare \
  results/local/phase12-study-repeat results/local/phase12-replay-repeat
uv run --frozen --all-extras python -m phase12.profile \
  --output results/local/phase12-profile-repeat
MPLCONFIGDIR=results/local/matplotlib uv run --frozen --all-extras \
  python -m phase12.report --study results/local/phase12-study-repeat \
  --profile results/local/phase12-profile-repeat --output results/local/phase12-report-repeat
```

Optional profile `--recording data/phase3/tum-fr1-xyz-smoke-v2/manifest.json` requires
existing private licensed TUM assets and pinned model from Phase7. Never fetch random
replacement weights or manufacture missing recordings. Without it only synthetic CPU
profiling runs. The existing actual model runtime regression remains:

```sh
uv run --frozen --all-extras python -m echotouch.run \
  --runtime-config configs/phase10/recorded_rgbd.json \
  --output results/local/phase12-recorded-repeat
uv run --frozen --all-extras python -m phase10.verify \
  --output results/local/phase12-runtime-repeat
uv run --frozen --all-extras python -m phase12.stages \
  --runtime results/local/phase12-runtime-repeat/summary.json \
  --output results/local/phase12-components-repeat
uv run --frozen --all-extras python scripts/verify_phase0.py \
  --output results/local/phase12-phase0-repeat
uv run --frozen --all-extras python -m phase4.regression \
  --output results/local/phase12-historical-repeat
uv run --frozen --all-extras python -m phase11.verify \
  --output results/local/phase12-depth-repeat
```

Phase11 optional `--recording` adds genuine recorded depth diagnostics; no live-depth
verification. Component tracking/scoring/scheduling timings are analytic16-object
host calls; native coordinator ACK timing is software-only with just3 commands.
Do not add nested stage percentiles or treat them as physical end-to-end latency.

Native sanitizer check (no physical HAL):

```sh
c++ -std=c++17 -O1 -g -fsanitize=undefined \
  deployment/phase12/native_sanitizer.cpp -o results/local/native-ubsan-repeat
results/local/native-ubsan-repeat
```

It tests100 software lifecycles/10000 unauthorized malformed packets with zero
actuator masks. ASan did not finish within the bounded local attempts; do not mark it
passing. Actual target MCU compile-only reproduction uses Phase9's pinned CLI/core
and `phase9.build`; see docs/phase9/REPRODUCE.md. Do not upload any image. New actual
USB/BLE/driver/watchdog/power/human tests require their own operator/hardware protocols.

## Which evidence to read

- phase12_study_v5 / phase12_replay_v5: final logical study and exact same-host replay.
 90 sequences*10 methods=900 runs. Earlier study_v1–v4 and replay_v2–v4 are retained
 development/source snapshots of the **same instances**, not additional subjects.
 V1 precedes primitive normalization; V2 fixes it; V3 adds reporting/performance code;
 V4 shortens metadata for lint, with identical logical digest to V3. V5 reruns the
 identical inputs with the patched Pillow13 lock; exact outcomes still match V4.
- phase12_profile_v3: final200-sample128-candidate CPU +30 recorded-model stage report;
 profile_v1/v2 are earlier descriptive evidence, not an optimization comparison.
- phase12_components_v3: isolated16-object timings and native ACK exports; v1 explicitly
 records an initial harness setup failure, with no performance result.
- phase12_upstream_v1: all83 historical gates, unmodified originals and source hashes.
- phase12_report_v2/dashboard.html: offline table/figure, no service or actuation controls.
- docs/phase12/evidence: exact replay, compile matrix, sanitizer availability, recorded
 runtime summary, current-host blocked preflight, native faults and acceptance matrix.

Each experiment stores Git SHA and truthful dirty state, source/config/lock archive,
OS/CPU/Python/runtime/provider, seeds/dataset/calibration/model/firmware applicability,
raw CSV/structured logs and summaries. Experiments performed during implementation
correctly record parent Git commit plus dirty=true; the exact source ZIP/manifest,
not an imagined clean commit, identifies their measured source. The eventual release
commit is read from Git; no self-referential commit hash is fabricated inside itself.
Input and label hashes and frozen primitive archives distinguish generation from
replay. CPU timings, PIDs, gzip headers and environmental details may vary; compare
logical digest and episode outcomes rather than whole-run byte hashes. Cross-platform
Phase12 frozen replay is NOT TESTED.

No private RGB/depth arrays, real semantic traces, weights, pairing secrets or compiled
binaries are redistributed. Public compressed sequence/trace files are synthetic.
The source package ZIP contains code/config/lock and analytic fixtures. A clean
checkout can run public synthetic work; private-data tests need licensed external
assets. The dataset source/license/annotation limitations remain Phase11's manifest.

## Point-in-time advisory scan

The initial25-package third-party inventory reported42 advisories in Pillow12.3.0.
The current constraint is Pillow>=13.0.0,<14; uv.lock pins13.0.0. Its follow-up scan
reports0 known advisories and0 skips. First-party EchoTouch, camera drivers, firmware
and unknown vulnerabilities are not covered. Raw before/after inventories/scans are
in docs/phase12/evidence. Never deploy historical pre-patch source ZIPs.

To repeat without changing project dependencies, export the installed third-party
name==version inventory (excluding local echotouch), then use the isolated pinned
PyPA tool: `UV_CACHE_DIR=.uv-cache uvx --from pip-audit==2.10.1 pip-audit --no-deps
--disable-pip -r INVENTORY.txt --format json --output NEW_REPORT.json`. This queries
the advisory service and needs network; no --fix flag is used. Treat results as
point-in-time version advisories, not a security certification.

The final patched release bundle is results/phase12_release_v2. Its source and
artifact manifests are the current verification index. release_v1 is a pre-patch
development snapshot: its original documentation hashes describe then-current draft
files, not the final docs. All earlier source ZIPs/metrics remain historical evidence;
only the patched checkout/current bundle is suitable for diagnostic deployment.
