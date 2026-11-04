# Phase 5A/B staged lab bring-up checklist

This checklist closes documentation/discovery preparation only. The new directive
was received through the start of Phase5B and ends at “the manufacturer's”; remaining
sections are pending. No unreceived requirements are presumed complete.

Acceptance before declaring the first physical prototype working: real depth units
and registration measured, sustained matched RGB-D/AI processing, verified MCU
bridge/electrical cutoff and instrumented motor response. USB descriptors, RGB
frames, simulated masks and Linux ACKs cannot individually satisfy that claim.

## 0. Preserve and identify

- [x] Clean starting worktree at d9b1906; historical experiments preserved.
- [x] Check Phase4 artifacts:245 tests,1170 comparisons,1560 calibration runs,
  30 recorded frames and3 duty refusals; moving-camera guidance/fallback unavailable.
- [x] Distinguish subsequent269-test software and prior actual RGB/USB evidence.
- [x] Fresh USB/ADB discovery: no attached test devices; user defers to next lab day.
- [ ] Reconnect UNO Q and Astra by USB with motors/driver circuitry unwired.
- [ ] Count distinct drivers versus mux; photograph chip/revision/product labels.
- [ ] Record exact board SKU/revisions, camera label/connector/power rating and
  currently installed versions. Store per-unit serials and raw photos privately.

## 1. Read-only discovery

Run from repo root, choosing a **new** ignored evidence path:

```sh
UV_CACHE_DIR=.uv-cache uv run --frozen --all-extras python -m phase5.diagnostics \
  --output results/local/lab-host-new.json
deployment/local/phase5-tools/platform-tools/adb devices -l
```

- [ ] Verify depth2bc5:0403, RGB2bc5:0501 and UNO2341:0078; unexpected products stop
  automatic selection. USB bcdDevice is not a verified firmware identifier.
- [ ] Select actual ADB device and obtain Linux inventory via diagnostics `--adb`
  and `--device`; no GPIO writes, bus scan or firmware update.
- [ ] Identify SDK/library/plugin availability and exact ABI. Do not install a
  mismatched binary or replace the board image to make a demo appear to work.

## 2. Camera before haptics

- [ ] Probe actual RGB with existing `echotouch.camera --probe --rgb-helper ...`.
- [ ] Identify which application/runtime, if any, actually displays **depth** on
  the Mac. A colored webcam display is not a depth-frame measurement.
- [ ] Link/run existing legacy OpenNI bridge on a verified supported environment;
  record SDK version, firmware query status,640×480 depth mode, stride, units,
  invalid values, device/host timestamps and sequence gaps.
- [ ] Survey known distances, compare axial depth with the corresponding measured
  geometry, report unknown pixels/error; retain failed/unplug trials.
- [ ] Independently calibrate intrinsics/distortion/extrinsics and temporal pairing.
  Current fusion requires rectified images and external evidence; do not toggle
  verified flags because image sizes or visually plausible boxes agree.
- [ ] Test capture timeout, depth loss, camera unplug/reconnect epoch, stale frames
  and bounded queues. No previous observation survives as current evidence.
- [ ] Run live-virtual A/B/C on the same recorded input; record latency and failures.
  Preserve unaligned RGB-only behavior with unknown object distances.

## 3. UNO software then electrical design

- [ ] Repeat virtual-only USB service handshake/ACK test with exact board identity.
- [ ] Pin App Lab/core/RouterBridge versions; compile MCU program before upload.
- [ ] Review existing flashed sketch and present exact upload/circuit plan before
  changing physical outputs. Linux GPIO nodes are not assumed MCU header buses.
- [ ] Verify unpowered button contacts, mux jumpers and driver chip/board revision.
- [ ] Verify motor voltage/current, pull-ups, supply protection, common reference,
  startup/stall demand and safe off path; never power motors directly from GPIO.
- [ ] Test one motor only after approved wiring. Instrument pause, timeout,
  disconnect and actual activation/off delay before enabling more channels.
- [ ] Extend to four channels only after quantity and power margin are confirmed.

## 4. Prototype and research gates

- [ ] Measure end-to-end camera event→physical vibration with independent timing.
- [ ] Power, thermal, endurance, cable strain, enclosure/CAD and radio separation.
- [ ] Independent event labels and matched-budget A/B/C evaluation, including misses
  and false alerts. Recording/session is the statistical unit, not each frame.
- [ ] Accessible controls/patterns and ethics determination before participant work.

Physical mode stays disabled until its documented gates pass. No uncontrolled
navigation or personal mobility reliance. See BENCH_PLAN.md for ten bench scenarios,
REPRODUCE.md for commands and PROTOCOL.md for current virtual-only USB semantics.
