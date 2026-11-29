# EchoTouch: Evaluating Uncertainty-Aware Tactile Scheduling for Assistive Spatial Awareness

Aditya Punjani | University of Wisconsin–Madison
Initial research draft | November 29, 2026 | Not submitted

## Abstract

Camera-based assistive systems must select which spatial observations to communicate through a limited tactile channel. Suppressing uncertain observations may reduce unwanted feedback while also withholding important warnings. We investigate this tradeoff in EchoTouch, an experimental platform with interpretable risk scoring, stateful scheduling and explicit unavailable states. A frozen protocol compares ten policies on identical serialized inputs from 240 synthetic sequences, producing 2,400 configuration runs. Evaluation uses 200 held-out sequences in 20 seed blocks and 160 operationally defined hazard episodes per method. Fixed risk scoring produces 97 missed-or-late episodes, compared with 137 for fixed priority. Keeping the Stage3 scoring rule fixed, an additional uncertainty gate reduces false accepted cues from 95 to 63 but increases complete misses from 8 to 24; combined missed-or-late outcomes worsen from 109 to 113. A separate development-fitted measurement-correctness estimator has pooled expected calibration error of 0.00376 but errors of approximately 0.719 in poor-depth and camera-motion strata. These results support joint reporting of cue burden, complete misses, lateness and conditional calibration. They do not establish a superior scheduler, calibrated physical distances or improved mobility. Recorded-data diagnostics and software assurance are reported separately; genuine depth acquisition, instrumented wristband actuation and participant evaluation remain incomplete.

Keywords: tactile feedback; assistive spatial awareness; notification scheduling; uncertainty; reproducible evaluation.

## 1. Introduction

A spatial-assistance camera can report several objects while a tactile interface has limited capacity to present their locations and changes. The design problem includes deciding which observations merit feedback, how quickly to present them and what to communicate when sensing is unreliable. Tactile display design depends on perceptual and interface constraints [1]. Consequently, a lower notification count is an engineering observation that still requires a separate test of recognition, workload and usefulness.

EchoTouch investigates event selection within a prospective camera-to-wristband architecture. Its intended physical arrangement places a camera near a white-cane handle, uses a separately carried processing enclosure and communicates with a four-motor wristband. This arrangement is a design target. The present paper evaluates scheduling software and describes the evidence boundary around unfinished physical integration. Directional cues represent experimental observations; their interpretation as useful mobility information has not been established.

The central question is whether context- and uncertainty-aware selection can reduce unnecessary tactile feedback while preserving timely communication of spatial events. This question does not presume that adaptation improves reliability. An uncertain observation can be false, but it can also be the only available indication of a real obstacle. Rejecting both cases may make output appear cleaner while increasing complete warning failures. Obstacle filtering already has direct precedent in tactile assistance [2], so filtering, four-direction encoding and system integration are not claimed as novel contributions.

The paper makes three bounded contributions: an explicit mathematical account of the implemented scoring and scheduling rules; a matched-input comparison that separates an additional uncertainty gate from its underlying score; and a reproducible account of adverse outcomes and remaining validation requirements. The primary research questions are whether fixed risk improves the missed-or-late outcome relative to fixed priority, and whether an additional uncertainty gate reduces false cues without increasing complete misses. A secondary question concerns whether aggregate confidence diagnostics conceal failures in degraded conditions. Conclusions are conditional on the synthetic design and label assumptions.

## 2. Related work and contribution boundary

Jones and Sarter discuss tactile displays across applications and the perceptual considerations involved in their design [1]. That work motivates explicit attention to encoding and interpretation, but it does not validate EchoTouch's motor placement or pattern vocabulary. Van Erp and colleagues investigate obstacle information on a vibrotactile waist display, including filtering and coding direction, distance and height [2]. Their system is a direct precedent for limiting presented obstacle information. The fixed-priority comparator used here is an engineering baseline, not an exact replication of that display or its participant protocol.

Confidence calibration concerns agreement between reported confidence and correctness [3]. Selective classification studies rejection and the resulting tradeoff between coverage and risk [4]. These concepts help frame the present uncertainty analysis, but classification rejection and tactile-warning suppression have different consequences. A rejected warning can correspond to an important event whose cost remains in the evaluation denominator. EchoTouch therefore reports complete misses and lateness alongside rejected observations and cue burden. No selective-classification guarantee is transferred to mobility assistance.

