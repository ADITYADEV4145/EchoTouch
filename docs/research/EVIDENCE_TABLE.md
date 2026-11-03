# Structured paper extraction

## bach1969

Paul Bach-y-Rita; Carter C. Collins; Frank A. Saunders; Benjamin White; Lawrence Scadden (1969). Vision Substitution by Tactile Image Projection. Nature, vol. 221, issue 5184, pages/article 963-964.

[Verified source](https://www.nature.com/articles/221963a0) · DOI: [10.1038/221963a0](https://doi.org/10.1038/221963a0)

Status: peer-reviewed. Coverage: publisher preview and metadata.

- **Research question:** Can tactile image projection substitute for visual input and support investigation of sensory processing?
- **Hardware:** Tactile image-projection apparatus; detailed sensor/array configuration not verified from preview.
- **Algorithm:** Visual-to-tactile projection; detailed encoding not extracted.
- **Dataset:** No named benchmark verified from accessible preview.
- **Participants:** Not verified from accessible preview; no count inferred.
- **Metrics:** Not verified from accessible preview.
- **Findings:** Describes an early vision-substitution system; preview does not support quantified efficacy claims here.
- **Limitations:** Review assessment: historical feasibility is not evidence for modern mobile hazard scheduling; full methods remain to be extracted.
- **Relevance:** Establishes that tactile sensory substitution predates EchoTouch; no first-of-kind claim is defensible.

## vanerp2017

Jan B. F. van Erp; Liselotte C. M. Kroon; Tina Mioch; Katja I. Paul (2017). Obstacle Detection Display for Visually Impaired: Coding of Direction, Distance, and Height on a Vibrotactile Waist Band. Frontiers in ICT, vol. 4, pages/article 23.

[Verified source](https://www.frontiersin.org/journals/ict/articles/10.3389/fict.2017.00023/full) · DOI: [10.3389/fict.2017.00023](https://doi.org/10.3389/fict.2017.00023)

Status: peer-reviewed. Coverage: full text, especially Experiments 3-4.

- **Research question:** How much obstacle information can a tactile display communicate while remaining comprehensible during mobility?
- **Hardware:** Torso tactile vest/belt; later coupled to obstacle sensing.
- **Algorithm:** Nearest object per direction; front-obstacle priority; filtered sequential side cues.
- **Dataset:** Controlled obstacle layouts and stimulus sequences, not a public ML benchmark.
- **Participants:** Experiment 3: expert iteration and six naive participants; Experiment 4: five analyzed visually impaired users (six recruited, one withdrew).
- **Metrics:** Pattern interpretation, completion time, hanging-obstacle contact, subjective assessment.
- **Findings:** Compound cues can overload perception; filtered minimal coding is recommended and evaluated.
- **Limitations:** Review assessment: small controlled evaluations and torso mapping do not establish wrist recognition or an optimal uncertainty-aware policy.
- **Relevance:** Direct prior art for prioritization, suppression, overload reduction and sensor-no-information feedback.

## wang2017

Hsueh-Cheng Wang; Robert K. Katzschmann; Santani Teng; Brandon Araki; Laura Giarre; Daniela Rus (2017). Enabling independent navigation for visually impaired people through a wearable vision-based feedback system. 2017 IEEE International Conference on Robotics and Automation (ICRA), pages/article 6533-6540.

[Verified source](https://scholar.nycu.edu.tw/en/publications/enabling-independent-navigation-for-visually-impaired-people-thro/) · DOI: [10.1109/ICRA.2017.7989772](https://doi.org/10.1109/ICRA.2017.7989772)

Status: peer-reviewed. Coverage: institutional publication record and abstract.

- **Research question:** Can wearable vision and tactile feedback support local navigation and object finding?
- **Hardware:** Camera, embedded computer and haptic feedback device; exact parts not extracted from abstract.
- **Algorithm:** Walkable-space estimation, motion planning, object recognition/localization.
- **Dataset:** User-study maze, chair-location and crowded-navigation tasks; named benchmark not verified.
- **Participants:** User studies reported; sample size not extracted from record.
- **Metrics:** Collision-free navigation and task performance described; detailed metric definitions not extracted.
- **Findings:** Reports feasibility of vision-based navigation and object-oriented tasks through vibrations.
- **Limitations:** Review assessment: abstract alone cannot establish full scheduling policy, deployment robustness or comparative effect size.
- **Relevance:** Camera/embedded-compute/haptic integration and trajectory guidance are established.

## katz2018

Robert K. Katzschmann; Brandon Araki; Daniela Rus (2018). Safe Local Navigation for Visually Impaired Users With a Time-of-Flight and Haptic Feedback Device. IEEE Transactions on Neural Systems and Rehabilitation Engineering, vol. 26, issue 3, pages/article 583-593.

[Verified source](https://dspace.mit.edu/entities/publication/61e313da-39cd-4277-ab7b-32424827b0aa) · DOI: [10.1109/TNSRE.2018.2800665](https://doi.org/10.1109/TNSRE.2018.2800665)

Status: peer-reviewed. Coverage: institutional final-publication record and abstract.

- **Research question:** Can hands-free ranging plus haptics support local obstacle/boundary navigation?
- **Hardware:** ALVU time-of-flight sensor belt and upper-abdomen vibration strap.
- **Algorithm:** Distance-to-vibrotactile feedback; full temporal policy not extracted from abstract.
- **Dataset:** Navigation trials in physical environments; no public benchmark identified in record.
- **Participants:** 12 blind users; 162 trials reported in abstract.
- **Metrics:** Navigation/obstacle/stair detection outcomes; detailed denominators require full-text extraction.
- **Findings:** Reports successful hallway, obstacle and staircase tasks.
- **Limitations:** Review assessment: local trials do not establish universal safety; torso performance cannot be transferred to wrist cues.
- **Relevance:** Strong physical-device baseline; distinguishes real participant evidence from EchoTouch simulation.

## lin2019

Yimin Lin; Kai Wang; Wanxin Yi; Shiguo Lian (2019). Deep Learning Based Wearable Assistive System for Visually Impaired People. IEEE/CVF International Conference on Computer Vision Workshops (ACVR).

[Verified source](https://openaccess.thecvf.com/content_ICCVW_2019/html/ACVR/Lin_Deep_Learning_Based_Wearable_Assistive_System_for_Visually_Impaired_People_ICCVW_2019_paper.html)

Status: peer-reviewed. Coverage: CVF publication record and author-version full text.

- **Research question:** Can RGB-D and semantics improve obstacle-avoidance instructions and environmental queries?
- **Hardware:** Stereo RGB-D glasses, earphone, smartphone; inference on i7/GTX1080-class computer.
- **Algorithm:** FuseNet segmentation, modified GoogLeNet navigation classifier, touchscreen information retrieval.
- **Dataset:** ScanNet/Cityscapes segmentation inputs and self-collected indoor/outdoor action data.
- **Participants:** Author version reports 20 totally blind participants in navigation/perception tasks.
- **Metrics:** Action classification accuracy, completion time, collisions, subjective task assessment.
- **Findings:** Authors report improved action prediction and task performance; embedded deployment is future work.
- **Limitations:** Paper reports poor texture, close-view and night failures. Review assessment: powerful external compute and protocol-specific trials limit edge/wearable transfer.
- **Relevance:** Semantics and depth for navigation are established; laptop inference is not proof of an embedded runtime.

## barontini2021

Federica Barontini; Manuel G. Catalano; Lucia Pallottino; Barbara Leporini; Matteo Bianchi (2021). Integrating Wearable Haptics and Obstacle Avoidance for the Visually Impaired in Indoor Navigation: A User-Centered Approach. IEEE Transactions on Haptics, vol. 14, issue 1, pages/article 109-122.

[Verified source](https://pubmed.ncbi.nlm.nih.gov/32746372/) · DOI: [10.1109/TOH.2020.2996748](https://doi.org/10.1109/TOH.2020.2996748)

Status: peer-reviewed. Coverage: indexed abstract and publisher bibliographic metadata.

- **Research question:** Can end-user-driven wearable haptics support obstacle avoidance indoors?
- **Hardware:** RGB-D camera, processing unit and wearable normal/tangential force interface.
- **Algorithm:** Visual obstacle avoidance with force-cue guidance; detailed controller not extracted from abstract.
- **Dataset:** Indoor experimental tasks; named dataset not verified.
- **Participants:** Blindfolded and visually impaired participants reported; counts not verified from abstract.
- **Metrics:** Navigation and participant evaluation; detailed definitions not verified.
- **Findings:** Authors report promising indoor support following repeated user feedback during development.
- **Limitations:** Review assessment: abstract-only extraction cannot support numerical comparisons or full policy replication.
- **Relevance:** Co-design and integrated camera/haptic guidance are precedents; wrist vibration requires separate evidence.

## gao2025

Yun Gao; Dan Wu; Jie Song; Xueyi Zhang; Bangbang Hou; Hengfa Liu; Junqi Liao; Liang Zhou (2025). A wearable obstacle avoidance device for visually impaired individuals with cross-modal learning. Nature Communications, vol. 16, pages/article 2857.

[Verified source](https://pmc.ncbi.nlm.nih.gov/articles/PMC11933268/) · DOI: [10.1038/s41467-025-58085-x](https://doi.org/10.1038/s41467-025-58085-x)

Status: peer-reviewed. Coverage: full text plus publisher-deposited metadata.

- **Research question:** Can a wearable jointly meet obstacle-detection responsiveness, power and usability demands?
- **Hardware:** RGB/depth glasses with ARM/FPGA processing and smartphone; auditory/tactile output.
- **Algorithm:** Depth-aided adaptive video compression, cross-modal detection and multi-sensory hazard encoding.
- **Dataset:** Self-collected multimodal indoor/outdoor scenarios; code/data availability links provided.
- **Participants:** 12 visually impaired/blind volunteers with reported extended use; controlled indoor trials also described.
- **Metrics:** Detection/collision-avoidance definition, end-to-end delay, power, duration, trajectory and user experience.
- **Findings:** Reports integrated perception/edge-resource/alert performance in its study settings; not EchoTouch measurements.
- **Limitations:** Review assessment: task-specific definitions and deployment platform differ; its reported success is not a safety guarantee or a scheduler-only comparison.
- **Relevance:** Adaptive edge processing and hazard-level multimodal feedback already exist; do not equate EchoTouch scoring with first adaptive assistive AI.

## jones2008

Lynette A. Jones; Nadine B. Sarter (2008). Tactile Displays: Guidance for Their Design and Application. Human Factors: The Journal of the Human Factors and Ergonomics Society, vol. 50, issue 1, pages/article 90-111.

[Verified source](https://pubmed.ncbi.nlm.nih.gov/18354974/) · DOI: [10.1518/001872008X250638](https://doi.org/10.1518/001872008X250638)

Status: peer-reviewed review. Coverage: review abstract and bibliographic metadata.

- **Research question:** What perception and technology constraints guide tactile display design?
- **Hardware:** Multiple tactile interface technologies reviewed; no single new device.
- **Algorithm:** Design synthesis, not a notification-learning algorithm.
- **Dataset:** Literature review, not a single dataset.
- **Participants:** No new cohort verified in retrieved review abstract.
- **Metrics:** Perceptual/display design considerations; no pooled effect extracted.
- **Findings:** Synthesizes potential benefits and limitations for orientation, attention and sensory substitution.
- **Limitations:** Review assessment: general guidance cannot determine a wrist vocabulary or mobility safety threshold.
- **Relevance:** Supports independent cue-design/recognition work; two-cue logical capacity is not a validated human limit.

## meng2015

Fanxing Meng; Rob Gray; Cristy Ho; Mujthaba Ahtamad; Charles Spence (2015). Dynamic Vibrotactile Signals for Forward Collision Avoidance Warning Systems. Human Factors: The Journal of the Human Factors and Ergonomics Society, vol. 57, issue 2, pages/article 329-346.

[Verified source](https://pmc.ncbi.nlm.nih.gov/articles/PMC4512524/) · DOI: [10.1177/0018720814542651](https://doi.org/10.1177/0018720814542651)

Status: peer-reviewed. Coverage: full text, abstract and experimental design.

- **Research question:** Do spatially dynamic tactile collision warnings improve braking response?
- **Hardware:** Vibrotactile cues across body locations in a driving simulator.
- **Algorithm:** Toward/away, static/dynamic and intensity-pattern conditions.
- **Dataset:** Simulated car-following events, not assistive walking recordings.
- **Participants:** Four human experiments; individual sample sizes not extracted for this matrix.
- **Metrics:** Braking reaction time and comparisons across warning designs.
- **Findings:** Toward-torso signals outperform comparison patterns in reported conditions; added looming intensity provides no extra benefit.
- **Limitations:** Review assessment: driving-task effects do not generalize directly to blind mobility or a wristband.
- **Relevance:** Cue count and algorithmic latency alone cannot establish human warning effectiveness.

## vanerp2020

Jan B. F. van Erp; Katja I. Paul; Tina Mioch (2020). Tactile Working Memory Capacity of Users Who Are Blind in an Electronic Travel Aid Application with a Vibration Belt. ACM Transactions on Accessible Computing, vol. 13, issue 2, pages/article 1-14.

[Verified source](https://research.utwente.nl/en/publications/caf1b32a-8bf6-4644-947d-5cc2d6ef94c3/) · DOI: [10.1145/3372273](https://doi.org/10.1145/3372273)

Status: peer-reviewed. Coverage: institutional peer-reviewed record and detailed abstract.

- **Research question:** How do walking and distraction affect tactile working-memory capacity?
- **Hardware:** Vibrotactile torso belt.
- **Algorithm:** Sequences varying obstacle direction/pattern and memory load; not adaptive risk scoring.
- **Dataset:** Controlled one-to-five-item recall stimuli and secondary-task conditions.
- **Participants:** 14 adolescent participants who are blind.
- **Metrics:** Numerosity and location/pattern recall at a stated correctness criterion.
- **Findings:** Walking and distracting sound reduce recall; authors recommend restricting displayed items in their applied context.
- **Limitations:** Review assessment: adolescent torso-recall task does not validate a universal two-item wrist limit.
- **Relevance:** Direct evidence that notification burden and mobility context need participant evaluation.

## bliss1995

James P. Bliss; Richard D. Gilson; John E. Deaton (1995). Human probability matching behaviour in response to alarms of varying reliability. Ergonomics, vol. 38, issue 11, pages/article 2300-2312.

[Verified source](https://pubmed.ncbi.nlm.nih.gov/7498189/) · DOI: [10.1080/00140139508925269](https://doi.org/10.1080/00140139508925269)

Status: peer-reviewed. Coverage: indexed abstract and bibliographic metadata.

- **Research question:** How does alarm reliability affect operator response?
- **Hardware:** Psychomotor task with visual/auditory alarms, not a tactile wearable.
- **Algorithm:** Manipulated alarm reliability/urgency; behavioral experiment.
- **Dataset:** Laboratory task trials.
- **Participants:** 138 undergraduate students.
- **Metrics:** Alarm response frequency, speed and accuracy.
- **Findings:** Response behavior tracks perceived true-alarm probability in the reported experiment.
- **Limitations:** Review assessment: evidence concerns operator alarms, not longitudinal tactile fatigue in blind pedestrians.
- **Relevance:** Motivates measuring trust/response behavior; fewer synthetic alerts cannot itself be called reduced alarm fatigue.

## guo2017

Chuan Guo; Geoff Pleiss; Yu Sun; Kilian Q. Weinberger (2017). On Calibration of Modern Neural Networks. Proceedings of the 34th International Conference on Machine Learning, PMLR, vol. 70, pages/article 1321-1330.

[Verified source](https://proceedings.mlr.press/v70/guo17a.html)

Status: peer-reviewed. Coverage: proceedings record and full paper.

- **Research question:** How calibrated are modern neural classifiers and which post-hoc methods help?
- **Hardware:** Classifier training/evaluation; no assistive hardware.
- **Algorithm:** Temperature scaling and alternative post-hoc calibration methods.
- **Dataset:** Image and text classification benchmarks, including CIFAR/ImageNet settings.
- **Participants:** No human participant study.
- **Metrics:** Reliability diagrams, ECE and probabilistic prediction quality.
- **Findings:** Accuracy does not ensure calibration; simple temperature scaling often helps on tested distributions.
- **Limitations:** Review assessment: in-distribution classifier calibration is not validated hazard likelihood or shift robustness.
- **Relevance:** Requires a stated correctness target and disjoint fitting/evaluation for EchoTouch confidence.

## kendall2017

Alex Kendall; Yarin Gal (2017). What Uncertainties Do We Need in Bayesian Deep Learning for Computer Vision?. Advances in Neural Information Processing Systems, vol. 30.

[Verified source](https://proceedings.neurips.cc/paper/2017/hash/2650d6089a6d640c5e85b2b88265dc2b-Abstract.html)

Status: peer-reviewed. Coverage: proceedings record and author-version full text.

- **Research question:** How do aleatoric and epistemic uncertainty differ for vision prediction?
- **Hardware:** Vision-network experiments, not an assistive wearable.
- **Algorithm:** Input-dependent noise modeling with approximate Bayesian uncertainty.
- **Dataset:** Semantic segmentation and depth-regression benchmarks.
- **Participants:** No human participant study.
- **Metrics:** Segmentation/depth performance and uncertainty behavior.
- **Findings:** Separates observation noise from model uncertainty and demonstrates different behaviors under data limitations.
- **Limitations:** Review assessment: does not supply a tactile scheduler or a calibrated physical collision probability.
- **Relevance:** EchoTouch's supplied noise scale and histogram must not be described as a complete Bayesian uncertainty model.

## ovadia2019

Yaniv Ovadia; Emily Fertig; Jie Ren; Zachary Nado; D. Sculley; Sebastian Nowozin; Joshua Dillon; Balaji Lakshminarayanan; Jasper Snoek (2019). Can You Trust Your Model's Uncertainty? Evaluating Predictive Uncertainty Under Dataset Shift. Advances in Neural Information Processing Systems, vol. 32.

[Verified source](https://papers.nips.cc/paper/9547-can-you-trust-your-models-uncertainty-evaluating-predictive-uncertainty-under-dataset-shift)

Status: peer-reviewed. Coverage: proceedings metadata and author-version full text.

- **Research question:** How reliable are predictive uncertainty methods under shifted inputs?
- **Hardware:** ML benchmarking; no assistive device.
- **Algorithm:** Comparison of Bayesian/non-Bayesian uncertainty and calibration approaches.
- **Dataset:** Classification tasks with shifted/corrupted data.
- **Participants:** No human participant study.
- **Metrics:** Predictive accuracy and calibration/probabilistic quality under shift.
- **Findings:** Post-hoc calibration can degrade under shift; model marginalization methods are stronger in some tested settings.
- **Limitations:** Review assessment: benchmark families are not mobile RGB-D hazards or participant behavior.
- **Relevance:** Directly motivates reporting poor-depth/camera-motion calibration failures separately from pooled Brier.

## geifman2017

Yonatan Geifman; Ran El-Yaniv (2017). Selective Classification for Deep Neural Networks. Advances in Neural Information Processing Systems, vol. 30.

[Verified source](https://papers.nips.cc/paper/7073-selective-classification-for-deep-neural-networks)

Status: peer-reviewed. Coverage: proceedings metadata and author-version full text.

- **Research question:** Can neural prediction trade coverage for a specified classification-risk level?
- **Hardware:** Classifier computation; no wearable.
- **Algorithm:** Selection/rejection based on confidence and risk control.
- **Dataset:** CIFAR and ImageNet classification.
- **Participants:** No human participant study.
- **Metrics:** Selective classification risk and coverage.
- **Findings:** Demonstrates risk/coverage control in its classification setting.
- **Limitations:** Review assessment: rejecting a mobility warning can itself be harmful; classifier assumptions/guarantees do not transfer to EchoTouch.
- **Relevance:** Unknown-state handling and rejected-hazard costs need explicit evaluation, not borrowed risk guarantees.

## song2015

Shuran Song; Samuel P. Lichtenberg; Jianxiong Xiao (2015). SUN RGB-D: A RGB-D Scene Understanding Benchmark Suite. IEEE Conference on Computer Vision and Pattern Recognition, pages/article 567-576.

[Verified source](https://openaccess.thecvf.com/content_cvpr_2015/html/Song_SUN_RGB-D_A_2015_CVPR_paper.html)

Status: peer-reviewed. Coverage: CVF publication record and abstract.

- **Research question:** Can a multi-sensor annotated benchmark support high-level 3D scene understanding?
- **Hardware:** Four RGB-D sensor types.
- **Algorithm:** Benchmark/annotation framework and scene-understanding evaluation.
- **Dataset:** SUN RGB-D annotated RGB-D images and room/object labels.
- **Participants:** No participant evaluation reported in retrieved abstract.
- **Metrics:** 3D scene/object understanding tasks and cross-sensor bias.
- **Findings:** Provides a large annotated multi-sensor scene benchmark.
- **Limitations:** Review assessment: isolated images and scene labels do not provide temporal hazard onset/deadlines.
- **Relevance:** Useful perception candidate after rights/split review; not ready-made scheduler ground truth.

## sturm2012

Jürgen Sturm; Nikolas Engelhard; Felix Endres; Wolfram Burgard; Daniel Cremers (2012). A Benchmark for the Evaluation of RGB-D SLAM Systems. IEEE/RSJ International Conference on Intelligent Robots and Systems.

[Verified source](https://cvg.cit.tum.de/_media/spezial/bib/sturm12iros.pdf)

Status: peer-reviewed. Coverage: full primary paper and current official dataset page.

- **Research question:** How can RGB-D SLAM/odometry be compared against accurate camera-motion ground truth?
- **Hardware:** Kinect, motion capture; handheld and robot-mounted capture.
- **Algorithm:** Benchmark with relative-pose and absolute-trajectory error evaluation.
- **Dataset:** Original TUM RGB-D release with office/industrial sequences.
- **Participants:** No assistive participant evaluation.
- **Metrics:** Relative pose error and absolute trajectory error.
- **Findings:** Provides synchronized RGB-D/pose data and reproducible evaluation tools.
- **Limitations:** Review assessment: camera pose is not object collision/hazard truth. Original paper and current page state different license versions; inspect chosen archive.
- **Relevance:** Appropriate candidate for ego-motion/depth-failure tests after new hazard annotation; no EchoTouch real-data claim.

## khusro2022

Shah Khusro; Babar Shah; Inayat Khan; Sumayya Rahman (2022). Haptic Feedback to Assist Blind People in Indoor Environment Using Vibration Patterns. Sensors, vol. 22, issue 1, pages/article 361.

[Verified source](https://www.mdpi.com/1424-8220/22/1/361) · DOI: [10.3390/s22010361](https://doi.org/10.3390/s22010361)

Status: peer-reviewed. Coverage: full text, pattern design and evaluation sections.

- **Research question:** Can smartphone vibration patterns communicate indoor navigation and risk-related information?
- **Hardware:** Smartphone vibration motor/application.
- **Algorithm:** Task taxonomy and Morse-inspired temporal pattern vocabulary.
- **Dataset:** Designed task/pattern set; not a RGB-D hazard dataset.
- **Participants:** 24 blind participants reported.
- **Metrics:** Pattern recognition and mixed-mode survey/questionnaire assessment.
- **Findings:** Authors report that some patterns communicate better than others; no single pooled recognition number is adopted here.
- **Limitations:** Review assessment: pattern recognition is not continuous hazard scheduling; abstract pattern/percentage reporting requires careful task-specific extraction.
- **Relevance:** A small vocabulary needs recognition testing; semantic warning design is established.

## hazra2024

Sudip Hazra; Panos S. Shiakolas (2024). On the Effects of Personalizing Vibrotactile Feedback to Facilitate User Interaction With a Robotic System. IEEE Access, vol. 12, pages/article 126518-126530.

[Verified source](https://mavmatrix.uta.edu/utalibraries_openinitiativespubs/5/) · DOI: [10.1109/ACCESS.2024.3451354](https://doi.org/10.1109/ACCESS.2024.3451354)

Status: peer-reviewed. Coverage: institutional abstract and bibliographic metadata; full PDF unavailable.

- **Research question:** Do users prefer defining personalized vibrotactile feedback for robotic interaction?
- **Hardware:** Robotic interaction with non-verbal input and vibrotactile output; exact device not extracted.
- **Algorithm:** User-defined feedback and action confirmation; exact personalization procedure needs full-text extraction.
- **Dataset:** Interaction/evaluation trials, not mobility data.
- **Participants:** Participant evaluation reported; sample count not verified from accessible abstract.
- **Metrics:** Action success, NASA-TLX and post-task questionnaire.
- **Findings:** Authors report preference for personalized feedback and improving task success with repetition.
- **Limitations:** Review assessment: robot interaction does not establish safety-preserving adaptive mobility warnings.
- **Relevance:** Personalization itself is established; require user feedback and independent mobility evaluation.

## zhang2026

Rongtao Zhang; Xin Zhu; Masoume Pourebadi Khotbehsara; Warren Dao; Erdem Bıyık; Heather Culbertson (2026). Vibrotactile Preference Learning: Uncertainty-Aware Preference Learning for Personalized Vibration Feedback. Proceedings of the 34th ACM Conference on User Modeling, Adaptation and Personalization, pages/article 445-449.

[Verified source](https://doi.org/10.1145/3774935.3806784) · DOI: [10.1145/3774935.3806784](https://doi.org/10.1145/3774935.3806784)

Status: peer-reviewed. Coverage: publisher-deposited Crossref metadata and author-version full text; ACM page blocked.

- **Research question:** Can uncertainty-aware pairwise preference learning personalize vibration with limited user queries?
- **Hardware:** Microsoft Xbox controller vibrotactile feedback.
- **Algorithm:** Gaussian-process preference model, reported judgment uncertainty and information-gain query selection.
- **Dataset:** Per-user pairwise comparisons and manually tuned reference stimuli.
- **Participants:** 13 participants in author-version study; not a blind-mobility cohort.
- **Metrics:** Preference prediction, recommendation assessment, session duration and NASA-TLX.
- **Findings:** Authors report individualized preference learning within their interaction budget.
- **Limitations:** Review assessment: controller preferences do not demonstrate hazard prioritization, wrist recognition or safety constraints.
- **Relevance:** Direct prior art against broad novelty for uncertainty-aware personalized haptics; EchoTouch must focus on scheduling evaluation.

## kozlov2026

Timofei Kozlov; Artem Trandofilov; Georgii Gazaryan; Issatay Tokmurziyev; Miguel Altamirano Cabrera; Dzmitry Tsetserukou (2026). GuideTouch: An Obstacle Avoidance Device with Tactile Feedback for Visually Impaired. arXiv:2601.13813v2.

[Verified source](https://arxiv.org/html/2601.13813v2)

Status: preprint; archival publication status not verified. Coverage: author-version full text and arXiv author metadata.

- **Research question:** Can a standalone ToF wearable convey directional obstacles through four tactile actuators?
- **Hardware:** Two multizone ToF sensors, ESP32, four scarf-mounted motors, optical-cover cleaning.
- **Algorithm:** Depth zones with temporal outlier filtering and direction-to-actuator mapping.
- **Dataset:** Designed pattern-recognition and device trials.
- **Participants:** 22 initial cue-study participants; 14 visually impaired participants in preliminary cue tests; separate requirement interviews reported.
- **Metrics:** Pattern recognition/confusion, component tests; dynamic mobility evaluation remains future work.
- **Findings:** Reports recognizable simpler cue combinations under mainly static first-use evaluation.
- **Limitations:** Paper identifies dynamic evaluation/training as future work; torso/scarf results do not establish wrist performance.
- **Relevance:** Four-actuator depth-zone feedback is not novel; distinguish preprint from peer-reviewed evidence.
