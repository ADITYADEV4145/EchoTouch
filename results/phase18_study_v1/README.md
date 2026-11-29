# Frozen primary synthetic experiment

240 sequences ×10 configurations =2400 runs. Heldout200 sequences in20 seed blocks
contain160 hazard episodes per method. This is known-template synthetic evidence,
not real recordings, physical hardware or participants. Original study files are
retained without result edits. Protocol9a5fad8 and infrastructure f94512b precede execution.

- `sequences.jsonl.gz`: all serialized primitive observations and independent latent
  simulator labels. No method receives those labels as input.
- `trace.jsonl.gz`: full synthetic evidence/decisions/intents/virtual output/host costs.
  The compressed file is intentionally substantial; it contains no camera imagery.
- `inputs.json`, `metrics.csv`, `events.csv`, `summary.json`: hashes, per-sequence
  metrics, episode outcomes and original aggregates/contrasts.
- `environment.json`, policy, source manifest/archive and `protocol.json`: exact
  provenance. Later source/presentation changes are separately archived in docs/phase18.

Caution: legacy `unavailability_detected_ticks` is an edge-notification count (20/220),
while newer wrappers record persistent state. The original counter/trace is retained;
[secondary_v2](../phase18_secondary_v2/availability.csv) reconstructs the documented
legacy health latch and preserves the raw count in its own column. This diagnostic
clarification changes no primary hazards, accepted cues, policies or outcome counts.
The four-cue rolling allowance restarts every8s; normalized cues/min is not a sustained
4/min guarantee. See [interpretation](../../docs/phase18/INTERPRETATION_NOTES.md).

[Final report](../phase18_report_v2/REPORT.md) ·
[Final analysis](../phase18_analysis_v2/summary.json) ·
[Protocol/reproduction](../../docs/phase18/REPRODUCE.md).