Ovadia and colleagues evaluate uncertainty under dataset shift [5], motivating condition-specific assessment rather than reliance on pooled calibration. EchoTouch's confidence experiment targets a separately defined synthetic measurement-correctness event. It neither estimates collision probability nor calibrates a deployed depth sensor. The relevant contribution is a failure-oriented evaluation of this particular implementation. The six references used here form a focused background set, not an exhaustive systematic review. Source access and claim limitations are recorded in the accompanying citation ledger; algorithmic novelty remains unresolved.

## 3. System and implemented method

### 3.1 Evidence and output contracts

The software separates acquisition, perception, tracking, risk assessment, scheduling, pattern admission and delivery feedback. A metric candidate contains a source-scoped identity, observation timestamp, planar position, optional velocity, raw confidence, depth dispersion, category and temporal support. Source, clock and calibration identifiers accompany each frame. RGB-only observations carry unavailable metric geometry; image motion or bounding-box size is not promoted into distance or metric time to collision.

The scheduling study begins with synthetic metric tracks and bypasses learned perception. Independent noiseless annotations remain in the evaluation wrapper and never enter the policy. The output being scored is an accepted virtual spatial cue, after pattern arbitration and budget checks. It is distinct from a candidate passing a gate, an intent being created, a physical packet acknowledgment or a measured vibration. Figure 1 shows this boundary.

![Figure 1. Evaluated information flow. Synthetic observations enter the existing risk and scheduling path; noiseless annotations are reserved for scoring. Real acquisition and physical actuation have separate, incomplete qualification gates.](figures/evidence-boundary.png)

### 3.2 Interpretable spatial priority

For candidate $i$, let $p_i=(x_i,z_i)$ denote rightward and forward position, $v_i$ relative planar velocity when reliable, $d_i=\|p_i\|$, $q_i$ raw confidence, $\sigma_i$ depth standard deviation and $\tau_i$ observed persistence. These variables are simulator observations in the primary study. The implemented Stage3 lower-distance proxy is

$$
d_i^- = \max(0,d_i-2\sigma_i).
$$

This expression is a heuristic proximity adjustment. Its factor of two is not a measured confidence interval or a validated physical error bound. Constant-velocity entry into a circular envelope of radius $r=0.6$ m uses $a=v_i\cdot v_i$, $b=p_i\cdot v_i$ and $c=p_i\cdot p_i-r^2$. For an initially external, closing trajectory with nonzero speed and nonnegative discriminant,

$$
t_i^{\mathrm{entry}}=\frac{-b-\sqrt{b^2-ac}}{a}.
$$

Current envelope membership gives zero; stationary, nonclosing or nonintersecting cases have no future entry estimate. Motion prediction requires a reliable velocity, effective stage confidence at least 0.6, effective dispersion at most 0.35 m and a context other than camera motion. Stage1/2 use their overrides $q_i=1$ and $\sigma_i=0$ in these checks; raw low confidence or high dispersion therefore does not independently inhibit their motion term. The quantity is conditional envelope-entry time, not a validated prediction of physical collision.

Five terms describe proximity, predicted entry, frontal location, persistence and category:

$$
P_i=\max(0,1-d_i^-/(4\,\mathrm{m})),\quad M_i=\max(0,1-t_i^{\mathrm{entry}}/(4\,\mathrm{s})),
$$

$$
F_i=\max(0,1-|x_i|/\max(z_i,0.1\,\mathrm{m})),\quad T_i=\min(\tau_i/(1\,\mathrm{s}),1),\quad K_i=k_i/4.
$$

The motion term is zero when entry time is unavailable. Category priorities $k_i$ are vehicle 4, person 3, obstacle 2, and furniture or unknown 1. Define the weighted sum $S_i=w_P P_i+w_M M_i+w_F F_i+w_T T_i+w_K K_i$. Default weights are $(0.45,0.35,0.08,0.07,0.05)$. Context-sensitive crowded scoring changes proximity and motion weights to 0.35 and 0.45. With $n$ equal to the number of fresh tracks passed through outer eligibility into the scheduler, the Stage3 score is

$$
R_i=\operatorname{clip}_{[0,1]}\left[(0.5+0.5q_i)S_i-\min(0.01\max(n-3,0),0.08)\right].
$$

Stage1 fixed risk uses the default weights, sets $q_i=1$ and $\sigma_i=0$, and omits the density penalty. It still includes motion, direction, persistence and category. Stage2 adds context-sensitive weights and density while retaining $q_i=1$ and $\sigma_i=0$. Thus Stage2-to-Stage3 is a compound comparison, not a clean test of a single uncertainty feature. The detailed trace also computes diagnostic risks using the full frame candidate count. These trace values need not equal scheduler values. Removing an outer gate can change the admitted set and hence the scheduler density input, even when the scoring formula is unchanged. No score is interpreted as a hazard probability.

