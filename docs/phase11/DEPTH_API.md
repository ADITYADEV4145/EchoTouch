# Depth API and evidence boundary (schema 1)

`echotouch.rgbd` extends the existing sensor bridge, box-depth estimator and tracker.
It does not replace RGB inference or activate the physical runtime. Python dataclasses
validate constructor inputs; JSON calibration loading rejects unknown fields through
the typed constructor. `phase11` contains offline experiments and candidate-report
commands, not a second live application.

```mermaid
flowchart LR
  A[DepthSource] --> B[Owned DepthFrame]
  B --> C[Validator]
  R[Timestamped RGB] --> D[Synchronizer]
  C --> D
  D --> E[Calibration and mount checks]
  E --> F[Robust ROI and uncertainty]
  F --> G[Existing Tracker and DistanceFilter]
  G --> H[Offline EvidenceFrame]
  E --> I[RGB only or unavailable]
```

## Sources and raw contract

All sources implement initialize, capabilities, start, read, stop and snapshot;
context managers clean up on exceptions. Capabilities distinguish unnegotiated from
streaming. `UnavailableSource` emits no frame. `SyntheticSource` and JSON replay
retain synthetic origin. `RecordedSource` supports existing hash-checked TUM PNGs
and the versioned raw JSON fixture format. `DepthSource` is the structural protocol
for future adapters; implement negotiated metadata and explicit unit references,
never a guessed common sensor profile.

`AstraOpenNI` wraps the existing `sensors.orbbec.OpenNIDepth` and C++ bridge. SDK
initialization/read run in a spawned process with explicit deadlines, one request
in flight and one shared 640x480 uint16 buffer. Small control messages accompany
copied pixels. Stop first requests cleanup, then terminates/kills a hung worker;
forced termination cannot guarantee SDK cleanup. Actual device recovery remains
unverified. Generic recorded file reads are size/count bounded, **not a real-time
filesystem deadline guarantee**. No vendor SDK is downloaded or flashed.

| Field | Meaning / validation |
|---|---|
| schema | Exactly 1 |
| frame_id, source, epoch | Identity, negotiated capabilities, restart generation |
| raw, width/height | Owned read-only 2D pixels, dimensions from capabilities; max 4,194,304 pixels |
| stride_bytes | Exact positive row stride, contiguous elements; padding allowed, allocation checked before copying |
| encoding / scale_m | `<u2` mm = .001; 100um = .0001; other uint16 requires documented scale; `<f4` meters = 1 |
| invalid_values | Explicit raw sentinels; nonfinite and nonpositive/out-of-range samples also unavailable |
| host_s | Monotonic host receive time; freshness clock, not exposure time |
| sensor_s / sensor_clock | Optional original sensor capture stamp and named clock; no inferred clock equivalence |
| calibration_ref | Must agree with source metadata; not a qualification receipt |
| validity | Optional bool or float0..1 support mask, threshold .5; not a calibrated detection probability |
| status / errors | Captured frame plus explicit error flags; flags invalidate eligibility |

Software depth range [.1,10] m, .25s maximum host age and .1 minimum whole-frame
valid fraction are configurable engineering policies, **not Astra specifications**.
Wrong dtype/scale/stride/buffer bounds fail before use. Invalid depth becomes NaN,
never a zero-distance obstacle. Validation rejects timestamp regression/repetition,
staleness, inadequate support and changed source/encoding/calibration/epoch. Changed
bindings remain latched until an explicit reset/reinitialization. No previous depth
is substituted after a failure. `DepthCapture.events` bounds frame count and elapsed
capture; consume it to completion or explicitly close the iterator on early exit.

## Pairing clocks

`ColorFrame` preserves RGB timestamps. Synchronizer holds at most4 frames per stream
(configurable1–16), consumes each at most once, never emits a regressing measurement
time within a clock, and reports stale/capacity/reset/disorder counts plus pending
unpaired frames. Source/epoch/clock changes flush queued pairs. No frame IDs imply
synchronization across sensors. Missing output is `None` (unavailable).

An explicit `ClockMap` implements `t_rgb = t_depth + offset`, with an independently
measured residual bound, expiry and origin. `estimate_offset` takes at least5 known
matched trigger/exposure correspondences, rejects estimated rate error >50ppm and
adds maximum observed offset residual to declared uncertainty. It must **not** be
fit from the same nearest-neighbor pairs being evaluated. Constant offset is a
limited model; refresh before expiry, and include future drift in the bound.

A common named dataset/synthetic clock permits offline identity mapping. Live clocks
require an explicit map. With no valid map, only host-arrival proximity is available
and the pair stays approximate; it cannot qualify metric fusion. Candidate pairs
must satisfy `abs(delta)+offset_uncertainty <= .020s`. Synced means a valid clock
relation and <=.005s; approximate means <=.020s or host-arrival-only; unavailable
means no admissible pair. These thresholds do not prove hardware synchronization.
Global closest matching can leave earlier frames unpaired; it does not maximize
recall. Remaining frames expire rather than being forced together.

## Fallback and runtime

A = qualified live RGB-D; B = recorded RGB-D offline; C = RGB-only metric unavailable;
D = sensors unavailable. S is a separate **synthetic test state**, never an operational
fallback. A is deliberately unreachable in this phase: source declarations, JSON
flags and successful adapter reads cannot override `live_hardware_not_verified`.
B may expose recorded diagnostics while all metric hazards remain unavailable when
alignment/uncertainty is merely publisher-declared. C/D clear metric tracking history.
Source/format changes need explicit `Fusion.reset()` after review; no automatic
promotion from C to A. Every FusionResult has physical_guidance=false, no ground
plane and no cane-to-camera transform. The existing Phase10 runtime is unchanged;
this module is an offline/diagnostic integration boundary, not an installed live-depth
route. A future compatible sensor still requires genuine calibration/measurement
receipts and a separately reviewed qualification path before physical guidance.
