# Post-result interpretation and analysis amendments

The primary protocol/config were frozen in9a5fad8 and tested infrastructure in f94512b
before running the2400 configurations. After inspecting results/initial figures:

1. Interpretation clarification: the common notification parameter is a rolling-window
   ceiling with an initial allowance. Each eight-second scenario starts a new scheduler.
   A four-cue allowance in that short scene can yield up to30 cues/min when normalized.
   It is NOT a measured sustained4/min system rate. No budget or result was changed.
   Session reset/burst behavior must be evaluated on continuous recordings later.
2. Initial illustrative case was the first gated missed-or-late event (a late event).
   The final illustration uses the first gated COMPLETE MISS and explicitly marks
   first matched cue or its absence. Both analysis/figure versions are retained.
   This affects case selection/visual presentation only, not any outcome/statistic.
3. Added a standalone analysis export of predeclared sensor availability/recovery
   endpoints already present in raw source-health traces, plus null physical metric
   status table. This code was completed after primary inspection. No primary method,
   label, split, calibration model, contrast or threshold was changed. Its separate
   publication source snapshot is retained alongside the measured primary archive.
4. A missing test-only json import while refining the illustrative case caused one
   fixture test to fail; the import was fixed and tests rerun. Draft lint errors were
   corrected. No failed experimental outcome was discarded or relabeled.

The same-score gate reduces false cues95→63 but changes complete misses8→24 and total
missed/late109→113. The no-increased-miss guard therefore fails in this sample. H1 fixed
risk versus fixed priority improves the combined count97 versus137 under the simulator's
future-trajectory/oracle-label assumptions; this is not an assistive benefit claim.
Gated versus fixed priority lowers burden and combined failures, but comparison with a
weak baseline does not establish gating is preferable to the same-score alternative.

Global calibration masks conditional failure: aggregate estimated measurement-correctness
ECE≈0.00376, while poor_depth≈0.71868 and camera_motion≈0.71832. Brier≈0.09580 overall
versus≈0.64987/0.65290 in those strata. These concern synthetic geometry-error labels,
not collision probabilities or measured hardware uncertainty. Confidence values and
label mechanisms are simulator-specific; no real detector calibration follows.

The no-motion ablation equals gating in aggregate; the camera-motion family has no
hazards and therefore cannot test moving-camera hazard recall. Low-light/backlight,
true ID switches, long-lived false detections, real moving-cane hazards, physical
transport and participant outcomes remain missing. Root-cause tags are overlapping
inferences, not independent reviewed ground truth. The historical23-versus20 result
remains visible with its original settings and denominator.

5. Availability audit caught a legacy event/state mismatch: raw Phase12 legacy counters
   report20/220 unknown ticks because StepResult.health is an edge notification, whereas
   newer availability is a state. The corrected secondary_v2 reconstructs the documented
   initial healthy latch solely from legacy sensor_unknown/sensor_recovered events. It
   retains raw_event_or_state_detected_ticks and reports the reconstructed state count
   separately. Primary metrics/traces/cues and prior secondary export are unchanged.
   The initial all-method equality assertion failed and exposed this semantic error;
   it was not hidden by changing historical measurements or proposed policies.