### 3.3 Eligibility, scheduling and virtual delivery

Shared evidence checks require usable metric provenance, a currently visible observation, age between zero and 0.25 s, and no contradictory or failed source evidence. Except for the threshold and fixed-priority baselines, methods require at least three observations and 0.4 s persistence. The additional uncertainty gate requires $q_i\geq0.6$ and $\sigma_i\leq0.35$ m. The same-score ungated control retains the Stage3 scoring formula and other support rules while removing only this extra confidence/dispersion gate. Both retain the camera-motion abstention rule; a separate ablation removes it.

The threshold baseline admits observations within 2 m, ordered by proximity. Fixed priority uses the same distance threshold and priority $2k_i+2$ when $d_i\leq1$ m, otherwise $2k_i+1$. Risk-based scheduling uses entry/exit thresholds of 0.52/0.38, with crowded and sparse context offsets of +0.06 and -0.03 where context applies. A usable candidate can also enter through urgency: the highest urgency corresponds to lower distance at most 0.65 m or entry time at most 1 s; the intermediate level corresponds to at most 1 m or 2 s. The usable flag requires $q_i\geq0.2$ and $\sigma_i\leq1$ m, using the effective stage variables.

Candidates are grouped by sector and ordered by urgency, deferral of at least 0.8 s, score, distance and identity. The scheduler admits at most two sectors per step; downstream arbitration accepts at most one spatial pattern. A 1.2 s cooldown permits urgency escalation, and delivery-level repeat suppression also lasts 1.2 s. The no-deduplication ablation removes both cooldown and repeat suppression, so its interpretation includes both changes. General minimum output spacing is 0.2 s; fixed priority uses at least 0.6 s. Spatial patterns last 150 ms, intent lifetime is 0.4 s, and prospective per-motor duty admission allows at most 0.5 s within 2 s.

The virtual notification allowance is four cues in a rolling 60 s window, reset for each eight-second sequence. It must not be interpreted as an evaluated sustained four-per-minute rate. Four cues over eight seconds normalize to 30 cues/min. Scheduling is an interpretable stateful heuristic; no optimality result is claimed. For $n$ candidates and history bound $H$, evidence aggregation and ordering cost $O(nH+n\log n)$ with $O(nH)$ track-history storage, plus separately bounded delivery state. The configured candidate and history limits are 128 and 32. These bounds exclude image inference, SDK behavior and physical transport latency.

## 4. Experimental design

### 4.1 Frozen protocol and inputs

The protocol commit `9a5fad8` and tested infrastructure commit `f94512b` precede the measured study. This is a prospective software replication using previously studied templates, not external preregistration or independent environmental confirmation. Two development seed blocks, two validation blocks and 20 held-out blocks each contain ten scenario families: `stationary`, `approaching`, `crossing`, `crowded`, `sparse`, `poor_depth`, `partial_occlusion`, `intermittent`, `camera_motion` and `sensor_failure`. Each sequence contains 40 snapshots spanning a declared eight-second observation window. The design yields 240 sequences and ten methods per sequence, or 2,400 configuration runs.

Methods receive the same serialized noisy observations within a sequence. The held-out set contains 200 sequences and 160 labeled hazard episodes per method. Development, validation and held-out seed sets are disjoint. The ten methods include threshold, fixed priority, temporal threshold, a legacy adaptive implementation, fixed risk, context risk, Stage3 with and without the additional uncertainty gate, and motion/deduplication ablations. The legacy implementation shares the virtual budget but has different eligibility and delivery details; it is not a pure scoring-only comparator. No policy weights, thresholds or split choices were tuned to improve these held-out outcomes.

### 4.2 Labels and outcome definitions

Synthetic labels are generated from noiseless actor trajectories independently of the noisy policy input. An actor is labeled hazardous when it is currently forward of the sensor ($z>0$) and either its sampled future trajectory enters the 0.6 m envelope within 3 s or its current position lies in the near corridor $|x|\leq0.6$ m, $0<z\leq1$ m. Future trajectories are sampled at 0.02 s intervals. These are simulator definitions, not independently justified human warning requirements. Track identities and direction associations are oracle information, which can favor trajectory-aware policies. Hazards remain in the scoring denominator during sensor failure.

