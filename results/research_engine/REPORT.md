# Synthetic research engine results

200 generated sequences; 50 development, 50 validation, 100 held-out. Ten reused scenario templates; 21 variants, 4200 total replay runs. No real recordings or human participants.

## Held-out defaults

| System | Precision | Recall | Missed | Missed/late | Redundant cues | Cues/min |
|---|---:|---:|---:|---:|---:|---:|
| A | 0.465 | 1.000 | 0 | 61 | 931 | 163.65 |
| B | 0.418 | 0.975 | 2 | 62 | 263 | 64.42 |
| C | 0.596 | 0.988 | 1 | 45 | 33 | 29.93 |

Precision counts direction-compatible physical cues; recall counts annotated hazard episodes. They have different units and are not combined into an F1 score. Missed/late includes all misses. Health status events are excluded from cue burden. Motor duty is logical proximity output only.

## Development-selected alternatives

A selected **A_distance_3.0**, B selected **B_refresh_0.2** using only development sequences and the frozen lexicographic objective. All held-out sweep outcomes are retained; do not choose a new winner from them.
- A_distance_3.0: 21 missed/late, 0 missed, 265.95 cues/min, precision 0.340.
- B_refresh_0.2: 61 missed/late, 0 missed, 163.65 cues/min, precision 0.465.

## Error analysis and unsuccessful components

- stationary: missed/late A=0, B=0, C=0; C false cues=14.
- approaching: missed/late A=9, B=9, C=2; C false cues=19.
- crossing: missed/late A=7, B=7, C=7; C false cues=24.
- crowded: missed/late A=10, B=10, C=9; C false cues=25.
- sparse: missed/late A=0, B=0, C=0; C false cues=8.
- poor_depth: missed/late A=7, B=8, C=8; C false cues=32.
- partial_occlusion: missed/late A=8, B=8, C=8; C false cues=11.
- intermittent: missed/late A=10, B=10, C=1; C false cues=9.
- camera_motion: missed/late A=0, B=0, C=0; C false cues=8.
- sensor_failure: missed/late A=10, B=10, C=10; C false cues=11.

Ablations (same held-out input, no retuning):

- C_no_class: missed/late change +9; cues/min change -1.20.
- C_no_confidence: missed/late change -5; cues/min change +5.85.
- C_no_context: missed/late change +3; cues/min change -0.75.
- C_no_cooldown: missed/late change -4; cues/min change +80.10.
- C_no_density: missed/late change +0; cues/min change +0.00.
- C_no_depth_uncertainty: missed/late change +1; cues/min change -4.43.
- C_no_direction: missed/late change +13; cues/min change -1.57.
- C_no_distance: missed/late change +15; cues/min change -2.03.
- C_no_motion: missed/late change +23; cues/min change -4.35.
- C_no_persistence: missed/late change +14; cues/min change -1.95.
- C_raw: missed/late change +3; cues/min change +4.35.
- C_stage1: missed/late change -5; cues/min change -2.25.
- C_stage2: missed/late change -6; cues/min change -1.95.

A zero or adverse ablation change does not demonstrate that a feature is useful. Several terms may be dominated by urgency overrides or correlated inputs. Calibration is fitted to synthetic observation correctness, not hazards; report per-family failures before any deployment.

## Calibration

- development: raw Brier 0.1149; calibrated 0.0961 (3463 observations).
- validation: raw Brier 0.1090; calibrated 0.0937 (3465 observations).
- heldout: raw Brier 0.1150; calibrated 0.0976 (6915 observations).

## Computational cost

Per-step wall time includes risk, health checks and scheduling; excludes perception, recording IO, transport and user response. Values below are the median across sequences of each sequence's p95 step time (not a pooled p95). Runs are serial and timing is host/load/order dependent, not a real-time bound.
- A: 5.89 µs.
- B: 5.18 µs.
- C: 12.81 µs.

## Statistical scope and limitations

paired_template_intervals.csv uses 4000 seeded paired bootstrap resamples of ten template-family mean differences. Seeds within a template are averaged before resampling. These intervals describe sensitivity to this artificial template mixture; templates are hand-designed, not a random real-world sample. No p-values, clinical noninferiority claim or frame-level independent-subject analysis is made. Conditional latency excludes misses and must be read alongside miss/deadline counts. Observations have oracle identities/classes/context and noisy ground-truth-derived velocities: this is a scheduler test, not a perception or tracking benchmark. All variants saw exactly the same input hash.

The ten templates are reused across splits: this tests new generator seeds, not unseen environment classes. Poor-depth and camera-motion families expose shift, but are not external-distribution validation. No lightweight learned prioritization or personalization was trained. Real sensor/transport failure handling, user recognition, ethics approval and hardware measurements remain open.

See docs/RESEARCH_ENGINE_METHODS.md for formulas, annotation definitions, feature-ablation scope and dataset acquisition gates.
