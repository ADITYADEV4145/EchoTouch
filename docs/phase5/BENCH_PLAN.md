# Staged bench protocol — not yet performed

Only a stationary supervised laboratory rig is in scope. No uncontrolled mobility
trial or personal safety reliance. Hardware-dependent tests begin after wiring and
power verification. Keep simulated, recorded, camera bench and physical motor runs
in distinct output directories and explicitly label their evidence class.

## Frozen capture/annotation contract

For each recording, save raw observations (host/device/presentation clock domains,
sequence, stream presence, raw depth units), SDK/library/firmware hashes, camera
serial and modes, calibration evidence, host/UNO versions, config, source hash,
errors and independent ground truth. A recording is an independent unit; correlated
frames are not subjects. Labels must be manually checked against surveyed distances
and external timing/video, with disagreements retained for adjudication. Predictions
must never become automatic hazard labels. No identifiable raw recording is committed.

Annotation CSV: recording_id,event_id,actor_id,event_class,start_s,end_s,
relevance_deadline_s,direction,measured_distance_m,distance_error_m,measurement_method,
annotator,adjudication,visibility,exclusion_reason. Nulls remain unknown. Freeze the
hazard/relevance definition and deadline before comparing schedulers. Exclusions
(e.g. calibration invalid, no independent timing) must be recorded with counts;
sensor-failure trials must not be excluded merely because performance is poor.

Use separate development and held-out recordings, grouped by session/site/person.
Do not split neighboring frames across training/calibration/evaluation. Tune no
weights on held-out results. Existing synthetic scenario labels remain synthetic.
No learned priority stage is added without independently justified labels/splits.

| Scenario | Ground truth / instrument | Verification outcome required |
|---|---|---|
| Empty scene | Annotated static rig, no relevant actors | False/health alerts and reason codes |
| Stationary obstacle | Surveyed0.5,1,2,3m positions where camera range permits | Axial depth error, unknown pixels, event recall and time |
| Multiple obstacles | Surveyed locations, direction and visibility | Matched relevant-event recall, suppressed/redundant cues |
| Person approaching | External time/distance reference with consent | Closing velocity/TTC validity and timely event notification |
| Crossing object | Independently annotated crossing interval/direction | Direction consistency and false relevance |
| Moving camera/static scene | External motion reference | Ego-motion failure/unknown behavior; no false safe guidance |
| Camera disconnect | Timestamped unplug after supervised setup | Source stops, unknown status, no stale output |
| Depth interruption | Injected loss first, actual stream loss later | No RGB-derived fabricated distance or stale scene |
| UNO disconnect | Timestamped USB interruption | Host timeout, explicit error; physical cutoff separately tested |
| Command interruption | Partial input, old session/late ACK then bench link loss | Virtual expiry now; actual independent MCU off timing later |

## Comparison and analysis

Replay exactly the same recorded input through A/B/C with equal ceilings, using
existing event/scheduler evaluation tooling and a versioned independent-label
adapter after data collection. Include the health-notification budget explicitly.
Measure event-level precision/recall, missed and late hazards, redundant cues,
alerts/minute, conditional latency and misses together, uncertainty strata and
stage overhead. Preserve raw decisions, not only aggregate successes. Stratify
range, occlusion, density, depth quality and motion. Ablate individual candidate
features under the same frozen recordings/budgets; report adverse outcomes too.

With few recordings report descriptive paired differences and uncertainty, not
frame-based p-values. Once independent recording count is sufficient, use paired
recording-cluster resampling with disclosed interval method/seed and multiplicity
plan; repeated seeds on one scenario are not independent recordings. Predefine
sample-size/power from a pilot before any confirmatory superiority claim.

## Acceptance before physical demonstrations

1. Match product, units, calibration and timing against independent measurements.
2. Qualify the host runtime and measure sustained stream/inference rates and gaps.
3. Validate one driver/motor's voltage/current and independent timeout/pause with
   instruments; then expand to four channels and record motor onset/off latency.
4. Characterize disconnect, process hang, board reboot, stuck input and low battery.
5. Measure power/thermal/endurance and enclosure/radio requirements.
6. Review accessible controls/pattern intelligibility and ethics approval before
   participant procedures. Bench timing does not establish accessible usefulness.

No entries above may be reported as passed from the software unit suite alone.
