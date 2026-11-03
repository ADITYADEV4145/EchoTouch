# Research gap and defensible contribution boundary

Read the comparison matrix and extraction register alongside this assessment. This
is an inference from a rapid review, not proof of absence of prior work.

## Established components

| Proposed component | Prior evidence | Consequence |
|---|---|---|
| Visual-to-tactile substitution | Bach-y-Rita et al. 1969; Jones and Sarter 2008 | Not novel as a concept |
| Range/depth wearable plus tactile output | Wang et al. 2017; ALVU 2018; GuideTouch 2026 preprint | Integration and four directions are not a contribution alone |
| RGB-D/semantic assistance | Lin et al. 2019; Barontini et al. 2021; Gao et al. 2025 | Perception integration is established; current EchoTouch does not implement learned perception |
| Filtering, nearest-per-direction and front priority | van Erp et al. 2017 | Direct precedent for reducing obstacle information and prioritizing cues |
| Context-sensitive human processing limits | van Erp et al. 2020; Meng et al. 2015 | Counts/computation do not establish recognition or lower workload |
| Reliability-sensitive alarm response | Bliss et al. 1995 | Do not rename fewer simulated cues as reduced alarm fatigue |
| Calibration, uncertainty and reject/coverage tradeoffs | Guo et al. 2017; Kendall and Gal 2017; Geifman and El-Yaniv 2017; Ovadia et al. 2019 | No novelty or safety guarantee follows from confidence weighting |
| Edge resource adaptation and hazard-level output | Gao et al. 2025 | Local inference/adaptive processing are established, and are not on-device learning |
| Personalized or uncertainty-aware haptic preferences | Hazra and Shiakolas 2024; Zhang et al. 2026 (UMAP) | Personalization/uncertainty-aware haptics cannot be claimed broadly as new |

Verified source links and full references for every row are in EVIDENCE_TABLE.md.

## Revised question

For a fixed perception stream, output capacity and independently defined warning
requirement, how do interpretable tactile scheduling policies trade redundant cue
burden against missed or late spatial events under sensing degradation? When does
an observation-reliability model improve that tradeoff, and when does it fail?

This removes the presumption that a more adaptive policy is superior. A credible
contribution could be a transparent failure-oriented benchmark and a reproducible
account of calibration/scheduling interactions, followed by evidence on independently
annotated recordings. The algorithm is a candidate implementation, not an established
first method. Exact novelty remains unresolved until closest policies are read and
reproduced, broader citation tracing is complete and knowledgeable reviewers assess it.

## What current evidence permits

The existing synthetic study shows that C emits fewer cues than default A/B while
retaining a different timing/recall tradeoff. It does not preserve all hazard detection:
C misses one of 80 held-out hazard episodes; default A misses none. A development-
selected 3m threshold produces fewer deadline misses at greater cue burden. Simpler
Stage 2 outperforms Stage 3 on the measured deadline and cue-rate endpoints. Pooled
calibration improves while poor-depth and camera-motion calibration worsen.

These observations support a bounded engineering/failure-analysis report. They do
not establish reduced cognitive load, fatigue, clinical benefit, field robustness,
reliable wearable operation, an optimal scheduler or scientific novelty.

## Claims ledger

| Claim | Status | Evidence needed |
|---|---|---|
| Reproducible event-level A/B/C implementation | Supported within provided artifacts/tests | Source/config/input checks and replay |
| Reduced logical cues relative to default A/B in synthetic corpus | Supported, conditional | Report full frontier and adverse cases |
| Timing preserved at a justified warning requirement | Not established | External requirement, margin, matched-budget comparison and independent evaluation |
| Uncertainty improves scheduling robustly | Contradicted as a blanket claim | Explain adverse strata and validate on new recordings |
| Lower user workload/alert fatigue | Not measured | Accessible participant protocol and consented study |
| Real-time edge wearable | Planned, not demonstrated | Integrated target-device latency, deadlines, power, thermals and failure tests |
| Personalized/on-device learning benefit | Not implemented | Verified feedback, splits, drift checks, bounds and rollback |
| First uncertainty-aware tactile scheduler | Unverified | Broader systematic comparator analysis; avoid claim now |

## Required direct comparisons

Reproduce the closest van Erp-style filtering policy under documented input/cue
mapping, without asserting the present B is an exact replication. Compare threshold
and refresh frontiers, common cue budgets, fixed/context/calibrated stages, and
failure/unknown-state policies. A future preference learner should compare against
user-tuned and uncertainty-aware preference baselines; Xbox preference results cannot
be transferred to wrist mobility warnings. Negative outcomes must remain visible.