A cue matches an episode only when its oracle identity and sector agree within the active episode interval. A cue before onset receives no credit. A complete miss has no matching accepted cue during the episode. A late episode has its first match after the deadline, nominally onset plus 0.8 s capped at the episode end; deadline equality is timely. Complete misses, late episodes and timely episodes partition the hazard denominator. A grouped cue may match multiple hazards. False cues match no episode, while redundancy uses the specified repeated-match-within-one-second rule. Cue precision and episode recall therefore have different observational units and denominators.

The primary outcome is the combined missed-or-late fraction, with complete misses and lateness always reported separately. Secondary outcomes include false cues, accepted cues per actual observation minute, redundancy, availability and latency conditional on a matching cue. Complete misses are not assigned zero latency. Deadline sensitivity at 0.4, 0.8 and 1.2 s re-scores existing cues without changing policy output. No post-hoc scalar combines these endpoints into a selected winner.

### 4.3 Statistical and calibration analysis

Paired contrasts use equal-weight seed-block mean differences. Whole held-out blocks are resampled with all their methods and scenario families retained, using 2,000 bootstrap draws and seed 189449. The 20 blocks are simulator resampling units, not 200 independent environments or thousands of independent frames. Percentile intervals describe variation conditional on the reused generator and its assumptions. No p-values, clinical noninferiority claim or population-safety inference is made.

The declared uncertainty-gate guard requires no increase in complete misses while reducing false cues. This zero-increase descriptive guard is not a justified clinical margin. For confidence diagnostics, a separate five-bin frequency estimator is fit on development-only correctness labels: position error at most 0.25 m, with spurious detections labeled incorrect. Bin estimates use $(s_b+1)/(n_b+2)$; unobserved development bins are excluded from probability scoring and coverage is reported. This model is an offline analysis tool. It is not passed into the scheduler used for the reported comparison. Decayed evidence-confidence traces likewise do not replace the raw confidence used in Stage3 scoring.

## 5. Results

### 5.1 Matched policy comparisons

Table 1 reports all ten methods on the same held-out corpus. Each row has 160 hazard episodes and 26.667 total observation minutes across 200 sequences. Counts describe virtual acceptance after admission, not physical actuation. Context risk has the lowest combined missed-or-late count in this table, but this descriptive ranking does not establish an optimal policy or justify tuning on the held-out set.

Table 1. Held-out synthetic outcomes; 160 hazard episodes per method.

| Method | Missed | Late | Missed + late | False cues | Cues/min |
|---|---:|---:|---:|---:|---:|
| Distance threshold | 29 | 107 | 136 | 520 | 28.20 |
| Fixed priority | 23 | 114 | 137 | 490 | 27.86 |
| Temporal threshold | 15 | 121 | 136 | 262 | 20.32 |
| Legacy adaptive | 12 | 94 | 106 | 359 | 26.02 |
| Fixed risk | 6 | 91 | 97 | 89 | 16.05 |
| Context risk | 9 | 84 | 93 | 98 | 16.12 |
| Uncertainty gated | 24 | 89 | 113 | 63 | 13.88 |
| Same score, no extra gate | 8 | 101 | 109 | 95 | 15.82 |
| No motion gate | 24 | 89 | 113 | 63 | 13.88 |
| No deduplication | 20 | 90 | 110 | 63 | 19.72 |

Fixed risk has 6 complete misses and 91 late episodes, compared with 23 and 114 for fixed priority. Their combined totals are 97 and 137. The paired block mean difference in failure fraction is -0.25, with conditional 95% interval [-0.31875, -0.18750]. This supports the prespecified comparison within the simulator, whose oracle trajectories and labels make predictive risk features informative. It does not establish the corresponding improvement with imperfect real tracking or depth.

The extra-gate comparison is adverse. Same-score ungated Stage3 has 8 complete misses, 101 late episodes and 95 false cues. Adding the gate gives 24 complete misses, 89 late episodes and 63 false cues. False-cue rate decreases by 1.20 cues/min, with interval [-1.5375, -0.9000], while complete-miss fraction increases by 0.10, with interval [0.0750, 0.11875]. The no-increased-miss guard fails. Combined missed-or-late outcomes worsen from 109 to 113 even though the number of late episodes falls. Figure 2 displays these distinct outcomes together.

![Figure 2. Four matched held-out policies. Missed and late episodes share a 160-episode denominator; false cues are separate event counts, and rates normalize the declared observation duration. The extra gate reduces false cues while increasing complete misses.](figures/policy-tradeoff.png)

