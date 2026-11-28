# Real depth bring-up — not yet verified

Current truth from the user and prior evidence: Astra RGB works; depth USB2bc5:0403
enumerates; legacy OpenNI initialization times out; no verified live depth frames,
unit accuracy or RGB-depth alignment on VENTUNO Q. Phase11 makes no new hardware
measurement. This blocker is not repaired by the synthetic bridge-failure test.
The available UNO Q is not silently substituted for the intended deployment board.
No flashing, SDK replacement, motor power or firmware upload occurs in this phase.

1. On the actual target, record host/OS/architecture, exact board identity, USB tree,
   PID/VID/serial where exposed, camera label/revision, firmware read-only information,
   power and negotiated link speed, driver/SDK/library hashes. Use the Phase5/6
   documented exact-device discovery workflow. Keep raw identifiers/footage private.
2. Investigate initialization against the vendor support matrix for this exact camera,
   SDK and host; RGB UVC success does not demonstrate depth. Preserve timeout logs.
   Do not claim compatible firmware from a similar Astra or flash anything. If a
   replacement is necessary, obtain user authorization before changing hardware.
3. Once existing OpenNIDepth can genuinely start, `AstraOpenNI` is the bounded diagnostic
   adapter. Run under `if __name__ == '__main__'` because acquisition uses spawn. Use
   `DepthCapture(source, operational_origin=Origin.LIVE).events(max_frames=300,
   duration_s=10)` and record actual capabilities/status/valid fractions/timestamps.
   Consumption must close its generator on interruption. No failure emits pixels.
4. Prove format100 vs101 scale against independent known distances, invalid behavior,
   repeatability, dropped/duplicate timestamps and actual USB disconnect recovery.
   A successfully negotiated scale is still a driver declaration, not measured units.
5. Capture synchronized RGB/depth-imager calibration views, withheld alignment tests
   and mount-domain evidence following CALIBRATION_AND_METHODS.md. An RGB webcam
   index is not a depth-imager calibration identity. Record named independent clocks,
   mapping uncertainty/expiry, jitter and end-to-end capture/processing latency.
6. Repeat under cane motion/remount, varying range/material/light and occlusion;
   record power/thermal and sustained stability. Keep hardware outcomes separate
   from recorded-data and simulation checks. Stale/degraded frames must clear metric
   output. Do not use an unsupported range for physical hazard warnings.
7. Only after genuine receipts exist, design and review a unit-bound qualification
   path and explicit runtime integration. The current live gate deliberately has
   no enable switch. Test A→C/D degradation and explicit operator requalification
   before considering hardware output. Wearable electrical/user-study gates remain
   separate and unresolved; no claim of navigation readiness follows from depth alone.

| Required gate | Phase11 outcome |
|---|---|
| Genuine live depth capture | NOT VERIFIED — legacy driver timeout |
| Measured units / known-distance accuracy | NOT VERIFIED |
| Physical repeatability / invalid pixels | NOT VERIFIED |
| RGB-depth alignment / mount validity | NOT VERIFIED |
| Sustained depth stream and USB recovery | NOT VERIFIED |
| Actual integrated sensor latency | NOT VERIFIED |
| Physical metric hazard guidance | UNAVAILABLE |

The bounded worker, lifecycle and simulated-disconnect tests qualify software error
handling only. Diagnostic live reads would remain unqualified even if the SDK starts.
