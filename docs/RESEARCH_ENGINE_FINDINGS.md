# Interpretation and next experiment

All numbers below are from the frozen synthetic held-out study, not real recordings.
The 100 sequences contain 80 annotated hazard episodes across ten reused families.
See results/research_engine/REPORT.md, raw CSV and the mathematical methods for definitions.

## What the experiment supports

C substantially reduces logical cue output relative to default A/B in these fixtures.
It reports 29.93 cues/min versus 163.65/64.42, with 33 redundant cues versus 931/263.
This verifies suppression behavior; it does not establish lower cognitive load or
better user experience. C misses one hazard while A misses none and B misses two.

Deadline outcomes expose the tradeoff: C has 45 missed-or-late hazards versus default
A's 61 and B's 62. Development selection chooses A at 3m, which has 21 missed-or-late
hazards at 265.95 cues/min. C has not demonstrated preservation of warning timing at
an agreed burden budget. A matched-budget Pareto study and an externally justified
warning requirement are needed before describing the adaptive method as better.

## Findings against added complexity

Stage 2 has 39 missed-or-late hazards, fewer than full Stage 3's 45, and fewer cues.
Removing confidence effects improves C's deadline count by five in this corpus.
Removing the density penalty changes neither aggregate endpoint. These outcomes do
not justify promoting all proposed features. Urgency overrides and correlated terms
may explain some apparent feature redundancy; targeted counterfactual scenarios are needed.

The calibration table improves pooled observation Brier from .1150 to .0976 on held-out
data, but **worsens** poor-depth Brier from .6085 to .6801 and camera-motion Brier from
.5868 to .6531. The training set is dominated by easier crowded-scene observations;
a global histogram is not evidence of robust calibration under shift. Do not use
the improved pooled score as a deployment criterion. Labels are synthetic position
correctness, not hazard probabilities or ground-truth human relevance.

All three methods struggle during explicit sensor failure. Better scheduling cannot
recover an absent observation. Unknown-state feedback, real-time stale-input detection,
accessible controls and a physical stop path need separate hardware/system validation.

## Verification and inferential limits

58 local tests pass; original Phase 0 replay checks also pass. Repeated small studies
reproduce decision metrics. The final audit checked source/config/lock hashes, all
evaluation and analysis artifact hashes, and independently reloaded/rescored all
4200 archived decision runs against their CSV metrics. All 200 input hashes match.
Six PNG figures were inspected; each also has a PDF export. Timing remains host dependent.

Template intervals resample ten artificial family means. They are descriptive
sensitivity to a chosen mixture, not evidence about independent people/recordings.
Repeated frames are never counted as subjects. Real dataset candidates, terms and
missing annotation coverage are documented but no real archive was acquired.

Next experiment: annotate licensed sequences independently of scheduler outputs,
preserve raw depth-invalid masks, use measured/reviewed tracking and context, and
define incomplete annotation handling. Compare simpler Stage 2 and threshold/refresh
frontiers, then test reliability policies by scenario. A learned prioritizer or
on-device update remains unjustified until relevance labels, shift checks and a
validated rollback policy exist. Human tasks require collaborators and the appropriate
institutional ethics/IRB determination.
