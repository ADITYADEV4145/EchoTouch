# Optimization, robustness and hardware validation plan

## Optimization status

No optimization is accepted. The model remains the hashed raw YOLOX-Nano 416,
batch1, CPUExecutionProvider, one thread. Separate actual latency distributions
exist for the unchanged reference; they do not establish optimized accuracy.

| Candidate | Feasible investigation | Required acceptance evidence / current limit |
|---|---|---|
| INT8/static quantization | Development-only representative RGB-D image calibration, frozen export/hash | Independent object/depth and hazard labels, per-domain errors and matched budget; absent |
| QNN/HTP export | Supported Ubuntu conversion host, actual BSP/QAIRT operator/partition check | Board memory/latency/power/accuracy measurements; absent |
| Lower resolution | Matching raw output grids/decoder/export, never feed arbitrary shape into fixed decoder | Small/near-object recall, false/missed hazards and depth association accuracy; absent |
| Batch changes | Online batch1 reference; batching can increase waiting | Capture-to-alert deadlines under actual load; no batching claim |
| Frame skip/asynchronous | Bounded latest queue counts discarded frames | Re-evaluate intermittent/fast hazards at identical input availability; no automatic skipping policy improvement claim |
| Memory reuse | Reuse buffers only under explicit lifetime ownership | RSS/long soak and exact output equivalence; not yet benchmarked |

Annotate independent recordings before these comparisons. Labels must come from
reviewed geometry/manual event annotations, not the model under test. Split by
recording/location/session and participant where relevant, with disjoint training,
validation and held-out sources. Record occlusion, depth/motion reliability, event
onset/deadline/direction and exclusions; retain uncertain labels for adjudication.
Use paired recording/scenario aggregates, not frame-wise significance. Seed studies
from the same template do not establish independent real-world effects. Report
misses with deadlines and conditional latency separately; include suppressed,
rate-limited and unknown output. No optimizer may pass using speed alone.

## Deterministic verification now

Tests cover input shape/types, depth corruption/coverage, sync/timestamp/sequence
disorder, source timeout/reconnect, recording hashes/path constraints, weak texture,
known stationary/moving-object compensation, queue overwrite accounting, model
exceptions, post-inference stale output, late ACKs, missing ACKs, source silence,
BLE disconnect, five patterns, native priority/duty/expiry/fault/session replay,
GPIO HAL failure, unverified motor profiles and mocked secure GATT boundaries.
The recorded benchmark is a sequential one-frame-in-flight replay, not target
load or physical timing. Virtual time follows recording offsets; CPU compute does
not advance that clock. Wall-clock and virtual deadlines are tested separately.

## Hardware test matrix (all pending)

| Test | Evidence to retain | Pass rule before next stage |
|---|---|---|
| Board/OS/runtime | Product/photo identifier, redacted serial, image hash, installed SDK/library manifest | Exact approved product/BSP; no missing operators/provider substitution |
| Camera initialize/reconnect | USB descriptors/speed, SDK logs, source epoch/session changes | Correct S2 device, fresh-session recovery; no stale alerts |
| Depth and alignment | Calibration board recordings, output intrinsics, RGB-depth time deltas, invalid masks | Predeclared calibrated geometry/time thresholds across intended range; unknown outputs explicit |
| Inference | Hashed model/export, labeled held-out recordings, latency/RSS per stage | Predeclared hazard/object noninferiority margin, reviewed labels; no test-set tuning |
| BLE security/transport | Bond/encryption evidence, sequence/nonce corruption captures, ACK distributions | Reject unauthorized/old-session/stale commands; independent timeout stops |
| Drivers/motors | Scope traces of four outputs, EN/reset/brownout/stuck-bus tests | Correct verified voltage/current limits; fail quiet under every tested fault |
| Physical end-to-end | Common clock or external trigger, camera event, radio trace, electrical motor onset; mechanical vibration sensor if available | Report median/p95/p99/max and misses, separate electrical from perceived onset; no assumed 20 ms bound |
| Power/thermal | Supply/battery voltage-current traces, temperatures/fan/throttle logs | Approved component limits, user-contact assessment, brownout/fan-fault safe behavior |
| Stability | Multi-hour fixed workload, memory/queue/drop counters, reconnect tests | No unbounded memory, stale actuation, latched unsafe output or silent empty scene |
| Mechanical/RF | CAD fit/part measurements, swept clearance/torque/pull-off, radio-separation record | Actual fit and applicable ≥20 cm requirement satisfied; otherwise stop |

Hardware acceptance thresholds that depend on intended use, electrical parts and
human response must be set prospectively with the responsible team. This document
does not approve unmeasured safety margins. Participant work needs appropriate ethics
review, accessible consent, orientation/training, stop controls and monitoring.
No participant enrollment, clinical benefit or real-world navigation claim is supplied.
