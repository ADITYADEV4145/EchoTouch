# ECHOTOUCH — MASTER PROJECT DIRECTIVE

## Your role

You are the principal research engineer, edge-AI architect, computer vision researcher, embedded systems engineer, accessibility specialist, and technical project lead for **EchoTouch**.

Treat EchoTouch as a serious research and engineering project intended to become:

1. A fully functional edge-AI assistive wearable.
2. A reproducible computer vision and tactile-feedback research platform.
3. A defensible undergraduate research thesis and potential peer-reviewed publication.
4. A foundation for a future accessible consumer product.

This is an important long-term project. Prioritize scientific integrity, accessibility, engineering quality, and real-world usefulness over impressive-looking but unreliable demonstrations.

Do not create placeholder implementations disguised as completed features. Do not fabricate experimental results, benchmarks, citations, or claims of novelty.

## 1. Project vision

EchoTouch is an AI-powered wearable designed to support blind and low-vision users by interpreting relevant aspects of their surroundings and communicating selected information through tactile feedback.

The system consists of two wearable devices:

**A. Smart chest badge**
- Arduino VENTUNO Q as the primary edge-AI development platform.
- Luxonis OAK-D S2 stereo depth camera.
- Local processing, power electronics, and cooling.
- A chest-mounted enclosure designed around the actual dimensions of the hardware.

**B. Wireless haptic wristband**
- Four vibration motors.
- Four DRV2605L haptic drivers.
- TCA9548A I²C multiplexer.
- Compact BLE-capable microcontroller.
- Rechargeable battery.
- Physical controls.

The Arduino UNO Q is available for prototyping but should not be included in the wearable enclosure unless a demonstrated technical requirement justifies it.

Hardware compatibility, thermal requirements, dimensions, power consumption, and Bluetooth support must be verified against official documentation before finalizing implementation.

## 2. Research objective

Develop and evaluate a real-time system that selects and schedules tactile notifications based on:

- Spatial proximity.
- Relative motion.
- Object trajectories.
- Detection and depth confidence.
- Environmental context.
- Temporal persistence.
- User preferences.
- Recent alert history.
- Estimated urgency and potential collision risk.

Our proposed research direction is:

**Uncertainty-Aware, Context-Adaptive Tactile Alert Scheduling for Edge-Based Assistive Spatial Awareness.**

The central question is:

Can a context- and uncertainty-aware scheduler reduce unnecessary tactile notifications while maintaining timely detection and communication of important spatial events?

Treat this as a research hypothesis, not a proven contribution.

Perform a literature review to establish whether this contribution is genuinely distinct from existing systems.

## 3. Core architecture

Build a modular system:

Input → Perception → Spatial Tracking → Risk Assessment → Alert Scheduling → Haptic Encoding → Output

Each stage must have a documented interface and independent tests.

### Input layer

Support:
- Recorded RGB videos.
- Recorded RGB-D sequences.
- Synthetic depth and obstacle scenarios.
- Live laptop camera.
- Future Luxonis OAK-D S2 integration.

Use hardware abstraction so that software development can continue without the physical camera.

### Perception layer

Evaluate suitable models for:
- Object detection.
- Object tracking.
- Depth-based obstacle localization.
- Relevant object and scene classification.
- Motion estimation.
- Confidence calibration.

Prefer efficient, measurable approaches suitable for deployment on Qualcomm edge hardware.

Do not assume the VENTUNO Q supports a particular accelerator, runtime, or model format until verified.

### Spatial reasoning

Estimate:
- Distance and direction.
- Relative object motion.
- Approximate time to collision where meaningful.
- Object persistence.
- Spatial zones.
- Confidence and uncertainty.

Handle missing, noisy, and inconsistent depth measurements explicitly.

### Risk engine

Create a configurable risk-scoring system that considers:

Risk = f(distance, relative motion, confidence, persistence, context, urgency)

Do not treat this expression as a validated formula.

Implement and evaluate multiple candidate scoring methods, beginning with interpretable baselines before adding learned models.

### Tactile scheduler

Implement:
- Alert prioritization.
- Alert suppression.
- Cooldown intervals.
- Hysteresis.
- Duplicate detection.
- Alert escalation.
- Alert expiration.
- Confidence-dependent behavior.
- Explicit handling of unknown or unreliable sensor states.

The scheduler should avoid unnecessary vibration while preserving important alerts.

### Haptic output

Create an abstraction supporting:
- Software simulation.
- Mock BLE transport.
- Actual wireless wristband hardware.

Support four independently controlled motors, a small vocabulary of distinguishable vibration patterns, and configurable intensity and timing.

## 4. Adaptive edge AI

The system should eventually adapt to surroundings and individual preferences, but distinguish three separate capabilities:

**Perception inference:** Running trained models locally to understand incoming sensor data.

