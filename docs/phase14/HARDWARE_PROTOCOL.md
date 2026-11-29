# Physical metrology protocol v1 — BLOCKED

No real calibration images or independently measured range dataset has been collected
for this phase. `physical_ranges.json` is deliberately empty. Never replace missing
observations with model predictions, colorized depth or synthetic geometry.

1. Resolve Phase13 device_open with a genuinely supported causal driver change. Retain
   pinned SDK/archive/ELF/config/USB evidence and failure logs; verify working RGB before/
   after. No blind firmware/global driver patch. Obtain valid depth with explicit units,
   sentinels, negotiated formats/resolutions, source/epoch/clock semantics and device IDs.
2. Define intended operating range from actual valid streaming modes and independent
   range checks; do not inherit another model's nominal range. Use a stable fixture,
   independently measured planar calibration target square size with instrument/error
   record, locked focus/resolution and diffuse lighting. Keep raw/private capture hashes,
   temperature/warmup/illumination/environment, timestamps and an operator log.
3. Preassign entire sessions/recordings to development or held-out evaluation. Capture
   ≥10 usable fit board views covering image area/distance/tilt and separate held-out
   sessions; never split adjacent frames into independent fit/evaluation subjects.
   RGB and depth-imager IR/intensity intrinsics require the corresponding physical
   imager. If no supported depth intensity/calibration access exists, mark depth
   intrinsics BLOCKED; colorized depth is not a substitute.
4. Use `corners` then `intrinsics`; retain failed detections. Reprojection fit and held-out
   pose-fit residuals are distinct. Inspect optical distortion/edge coverage and report
   poor fits. Do not install profiles from a fit PASS alone.
5. For extrinsics, record independently timed matched target views with the same physical
   corner order/size and explicit pair IDs. Use fixed separately fitted intrinsics,
   `stereo`; save depth→RGB and its inverse. Validate alignment on separate surveyed
   correspondences with Phase11 `alignment`, including edges/occlusion/near/far. Report
   one-use pairing deltas and independent clock error; do not assume shared exposures.
6. Survey a right-handed cane fixture frame, actual camera optical pose near the handle,
   target coordinates and mount ID. Use ≥4 noncollinear independent points with enough
   depth/angle diversity, `mount` fit plus held-out position/orientation tests. Document
   reference instrument resolution/error and camera-point calibration uncertainty.
   A fit from unqualified camera coordinates cannot qualify the mount. Photograph the
   mount privately with dimensions/strain relief; no conceptual CAD fit claim.
7. Range experiment: preselect ≥5 distances spanning the measured operating domain,
   ≥3 independent repositioned sessions per condition for exploratory reporting. Plan
   more truly independent blocks before statistical inference (CI requires≥5 plus a
   justified independence design). Within each fixed target/pose/condition record a
   predeclared fixed-duration sequence, preserving dropped/invalid/unavailable frames.
   The reference instrument must measure the SAME axial plane or radial surface quantity
   as the estimator, from the optical origin; document offset/error. A tape from the
   enclosure edge or a single center pixel is insufficient. No walking test required.
8. Factor conditions: stationary camera/cane, slow motion, normal sweeps, rapid turns,
   tilt, vibration, partial occlusion, loosened mount and changed height; use supervised
   bench fixtures. Material: diffuse/matte baseline, dark, reflective; vary angle/edges,
   illumination/environment and predefined warmup bins. Keep geometry/reference trace
   independently observed while moving; if no synchronized external reference exists,
   label motion accuracy BLOCKED, not ground truth from the camera itself.
9. Characterize clocks with external common events visible to both streams and independent
   reference timing/error. Capture fit and held-out events across warmup/duration; measure
   residuals/drift, drops, wrap/reset/disconnection. Expire/invalidate clock maps on drift.
   Report fitted rate and empirical residuals separately from accepted timing bounds.
10. Repeat matched held-out range/alignment/mount checks after motion, remount, warmup and
    reconnect. Use `drift`; outside a predeclared screening threshold invalidates candidate.
    Unit/profile/mode/source/mount/clock/sensor failure must withhold metric guidance.

Use a per-session signed operator/equipment/reference log. Log raw errors unchanged,
missing evidence, unsuccessful fits, excluded data and predefined reasons. No automatic
calibration fallback or ego-motion claim. Thresholds in Phase11/14 are provisional;
predeclare application-specific acceptance after feasibility data, freeze it before
held-out evaluation. An independent review must authorize any future live qualification.
Human mobility/recognizability studies need separate ethics/IRB determination and protocol.