The gated method also has fewer combined failures and fewer cues than fixed priority. However, the fixed-priority comparison cannot establish that the uncertainty gate is desirable: fixed risk, context risk and the same-score ungated control expose different tradeoffs. A favorable comparison with fixed priority can coexist with deterioration against the same-score control. Earlier adverse results remain separate historical evidence and are not pooled with this study.

### 5.2 Conditional uncertainty and ablations

The offline estimated measurement-correctness model has held-out pooled expected calibration error of 0.00376 and Brier score 0.09580. Poor-depth expected calibration error is 0.71868 and camera-motion error is 0.71832; their Brier scores are 0.64987 and 0.65290. These values show that a favorable pooled diagnostic can conceal substantial conditional mismatch. They do not measure calibration of a live detector, depth sensor or physical collision probability, and they do not explain a benefit from a calibrated scheduling model because none was deployed in this experiment.

Removing the outer camera-motion gate leaves the measured outcomes unchanged. The camera-motion family contains no labeled hazard episodes, so this equality cannot validate moving-camera hazard handling. Removing deduplication raises accepted cue rate from 13.88 to 19.72 cues/min and records 235 repeated-match cues, while also changing complete-miss and late counts. The ablation removes more than one suppression mechanism and should be interpreted accordingly. The retained failure database contains 1,359 missed/late cases across all splits; its overlapping cause labels are algorithmically inferred and have not received independent human root-cause review.

### 5.3 Separate engineering evidence

The repository audit records 689 passing local tests and four explicit hardware skips, successful host sanitizer checks on Linux, five firmware compile checks and a five-minute unactivated software lifecycle resource screen. A recorded CPU-model diagnostic processes 30 TUM RGB-D pairs, yielding 198 detection and 351 track observations with zero qualified metric commands. TUM provides RGB-D sequences and camera-trajectory reference data for SLAM evaluation [6]; those references do not supply EchoTouch hazard labels or independent object-distance truth. These diagnostics are one development recording, not a held-out hazard-accuracy experiment.

Historical board sessions establish Astra RGB capture and CPU inference, but a later privileged native depth probe fails at device open and receives zero depth frames. Physical calibration, current target deployment, wristband vibration, independent cutoff behavior and exposure-to-vibration latency remain unqualified. Native motor callbacks, firmware compilation and software acknowledgments do not resolve those gaps. None of the software counts is used as evidence of safe navigation or user benefit.

## 6. Discussion

The most informative comparison holds the scoring rule constant and changes the extra uncertainty gate, including its downstream effect on admitted-set density. Fewer false cues accompany more complete warning failures. For a warning system, discarding uncertain observations is therefore an outcome-bearing decision rather than a neutral preprocessing step. Reporting only accepted-cue precision or output volume could reward a policy that withholds important observations. Complete misses must remain visible alongside lateness and burden.

The results do not imply that uncertainty should be ignored. They show that this gate and its thresholds do not satisfy the stated descriptive guard in the evaluated corpus. Confidence can be informative while being poorly matched to the consequences of suppression. A future availability policy might distinguish unreliable geometry from evidence that an event is irrelevant, or communicate a carefully designed unavailable status. These alternatives require independently labeled evaluation and perceptual testing; they are not implemented improvements claimed by this paper.

The study also separates adaptation from learning. Context changes fixed weights and thresholds through explicit rules. The correctness estimator is development-fitted for offline diagnosis. No learned prioritizer, personalized preference model or constrained on-device adaptation has been evaluated. Such extensions would need independently justified labels, recording-level leakage controls, latency/model-size measurements, shift calibration and a defined failure response before comparative claims are made.

For the physical prototype, the immediate dependency is genuine depth acquisition followed by metrology and actuator qualification. Continuing directly from RGB detections to motor feedback would leave distance, direction, timing and delivery authority unresolved. The existing runtime instead maintains explicit unavailable states and prevents qualified navigation output. This is a testable software boundary, not a guarantee against electrical failure, modified software or unsafe reliance on a prototype.

## 7. Limitations and planned validation

Construct validity is limited by the synthetic hazard envelope, prediction horizon, oracle identities, short episodes and provisional deadline. These choices can favor particular risk features. Seed separation does not make the known templates independent real environments. The camera-motion stratum lacks hazards, and natural lighting, reflective materials, stairs, drop-offs, persistent false detections and real identity switches are not adequately represented. The eight-second reset allows startup bursts; normalized cues/min do not establish sustainable notification burden or lower tactile fatigue.

