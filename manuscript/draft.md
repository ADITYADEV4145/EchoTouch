# EchoTouch: Uncertainty-Aware Prioritization of Tactile Feedback for Real-Time Assistive Spatial Awareness

**Historical framework:** the current [LaTeX manuscript](latex/main.tex) supersedes
this early draft and reports the measured synthetic results and explicit remaining gaps.

Status: research manuscript framework, 2026-11-02. Not submitted. No human or hardware
results exist. Inline brackets indicate required evidence, not completed experiments.

Current extension: event-level A/B/C, staged scoring, synthetic reliability calibration,
sweeps/ablations and raw replay results now exist. The manuscript-ready implemented
[methodology](methodology.md) supersedes future-tense method descriptions below.
The actual [synthetic report](../results/research_engine/REPORT.md) includes adverse
outcomes; do not substitute these synthetic results for real-recording or user evidence.

## Abstract framework

Problem: tactile spatial displays may overload users when every detected obstacle
is presented. Objective: test whether uncertainty- and context-aware scheduling can
reduce redundant cues while preserving prespecified hazard recall and timing.
Method: [final algorithm], compared with threshold and fixed-priority baselines on
[registered, independently annotated sequences]. Results: **not yet measured**.
Conclusion: **cannot be drawn**. Phase 0 establishes a synthetic software baseline only.

## Introduction

Wearable spatial sensing and tactile feedback have been explored in ALVU [2],
depth-assisted wearable perception [3] and four-actuator ToF interfaces [4].
Information overload and obstacle filtering are established concerns [1]. This
project therefore investigates a narrower scheduling question rather than claiming
novelty for sensing, haptics, filtering or four motors.

## Research questions

RQ1: Can the proposed scheduler reduce redundant events at a fixed hazard-recall
and deadline requirement? RQ2: How do missing/noisy depth and confidence calibration
affect that tradeoff? RQ3: Which motion, context, cooldown and personalization terms
contribute under held-out evaluation? RQ4: Can collaborators distinguish the selected
wrist cues during appropriate controlled tasks? No question has been answered yet.

## Related work

See the [initial evidence matrix](../docs/research/RELATED_WORK.md). Discuss [1]'s
filter rules explicitly and reproduce an appropriate comparator. Expand warning
scheduling/calibration coverage before asserting a gap. Distinguish preprints from
peer-reviewed publications and torso cue evidence from wrist use.

## System architecture

Target two-device design: VENTUNO Q/OAK-D S2 chest compute and wireless four-motor
wrist output. Current implementation is a laptop synthetic/NPZ replay pipeline with
four image sectors, a threshold rule and logical pulse output. Tracking, risk,
adaptive scheduling and actual wireless operation are absent. See ARCHITECTURE.md.

## Mathematical formulation

At time t, observation o(t) contains valid sector distances d_j or an unknown state.
Implemented system A: a_j(t) = 1 when d_j is valid and d_j ≤ τ; otherwise 0.
Unknown status is reported separately and never interpreted as observed free space.
The configurable τ defaults to 2m for software fixtures, not a validated warning range.

Future risk r_i(t) = f(d_i, v_i, uncertainty_i, persistence_i, context, preference)
is a family to specify and test, not a validated collision probability. Candidate
objective: minimize redundant cues and motor duty subject to hazard recall and
deadline constraints. Define constraints, units, association and optimization policy
before evaluation; unknown motion/depth require explicit branches.

## Methodology and baselines

A is a per-frame threshold system. B will have fixed priority/capacity/refresh. C
will use interpretable adaptive risk and bounded suppression. Include [1]-derived
filtering and threshold/refresh sweeps. Replay identical perception for all schedulers,
with an oracle-perception analysis to isolate scheduling. No training is present now.

## Experimental protocol

Use independent scene/session splits, adjudicated hazard annotations, fixed seeds,
frozen configuration and model versions. Preregister hazard deadlines, matching,
missing-data handling, noninferiority margins and analyses. Describe accessibility
collaboration, supervision, established mobility aids and institutional ethics/IRB
determination before formal human-subject research. Details: RESEARCH_PLAN.md.

## Results templates

| System | Hazard misses | Deadline misses | Redundant cues/min | False cues/min | Latency | Motor duty | Cost |
|---|---|---|---|---|---|---|---|
| A | Not measured | Not measured | Not measured | Not measured | Not measured | Not measured | Synthetic timing only |
| B | Real data not measured | — | — | — | — | — | Synthetic event timing available |
| C | Real data not measured | — | — | — | — | — | Synthetic event timing available |

Add paired confidence intervals, per-scenario failures, ablations and confusion
matrices only after collecting applicable evidence. Unit-test passing and deterministic
alert counts verify code behavior; they are not evidence of assistive benefit.

## Discussion

[Interpret measured tradeoffs, negative findings, calibration failures and user
feedback once available.] Event suppression must not mask sustained vibration or
missed hazards. Distinguish local inference, context rules and actual parameter learning.

## Limitations

Phase 0 lacks hardware, realistic sensing, detection/tracking, users, calibrated
uncertainty and adaptive scheduling. The targeted review cannot establish novelty.
VENTUNO size/power/thermal suitability and wrist encoding remain open. See LIMITATIONS.md.

## Reproducibility statement

The repository provides typed source, tests, a lockfile, seeded fixtures, versioned
configurations and a verification script with raw pulse/timing reports. No trained
model or external dataset is used. Dataset/model licenses, final source revision,
data access and institutional study approvals must be added when applicable.

## References

1. van Erp, J. B. F., Kroon, L. C. M., Mioch, T. & Paul, K. I. (2017).
   Obstacle Detection Display for Visually Impaired: Coding of Direction, Distance,
   and Height on a Vibrotactile Waist Band. Frontiers in ICT 4, 23.
   [DOI](https://doi.org/10.3389/fict.2017.00023).
2. Katzschmann, R. K., Araki, B. & Rus, D. (2018). Safe Local Navigation for Visually
   Impaired Users With a Time-of-Flight and Haptic Feedback Device. IEEE TNSRE 26(3),
   583–593. [Institutional record](https://dspace.mit.edu/entities/publication/61e313da-39cd-4277-ab7b-32424827b0aa).
3. Gao, Y. et al. (2025). A wearable obstacle avoidance device for visually impaired
   individuals with cross-modal learning. Nature Communications 16, 2857.
   [Article](https://pmc.ncbi.nlm.nih.gov/articles/PMC11933268/).
4. GuideTouch: An Obstacle Avoidance Device with Tactile Feedback for Visually Impaired
   (2026). arXiv:2601.13813v2. [Preprint](https://arxiv.org/html/2601.13813v2).
   Author list and any subsequent publication to be resolved before submission.