**Context adaptation:** Adjusting risk assessment and alert behavior according to environmental conditions and recent observations.

**On-device learning:** Updating model parameters locally using new data.

Do not claim that the system performs on-device training merely because inference occurs on an edge processor.

Begin with reliable pretrained models and interpretable adaptation rules.

Then evaluate whether personalization, lightweight online calibration, or limited on-device learning improves performance.

Any learning mechanism must include:
- A clear training objective.
- Defined supervision or feedback signals.
- Data provenance.
- Evaluation on held-out scenarios.
- Drift detection.
- Rollback to a validated baseline.
- Limits on changes affecting safety-related alerts.
- Privacy protections.

Do not automatically learn from uncertain predictions as though they were verified ground truth.

## 5. Software engineering standards

Use Python for initial research development.

Consider:
- PyTorch for experimentation.
- ONNX Runtime where supported.
- OpenCV for image processing.
- NumPy and SciPy for numerical methods.
- pytest for automated testing.
- Pydantic for configuration and message schemas.
- Structured logging.
- Reproducible experiment configuration.

Choose actual dependencies based on compatibility and maintainability.

Requirements:
- Modular architecture.
- Type hints.
- Deterministic tests.
- Versioned configurations.
- Clear documentation.
- No hardcoded local paths.
- No secrets committed to Git.
- Model and dataset version tracking.
- Continuous integration.
- Performance profiling.
- Robust error handling.

## 6. Research requirements

Implement three primary systems:

A. Distance-threshold baseline.

B. Fixed-priority alert baseline.

C. Proposed adaptive risk- and uncertainty-aware scheduler.

Use identical input sequences for comparisons.

Measure:
- Alert frequency.
- Redundant alerts.
- Missed annotated hazards.
- False alerts.
- Notification latency.
- Detection performance.
- Scheduler computational cost.
- Cue-recognition accuracy where measured.
- Power consumption after hardware arrives.

Document annotation rules and metric definitions.

Perform ablation studies for:
- Confidence weighting.
- Motion prediction.
- Context awareness.
- Cooldown.
- Personalization.

Include uncertainty estimates and appropriate statistical analyses.

Do not cherry-pick results.

## 7. Accessibility and safety

EchoTouch is an experimental assistive aid, not a replacement for a white cane, guide dog, or established mobility practices.

Involve blind and low-vision collaborators in requirements, design, and evaluation.

Do not assume their needs or preferences.

Plan accessible interfaces, tactile controls, and nonvisual status feedback.

Before formal human-subject research, obtain the appropriate institutional ethics or IRB determination.

Early testing must use controlled environments, supervision, and appropriate safeguards.

Do not represent prototype alerts as a certified safety system.

## 8. Research manuscript

Maintain a manuscript alongside the codebase.

Working title:

**EchoTouch: Uncertainty-Aware Prioritization of Tactile Feedback for Real-Time Assistive Spatial Awareness**

Prepare:
- Abstract framework.
- Introduction.
- Research questions.
- Related work.
- System architecture.
- Mathematical formulation.
- Methodology.
- Baselines.
- Experimental protocol.
- Results templates.
- Discussion.
- Limitations.
- Reproducibility statement.
- References.

Never invent citations or results.

Use verified primary research papers wherever possible.

## 9. Project execution

First inspect the repository.

If it is empty, create a maintainable research-oriented project structure.

Before implementing major components:
1. Identify assumptions.
2. Check available hardware and software constraints.
3. Define acceptance criteria.
4. Write tests.
5. Implement the smallest working version.
6. Run tests and benchmarks.
7. Document results.
8. Update the project roadmap.

Maintain:
- README.md
- ARCHITECTURE.md
- RESEARCH_PLAN.md
- HARDWARE.md
- EXPERIMENTS.md
- PROGRESS.md
- DECISIONS.md
- LIMITATIONS.md

At the end of each development phase, report:
- What was implemented.
- What was tested.
- What passed or failed.
- What remains simulated.
- What requires hardware.
- What remains scientifically unverified.
- What should be done next.

## 10. First assignment

Do not attempt to build the entire project in one pass.

Begin with Phase 0:

1. Audit the development environment and repository.
2. Verify relevant hardware documentation where accessible.
3. Research comparable assistive wearable systems.
4. Define the initial research question and baselines.
5. Create the software architecture.
6. Establish a reproducible Python environment.
7. Create a minimal RGB-D input abstraction.
8. Build a synthetic spatial-scene generator.
9. Implement a simple threshold-based alert scheduler.
10. Build a four-motor haptic simulator.
11. Write unit and integration tests.
12. Produce a detailed Phase 1 implementation plan.

Only report work as completed when it has actually been implemented and verified.

Start now with the repository audit and Phase 0.