The comparison studies one implementation and fixed policy configuration. No direct replication of the nearest prior tactile filtering policy, exhaustive parameter frontier or formal safety argument is provided. Risk priority is heuristic, while physical units, registration, source clocks and moving-cane transforms remain unverified on the intended assembly. Conditional cue latency excludes complete misses and does not measure exposure-to-vibration timing. Finite host resource checks do not establish continuous sensor endurance, battery life or enclosure thermal acceptance.

The next research stage requires independently reviewed real recordings with session-disjoint development, calibration and held-out groups. Reviewers must define episode relevance, onset, direction, uncertainty and exclusions before seeing policy outcomes; model predictions cannot serve as automatic truth. Bench validation must separately measure raw depth, surveyed distances, real channel output, watchdog/cutoff behavior, radio recovery, power and mechanical reliability. No human recruitment or participant trial has been performed. The responsible research office and principal investigator remain to be confirmed; any supervised study requires the applicable determination, accessible consent and an accepted safety protocol. Participant and physical-evaluation results remain explicitly pending.

## 8. Conclusion

EchoTouch provides a reproducible setting for examining how interpretable tactile scheduling rules trade notification burden against missed and late synthetic events. Fixed risk improves the prespecified failure outcome relative to fixed priority in this corpus. An additional uncertainty gate reduces false cues but increases complete misses and fails the no-increased-miss guard. Favorable aggregate confidence diagnostics also conceal poor conditional calibration. These findings support matched controls, separate missed/late reporting and explicit evidence boundaries. Physical reliability, independent real hazard performance and user benefit remain open research questions.

## Declarations

### Data and code availability

Code, configuration, frozen synthetic inputs and results are maintained at https://github.com/ADITYADEV4145/EchoTouch. The primary study is `results/phase18_study_v1`, with numerical analysis in `results/phase18_analysis_v2`; protocol and reproduction instructions accompany the repository. The initial-paper build records source hashes and verifies its generated table against the archived CSV. Private recordings, model weights and vendor SDK binaries are not redistributed with this draft. Their separate terms and retrieval requirements must be checked before reuse. No artifact DOI or blanket redistribution clearance is claimed.

### Ethics declaration

The reported scheduling experiment is synthetic and includes no newly recruited participants. The recorded-data diagnostic uses an existing public benchmark subset. No completed institutional review, exemption, accessibility evaluation or participant outcome is claimed. Prospective person-facing work remains subject to institutional determination and a separately accepted protocol. Author affiliation: University of Wisconsin–Madison. Responsible research office and principal investigator: pending confirmation.


## References

[1] L. A. Jones and N. B. Sarter. Tactile Displays: Guidance for Their Design and Application. Human Factors, vol. 50, no. 1, pp. 90–111, 2008. https://doi.org/10.1518/001872008X250638

[2] J. B. F. van Erp, L. C. M. Kroon, T. Mioch, and K. I. Paul. Obstacle Detection Display for Visually Impaired: Coding of Direction, Distance, and Height on a Vibrotactile Waist Band. Frontiers in ICT, vol. 4, article 23, 2017. https://doi.org/10.3389/fict.2017.00023

[3] C. Guo, G. Pleiss, Y. Sun, and K. Q. Weinberger. On Calibration of Modern Neural Networks. Proceedings of the 34th International Conference on Machine Learning, PMLR, vol. 70, pp. 1321–1330, 2017. https://proceedings.mlr.press/v70/guo17a.html

[4] Y. Geifman and R. El-Yaniv. Selective Classification for Deep Neural Networks. Advances in Neural Information Processing Systems, vol. 30, 2017. https://papers.nips.cc/paper_files/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html

[5] Y. Ovadia, E. Fertig, J. Ren, Z. Nado, D. Sculley, S. Nowozin, J. Dillon, B. Lakshminarayanan, and J. Snoek. Can you trust your model’s uncertainty? Evaluating predictive uncertainty under dataset shift. Advances in Neural Information Processing Systems, vol. 32, 2019. https://proceedings.neurips.cc/paper/2019/hash/8558cb408c1d76621371888657d2eb1d-Abstract.html

[6] J. Sturm, N. Engelhard, F. Endres, W. Burgard, and D. Cremers. A Benchmark for the Evaluation of RGB-D SLAM Systems. 2012 IEEE/RSJ International Conference on Intelligent Robots and Systems, pp. 573–580, 2012. https://doi.org/10.1109/IROS.2012.6385773
