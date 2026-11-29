# Reproduce metrology software

From the locked repository environment; choose a new output directory every time.
No camera, board, network, motor or real participant is used by these commands.

```sh
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m pytest tests/test_phase14_metrology.py
uv run --frozen --all-extras python -m phase14.verify --output results/local/metrology-control
uv run --frozen --all-extras python -m phase14.tools range --input results/local/metrology-control/range_observations.json --output results/local/metrology-analysis
uv run --frozen --all-extras python -m phase14.tools range --input configs/phase14/physical_ranges.json --output results/local/metrology-physical-empty
uv run --frozen --all-extras python -m phase14.tools profile --input configs/phase14/astra_pending.json --evidence docs/phase13/evidence/target-trial.json --output results/local/metrology-pending
```

The analytic generator exports20 exact plane/ray observations at five axial distances,
9 negative controls, profile/geometry, clock/mount controls, CSV, JSON and exact source
snapshot. These are geometric correctness fixtures, not measured accuracy/independent
subjects. `range` produces per-session CSV and SVG; unavailable physical data reports
BLOCKED_NO_OBSERVATIONS with null accuracy/CI, not a zero-error physical result.

## CLI schemas (all inputs bounded strict JSON, max1MiB)

`python -m phase14.tools KIND --input INPUT.json --output NEW_DIR` supports:

- `corners`: schema1,kind `rgb` or `depth_intensity`, origin, board_inner_corners [cols,rows],
  square_size_m, square_size_reference, images[{path,sha256,session_id,split,pair_id?}].
  3–30 inner corners/axis,≤500 images,≤32MiB encoded/4,194,304pixels. Images must be
  genuine intensity from the claimed imager; labels alone do not prove provenance.
  split `fit` or `held_out`; duplicates/session leakage refused. Rejected views retained.
  Command consumes locally captured images; it cannot obtain depth from the failing SDK.
- `intrinsics`: {capture: full corners report,provenance: independent target/equipment record}.
  Uses only fit views; reports separately held-out residuals after per-view pose fit.
- `stereo`: {depth_capture,rgb_capture,calibration_path,timing,provenance}. Captures are full
  corners reports with unique identical pair IDs; calibration_path is Phase11 geometry
  containing explicitly fitted RGB/depth intrinsics. timing is [{pair_id,method:
  "independent_external_events",reference,delta_s,error_bound_s}]. Maximum |delta|+error
  5ms is a candidate screening choice; failure/nearest-pair-only evidence refused. Fit
  sessions only; independent held-out alignment still required. Save both R,t directions.
- `mount`: {camera_points,cane_points,reference,split:"fit"}; corresponding Nx3 metres,
  ≥4 noncollinear points. `Transform.inverse` supplies orientation/convention checks.
  Actual physical origin/axes and independent survey belong in the evidence record.
- `clock`: {sensor_s,reference_s,event_ids,reference_error_s,drift_bound_ppm,horizon_s,
  sensor_clock,reference_clock,provenance,correspondence:"independent_external_events"}.
  No auto-installation. Use held-out external events with `ClockStudy.drift_check` and
  call SurfaceEngine.unavailable on failure; acquire/review/reset before resumption.
- `range`: {origin:"physical"|"analytic",rows:[...],independence_design:null|string}.
  Complete row example is generated in range_observations.json; retain all keys. Use
  independent_physical reference_kind for real measurements and same reference_quantity
  as quantity. Null measured_m requires failure_reason. Preserve raw private measurements;
  split large studies into bounded files and explicitly combine by independent session.
- `drift`: {baseline,repeat,maximum_change,quantity,evidence}; matched measurements,
  quantity held_out_alignment_px/independent_range_error_m/mount_angle_deg. Positive
  screening outcome is not qualification. Choice of threshold must precede evaluation.
- `profile`: pending or filled Profile JSON; optional --geometry Phase11Calibration.json
  and repeatable --evidence PATH resolve companions. Reporter embeds matrices and inverse
  extrinsics, checks hashes and lists missing companions. No JSON boolean enables live.

Existing `python -m phase11.calibrate alignment --observations ... --output NEW.json`
consumes expected_uv/projected_uv, split=held_out and independent provenance. Do not
reuse fitted correspondences as held-out alignment. Existing Phase11 raw conversion,
registration, Synchronizer and adapters remain the source of acquisition contracts.

Surface API takes DepthFrame, explicitly depth-grid-bound boolean support, geometric
Calibration and Profile plus time/pair/mount/motion/ErrorBudget evidence. Use SurfaceEngine
at stream boundaries to latch faults. It accepts no bounding-box-only distance shortcut.
Downstream uses distance_m and quality/reasons; diagnostic fields cannot enable hazards.

Full regression: locked python -m pytest, Ruff check/format, phase4.regression,
phase11.verify (optionally private TUM manifest), phase10.verify and recorded_rgbd runtime.
See Phase12 REPRODUCE for original commands. No private frames/serials/vendor SDK binaries
should be copied into public evidence. Actual driver and all physical acceptance remain
separate from software PASS; see HARDWARE_PROTOCOL.md and HARDWARE_EVIDENCE.md.
