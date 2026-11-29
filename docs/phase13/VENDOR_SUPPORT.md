# Vendor escalation package — prepared, not sent

Attach redacted target-trial.json, complete interface/alternate/endpoint inventory
(depth SHA629c139a…), SDK/core/plugin hashes and bounded probe source. Full logs may
contain USB URIs; review privately before sharing. Do not include footage or credentials.

Questions:
1. Is legacy ASTRA Pro 2bc5:0403 supported by this exact2.3.0.86-beta6 ARM64 build
   on Ubuntu24.04/kernel6.8.0-1089-qcom? Which tested runtime is supported?
2. Is absent bulk OUT01 expected with EP0 fallback? Which control protocol applies?
3. Why can USB handle open/interface0 claim succeed while GetVersion times out?
4. What read-only capture would distinguish firmware/protocol/host controller faults?
5. Supply supported firmware/SDK matrix and signed/hashable archive; do not request a
   blind firmware flash. Historical log FW5.8.22 is not a fresh query.
6. Confirm depth units/invalid codes, calibration access, clock semantics and RGB-depth
   registration support specifically for0403, not Astra Pro Plus.

Evidence does not establish that the camera is broken, nor that OUT01 is fatal.
