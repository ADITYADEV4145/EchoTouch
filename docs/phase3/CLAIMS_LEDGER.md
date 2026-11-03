# Phase 3 evidence and claims

| Claim | Status and scope |
|---|---|
| Four Phase 2 audit fixes remain functional | Verified regression tests |
| Actual pretrained inference operates on real frames | Verified local CPU execution of pinned release on TUM PNGs; prediction correctness unverified |
| Registered real RGB-D ingestion | Verified stream/hash/unit/association behavior; approximate intrinsics, metric accuracy unverified |
| Scene/history/uncertainty/occupancy interfaces | Implemented and tested; sampled current-view evidence, not a world map or verified free space |
| Camera motion is handled | Unknown-motion inhibition/coordinate epochs tested, including synthetic yaw; actual compensation unimplemented |
| Predictive events | Tested on controlled verified-stationary fixtures; real moving-camera predictions inhibited |
| Directional suggestions | Conditional interface implemented; real replay unavailable throughout; no verified route |
| A/B/C to virtual wrist | Verified real replay and synthetic tests, including failure/interruption/budget behavior |
| Learned prioritizer D / online learning | Not implemented; lacks defensible independent relevance labels |
| Personalization | Explicit bounded preferences only; no validated personalized safety model |
| Five patterns understandable to users | Unverified; no participant recognition study |
| Adaptive superiority | Unsupported: Stage2 has fewer missed-or-late events than Stage3; shift harms calibration |
| Common-budget comparison | Reproduced synthetic event study; equal ceilings, unequal achieved counts, includes health cost |
| Laptop performance | Measured CPU replay only; excludes recording IO and physical transport/actuation |
| VENTUNO Q / OAK-D / BLE / motors / cane mount | Physical integration and accelerator compatibility unverified; original hardware unchanged |
| Mobility safety / accessible route / user benefit | Not established; no unsupervised-use or certification claim |
| Publication or independent review | Not performed; same-assistant engineering validation, not independent human review |

Planned real annotation roles are currently **unassigned**: two trained independent
annotators, an appropriately qualified mobility/accessibility reviewer to help define
relevance/onset/deadlines, and a third adjudicator for disagreement. Predictions may
assist visualization but never automatically become truth. Annotators should be
blind to scheduler output when defining labels; store disagreement/unknown intervals
and adjudication reasons. Before model D, establish a recording-grouped pilot and
sample-size rationale, freeze development/calibration/test recordings, define the
miss/latency-versus-burden objective, calibration and shift checks, model budget and
fallback behavior. There is no current real training set or assigned reviewer to
claim these steps have occurred. Human studies require institutional determination.
