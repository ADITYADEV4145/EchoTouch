# Repository audit and stratified dataset register

Existing Phase8/12 provide threshold/fixed/temporal/legacyC/risk/gated/matched-score/
motion/dedup comparisons, exact serialized replay, events, metrics and fragile clustered
intervals. Phase12 manual annotations require complete coverage and two hash-bound
independent accepting reviews. Extend those contracts, not model-generated labels.
Historical Phase4/5 and Phase8/12 artifacts remain immutable. In particular the earlier
23 versus20 missed/late result and Phase8 gate-related late-to-miss conversion remain
visible; no outcome is rewritten to claim progress.

Gaps: compact Phase12 trace omits full evidence needed for failure audit; annotation
contracts do not yet distinguish visible object/physical obstacle/actual hazard,
independent instrument truth or paired-annotator agreement; no independent real hazard
labels qualify. Simulator IDs/context/motion and future trajectory labels privilege
some methods. New seeds do not fix domain validity. Prior calibration includes raw
confidence assumptions; new probability metrics must bind a named target and fit-only
split. Existing moving-camera family has no hazards. Historical real RGB/depth replay
shows software abstention only, not real hazard recall. No notebooks are required for
reproduction: use versioned Python/config/source snapshots and CLI.

| Data stratum | Existing evidence | Scheduler hazard evaluation |
|---|---|---|
| Synthetic planar tracks | Project-generated,10 known families, independent latent simulator labels | Eligible exploratory matched-input comparison |
| Real static-camera recordings | No independently reviewed hazard benchmark in repository | BLOCKED; do not invent annotation files |
| Real moving-camera recordings | Private TUM30-pair smoke + prior captures; camera pose is not hazard truth | Diagnostics only; no hazard labels |
| Real cane-mounted recordings | No reviewed measurement/hazard dataset | BLOCKED |
| Supervised participant sessions | None; ethics/consent/accessibility requirements unresolved | NOT PERFORMED |

No new public dataset acquisition is needed for this software replication. The prior
license register is historical; do not infer a new license or redistribute private
recordings. Synthetic fixtures have no owner-selected project license yet. A manifest
must record exact source/hash/rights/split/group/calibration and annotation authority.
Real records stay unavailable until independently annotated/reviewed; model predictions
may be displayed only as model evidence, never promoted to truth automatically.

## Scene matrix (coverage, not completed real trials)

| Requested scene | Existing synthetic representation | Missing / next data |
|---|---|---|
| Static obstacles | stationary | Independent physical depth/extent/hazard reference |
| Moving pedestrian / approach | approaching analytic actor | Real pedestrian trajectories and reviewed hazards |
| Crossing | crossing | Real trajectory/identity evidence |
| Multiple hazards / clutter | crowded distractors; hazard count must be reported | Genuine simultaneous hazards and persistent false detections |
| Clear pathway | sparse; verify hazard denominator | Real negative complete coverage |
| Low light / backlighting | No pixels; NOT REPRESENTED | Real exposure/illumination recordings |
| Occlusion | partial_occlusion | Real object extent/visibility and independent hazard labels |
| Rapid camera motion | camera_motion perturbation only; no hazard episodes | Real/bench moving-cane hazard data and metrology |
| Depth dropout | poor_depth noise / sensor_failure partly | Separate RGB/depth flags, measured invalid masks |
| Camera disconnection | sensor_failure logical flag | Prior physical recovery scope; new integration trial pending |
| Tracking instability | intermittent observations; oracle identity retained | Actual ID switches/persistent false tracks |
| Controller loss | Existing native runtime faults, separate from scenario study | Physical radio/controller loss and external motor proof |

Do not mark partly represented cases fully covered. Intermittency is not an identity-
switch test, and logical sensor_ok failure is not a camera unplug or separate depth
failure. Motion, illumination, controller and user strata cannot be pooled into one
physical performance number.
