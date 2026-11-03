# Initial related-work review

**Historical initial review:** the expanded [review protocol](REVIEW_PROTOCOL.md),
[21-paper evidence table](EVIDENCE_TABLE.md), [comparison matrix](COMPARISON_MATRIX.md)
and [research-gap analysis](RESEARCH_GAP.md) are the current review artifacts.

Search/read date: 2026-11-02. This is a targeted Phase 0 review, not a systematic
review or a completed novelty assessment. Search snippets were used for discovery;
claims below use primary article text or an institutional publication record.

| Primary source | Evidence relevant to EchoTouch | Implication / open comparison |
|---|---|---|
| van Erp, Kroon, Mioch & Paul (2017), [Obstacle Detection Display for Visually Impaired: Coding of Direction, Distance, and Height on a Vibrotactile Waist Band](https://www.frontiersin.org/journals/ict/articles/10.3389/fict.2017.00023/full), DOI 10.3389/fict.2017.00023 | Studies tactile overload and obstacle filtering. Rules retain the nearest object per direction and prioritize front obstacles; evaluates a reduced information design with visually impaired users. Also includes a no-sensor-information pattern. | Strong prior art against broad claims about filtering, priority or unknown-state cues. Reproduce its rule structure as an additional comparator, documenting the different motor placement. |
| Katzschmann, Araki & Rus (2018), [Safe Local Navigation for Visually Impaired Users With a Time-of-Flight and Haptic Feedback Device](https://dspace.mit.edu/entities/publication/61e313da-39cd-4277-ab7b-32424827b0aa), DOI 10.1109/TNSRE.2018.2800665 | Institutional final-publication record/abstract describes ALVU's distance-sensor belt and vibrotactile strap, with blind-user navigation trials. | Wearable distance-to-haptic feedback is established. Full algorithm and supplementary protocol still require close reading before implementation comparison. No EchoTouch performance comparison is available. |
| Gao et al. (2025), [A wearable obstacle avoidance device for visually impaired individuals with cross-modal learning](https://pmc.ncbi.nlm.nih.gov/articles/PMC11933268/), Nature Communications 16, 2857, DOI 10.1038/s41467-025-58085-x | Integrates depth-assisted visual processing and a tactile interface in a wearable system. Provides hardware, user-study and code/data availability sections. | Strong systems/perception comparator; its study outcomes do not establish EchoTouch usability or power. Inspect its alert logic and limitations before asserting a scheduling gap. |
| [GuideTouch: An Obstacle Avoidance Device with Tactile Feedback for Visually Impaired](https://arxiv.org/html/2601.13813v2) (2026), arXiv:2601.13813v2 | Describes ToF depth zones, temporal outlier filtering and four vibrotactile actuators on a scarf. Reports cue-recognition experiments and identifies dynamic evaluation as future work. | Four actuators and directional depth feedback are not novel. Scarf results cannot be transferred to wrist recognition. Treat as a preprint; publication status has not been independently checked. |

## Synthesis and bounded claim

The literature already supports filtering spatial information to limit tactile load.
The current evidence does **not** establish whether EchoTouch's intended combination
of calibrated uncertainty, motion prediction, context and bounded suppression differs
substantially from existing methods. A plausible question is the Pareto tradeoff
between redundant cues and deadline-constrained hazard recall under noisy/missing depth.
It is a question to test, not an established contribution.

No performance numbers from these papers are reused as EchoTouch results. Their
sensor configurations, actuator sites, study populations and tasks differ materially.
Co-design must consider wrist orientation, cane use, clothing and sensory differences.

## Search trail and next review pass

Discovery queries used via TinyFish search:

- `wearable tactile obstacle avoidance blind depth camera time to collision primary research`
- `uncertainty adaptive vibrotactile obstacle warning scheduling blind alert suppression collision risk wearable`
- `Safe Local Navigation Visually Impaired Time of Flight Haptic Feedback Device Katzschmann 2018 MIT paper`
- `Obstacle detection display visually impaired coding direction distance height vibrotactile waist band van Erp 2017 Frontiers`

Follow-up: search IEEE/ACM/PubMed/arXiv for calibrated uncertainty and event-triggered
warnings; pursue backward and forward citations; include human-factors collision
warning studies and commercial systems as separate evidence classes. Extract exact
priority/cooldown/uncertainty policies, sensor failures, baselines, participant
involvement and availability of reproducible code. Record inclusion/exclusion reasons
and whether each algorithm was read in full, reproduced, or merely described.

Primary sources fetched with TinyFish search/fetch. Batch automation tools were not
exposed in this session; multiple independent pages were retrieved with fetch_content's
multi-URL interface. No interactive automation was required.
