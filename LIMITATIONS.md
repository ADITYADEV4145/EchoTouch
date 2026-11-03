# Current limitations

Phase 2A corrects the audited motion-flag, ACK-admission, recovery-evidence and
isolated-depth defects in software. Historical results describe the earlier source;
see [behavioral changes](docs/phase2/PHASE2A_REPORT.md). Spatial support can miss
one/two-pixel obstacles and cannot reject every depth cluster. Explicit source-health
assertions still require a trustworthy acquisition implementation. Queued STOP is
not physical delivery or actuation evidence. The proposed upper-cane mount needs
radio separation, motion, optical, weight, thermal and mobility verification; it
does not inherit validation from a chest-mounted concept.

- All reported evaluation is synthetic. No real recordings, user study, measured
  hardware power, actual tactile recognition or assistive benefit is established.
- The event engine receives oracle IDs/categories/context and noisy velocities
  derived from true constant-velocity trajectories. It does not detect objects,
  track video, estimate ego-motion or classify real contexts. The Phase 0 pixel
  fixtures remain a separate path. Phase 2's new post-detection adapter projects
  provided boxes to metric tracks, but no real detector, moving-camera compensation
  or real-recording validation is implemented in that increment.
- Split seeds are disjoint but the same ten hand-designed families occur in every
  split. Template bootstrap intervals describe synthetic-mixture sensitivity, not
  generalization to unseen environments or population inference.
- Hazard geometry, 3s horizon and .8s deadline are protocol assumptions. Real body
  height/motion, warning needs and annotation uncertainty require co-design and
  adjudication. No noninferiority margin or safety preservation has been validated.
- C reduces burden relative to defaults, but a larger distance threshold yields
  fewer deadline misses. Simpler Stage 2 has better deadline outcomes than Stage 3.
  All adverse results remain in the report; greater complexity is not proof of benefit.
- Risk scores are heuristic priorities, not probabilities. The 2-sigma margin is
  not a calibrated interval. Histogram calibration concerns synthetic observation
  correctness, not hazards or human relevance. Aggregate Brier can hide scenario shift.
- Ablations remove specified terms, not every use of a concept: distance-score
  ablation retains emergency guards; direction-score ablation retains cue sectors.
  Coupled inputs and overrides can hide effects.
- Deferral aging only promotes within equal urgency. No hard fairness guarantee
  exists under sustained overload. There is no source-silence watchdog, physical
  stop/mute, BLE TTL, acknowledgment/reconnection or firmware motor watchdog.
- Cue metrics use known IDs/true direction. A combined cue can match several hazards
  without evidence a user distinguishes multiple objects. Precision counts cues;
  recall counts events. Conditional latency excludes misses; inspect both deadlines
  and misses. No user recognition or cognitive burden was measured.
- Real unknown/incomplete annotation intervals are unsupported. No public dataset
  was downloaded; several candidates' terms remain unresolved. Check archive rights,
  splits, registration and depth quality before acquisition or training.
- No learned prioritizer, personalization, online update, drift detector or rollback
  implementation exists. Stage 4/5 remain gated by appropriate labels and validation.
- Cues are logical pulses. Phase 0's HapticSimulator uses max-overlap intensity and
  experimental status patterns. No DRV2605L waveform emulation or actual transport
  exists. Wrist placement and vocabulary require collaborator recognition tests.
- VENTUNO chest suitability, complete CAD geometry, battery life, skin temperature,
  DepthAI/runtime support and application-level BLE compatibility remain unverified.
- Local verification is macOS arm64/Python 3.12. Remote matrix CI has not run. Timing
  is descriptive host wall time, not a target-device speed or real-time guarantee.
- The literature review is targeted and novelty unproven. Obtain institutional
  ethics/IRB determination before formal human research. This is not a certified
  mobility system or a replacement for established mobility aids.

## Separate deployment prototype

The deployment mock is not BLE firmware or electrical validation. Virtual ticks,
injected clocks/battery and software enable gates do not establish physical stop
latency, ERM onset, current/voltage, RF resilience or battery safety. SDK/wheel and
BSP support require the exact physical VENTUNO image. Manufacturer body-separation
instructions currently block a validated chest mounting. See docs/deployment/.
