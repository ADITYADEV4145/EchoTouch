# Measurement model and validity

A calibration bundle comprises a versioned `Profile`, its canonical SHA256-bound
Phase11 geometric `Calibration`, and SHA256-bound evidence files. The bundle reporter
embeds geometry and explicitly inverted RGB→depth extrinsics. Missing companions are
reported; syntactically valid JSON does not establish a calibration. Profile fields
cover exact source IDs/VID/PID, optional serial/firmware/mode/resolution/format, units,
range/sentinels/quality, RGB/depth fit residuals, alignment error, mount ID/domain/pose,
UTC validity and host/sensor timestamp semantics/offset/error/pair tolerance. Private
serials/paths should be redacted only in a separately labeled public receipt, not altered
in the private hardware identity record. Resolution or scale change invalidates binding.

Optical frames use x right,y down,z forward; Z is axial metres. For undistorted ray
q=(x,y,1), measured point p=Zq and radial range r=||p||. `Transform` declares
p_to=R p_from+t (metres); inverse is Rᵀ and −Rᵀt. Legacy geometry stores depth→RGB;
bundle additionally exposes RGB→depth. Cane fixture is a separately surveyed
right-handed frame; it is not implicitly a world, gravity, ground or walking direction.
Mount fit uses noncollinear surveyed camera/cane point correspondences with a proper
SE(3) least-squares solution. Fit residuals are not independent pose validation.

An explicitly identified depth-grid support mask is eroded one pixel. Zero/saturated/
nonfinite/out-of-domain/low-quality samples are removed through existing DepthFrame
contracts. Require16 samples and70% valid eroded support. Before trimming, reject any
full-support Z spread>max(0.15m,0.1*medianZ) or adjacent discontinuity>0.15m. Do not
choose the closest cluster across an occlusion. Residual trimming uses max(0.01m,3MAD).
These conservative screening constants are engineering choices requiring sensitivity
analysis on independent physical data. Erosion does not prove segmentation accuracy.
Report median observed radial surface range, median axial Z and an actual support
point near the radial median. This is neither bounding-box center truth nor a guarantee
of nearest hazard range. The mask must identify the intended surface in the depth grid;
a same-sized RGB mask is insufficient. Provenance/source/calibration bindings required.

Raw spatial MAD and sample SD characterize within-mask dispersion, not temporal sensor
noise or accuracy. Unknown sensor/calibration/alignment/tracking/clock/motion/ray error
components abstain. For independently declared radial bounds b_s,b_c,b_a,b_t, relative
speed bound v, clock allowance u and pair delta d, use dt=|d|+u,
b=b_s+b_c+b_a+b_t+v*dt, angle=min(pi,ray_angle+angular_speed*dt),
B=b+2*(r_max+b)*sin(angle/2). This is a conditional engineering envelope under the
stated bounds/support/domain assumptions, not a statistical confidence interval.
Reprojection RMS/MAD/detection confidence cannot populate these bounds automatically.
The rotation term uses all support radii plus additive error. No RSS or sqrt(N)
confidence reduction. Unverified real bounds remain unknown, not zero.

Clock fits require independently matched external events, monotonic IDs/timestamps,
≥5 events spanning≥1s, an explicit reference error, drift allowance and≤1h horizon.
Fit affine reference=anchor+rate*(sensor-anchor). Rate outside±1000ppm is refused.
Maximum fit residual is empirical, not an out-of-sample bound. Study.error combines
that residual with the declared reference/drift allowances; the resulting candidate
needs independent held-out timing verification before any actual ClockMap is installed.
Nearest video frames and nominal FPS cannot construct timing truth. Existing bounded
Synchronizer remains the pairing authority. A new clock ID/reset invalidates its map;
failed external drift check must call SurfaceEngine.unavailable and reset/recalibrate.

SurfaceEngine reuses monotonic depth validation; source/epoch/format, clock disorder,
geometry/validity and mount faults latch until explicit reset. Missing/unpaired/stale/
occluded frames never return a previous distance. Payload includes value-or-null,
quality, origin, time, calibration/profile IDs, envelope/dispersion and reasons.
**Every live/recorded profile is currently unqualified. Only analytic synthetic fixtures
can emit a diagnostic metric value; physical_guidance is always false.** No scheduler
or motor activation is introduced. Reliable moving-cane ego-motion remains unverified.

## Analysis design

Retain each observation (including unavailable values), reference quantity/error/method/
evidence hash, session/recording/split, range, material, angle, warmup, environment,
mount, calibration and motion condition. Reject axial/radial reference mismatch,
duplicates and session/recording leakage. Report condition/range/session bias, MAE,
relative MAE, maximum observed error, repeatability SD, invalid fraction and failures.
Repeatability is only within a fixed reference/condition; it is not sample independence.
Warmup values are preserved for matched drift analyses, not hidden by frame averaging.

Held-out MAE averages within session then across sessions. A percentile bootstrap samples
whole sessions (2000 draws, fixed seed1401), only for≥5 available physical sessions and
an explicit independence-design statement. Otherwise CI is null. This minimum is an
engineering reporting rule, not assurance of adequate power. Correlated operator/site/
session blocks must be grouped at the actual independent unit before analysis. Report
failures separately from conditional available-only MAE; an all-failed session cannot
disappear from the failure denominator. Small-N intervals can be unstable. No hypothesis
test, participant inference or method-superiority claim arises from analytic fixtures.
