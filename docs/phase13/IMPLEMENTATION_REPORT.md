# Phase13 — Astra driver evidence

The connected VENTUNO Q enumerated Astra Pro depth 2bc5:0403 and RGB 2bc5:0501.
The isolated, operator-privileged native diagnostic compiled successfully against the
existing ARM64 vendor SDK, initialized OpenNI2 and enumerated the depth device.
**Device::open failed with USB transfer timeouts after about17.5s.** Cleanup finished;
stream creation/start/frame reception were never reached. [Redacted receipt](evidence/target-trial.json).
Ubuntu24.04.4/kernel6.8.0-1089-qcom did not resolve this profile. Two operator invocations
are retained, not counted as independent performance samples. SDK timestamps use UTC
2026-11-29; local project date is2026-11-28. Exit code was not captured.

## Established and unresolved

- VERIFIED: exact USB identities/all alternate descriptors, ELF64/AArch64 core/plugin,
  dependencies resolving, raw USB nodes root:root0664 (ordinary arduino lacks write),
  successful privileged USB handle open/interface claim, then failed API device open.
- VERIFIED: depth descriptor has bulk IN81/82; no OUT01. Saved older same-run log
  nevertheless obtains firmware5.8.22 after reporting missing OUT01. That historical
  response is not a current firmware measurement. Missing OUT alone is not a proven
  cause. Permission explains ordinary-user access, not the privileged failure.
- INFERRED: firmware/control-transport/driver compatibility remains a plausible cause.
  Faulty physical camera and unsupported Qualcomm kernel are not established diagnoses.
- TESTED ONLY IN SIMULATION: diagnostic stage/frame validation, deadline enforcement,
  cleanup hangs, invalid buffers/strides/units, dropouts and refusal of forged qualification.
- BLOCKED: actual depth, units, alignment, timing/mount/range accuracy, metric guidance.
- NOT TESTED: fresh post-trial RGB regression, physical output, power/thermal/endurance.
  Earlier working RGB evidence is retained; no new RGB PASS is claimed.

Production camera/runtime and original target checkout were not changed. No firmware,
global libraries, USB permissions, service, motor power or alternative device installed.
The standalone native probe mode configuration is volatile acquisition setup. Private
logs/SDK binaries/serials stay outside Git. The target archive hash differs from the
Phase5 outer archive; a common official download identity is not established.

## Software

`deployment/phase13/astra_probe.cpp` emits granular stages before blocking calls and
checks raw frame metadata before numeric summaries. It never certifies depth.
`python -m phase13.probe inventory --output <new.json>` reads Linux sysfs/static ELF.
`plan` validates an explicitly hashed private runtime and `capture` uses a bounded
supervisor, private copy and locked pre-attempt ledger. Same fingerprint cannot retry;
known failing SDK needs new causal evidence. Kernel/descriptor/binary/mode bytes are
part of fingerprint. Merely writing an explanation does not permit the same fingerprint.
No automatic privilege escalation. C++ fixture API is original test code, not vendor SDK.

Build with CMake and explicit `OPENNI2_INCLUDE_DIR`/`OPENNI2_LIBRARY` paths, or the
strict C++17 command in the private native-build receipt. Supervisor config requires
schema/source_url/sdk_version/sdk_files/runtime_directory/executable/executable_sha256/
uri/width/height/fps/max_frames/seconds/driver_change_evidence; pin all .so/.ini files.
First run static plan. Do not re-run current failing hardware profile. Full verification
commands and results are recorded in [checks](evidence/checks.json).

## Next causal experiment and rollback

Send the [vendor questions](VENDOR_SUPPORT.md) manually if desired. Obtain an explicitly
supported legacy0403 ARM64 driver/firmware pairing or a vendor diagnosis. Before any
new trial compare archive and ELF/config hashes, exact supported OS/architecture and
release notes; review actual causal change, copy privately, retain working RGB path,
bound open/read/shutdown, preserve failures. Rollback removes only the new private
workspace. No firmware/global change is authorized by this report. A successful raw
frame still needs independent units/calibration/range/timing qualification.
