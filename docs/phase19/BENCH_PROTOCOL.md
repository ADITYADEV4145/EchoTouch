# Progressive bench protocol — NOT PERFORMED / NOT AUTHORIZED

Use no person as a target or weight-bearing test fixture. This is a proposal requiring
actual device/setup and reviewed criteria. Release software does not schedule physical
tests. All17 records in configs/phase19/bench_templates.json are NOT TESTED; blank fields
are null. `python -m phase19.bench --record FILE` checks one record's completeness only,
never authenticates observations, accepts risk, authorizes motors or clears a gate.

## Preconditions and records

Identify exact board/OS/source/model, camera/USB/firmware, controller/core/firmware,
four actual drivers/motors, supply/protection/cutoff, mount/profile and cables. Current
complete wrist inventory and power/cutoff are unresolved; genuine depth remains FAIL.
Use current-limited reviewed supplies and independently verified output-off control.
No firmware upload, radio provisioning, battery test or destructive loading is covered
by software test authorization. Use Phase15 electrical/commissioning and Phase17 fit/
power protocols; do not improvise around missing prerequisites.

Before a test: freeze procedure/criteria SHA256, acceptable limits from intended use,
manufacturer/device constraints and uncertainty; record ambient, instrument calibration/
resolution/bandwidth and clock mapping. Do not derive limits after seeing the result.
Store session/assembly/operator, expected behavior, actual observation, timing, faults,
notes and raw evidence hashes. Host T0..T7 and external T8 are distinct. Physical PASS/
FAIL needs raw instrument evidence; software callback or ACK is insufficient. Device IDs,
raw imagery and operator identifiers remain private; publish aggregate redacted scope.

## Ordered stages and test cards

| Stage / test IDs | Apparatus and independent measurement | Expected behavior / stopping gate |
|---|---|---|
|0 identity/unpowered inspection|Actual labels, continuity, shorts, connector/rail polarity and inventory; cameras/MCU exact identity|Missing part/revision/supply/cutoff means BLOCKED, not substitute hardware|
|1 STATIC_TARGET / OCCLUSION|Reference geometry and stationary artificial target, source frame catalog, optical visibility|Trace source/perception/status; unknown depth does not create metric hazard or safe-route claim|
|2 KNOWN_DISTANCE / CALIBRATION_REINSTALL|Independent range reference/target, Phase14 clocks/masks/registration/mount protocol|Measured uncertainty/association within predeclared limits; genuine depth first; currently BLOCKED|
|3 MOVING_TARGET / MULTIPLE_TARGETS|Reviewed low-energy controlled target apparatus, independently timestamped trajectory|Same scene data across policies; trace onset/deadline, detection/tracking/score/intent; no person in path|
|4 CAMERA_SWEEP / CABLE_MOTION|Unoccupied cane fixture with reviewed bounded angles, forces/cycles, optical/strain witness measures|Cane/grip/tip/sweep unobstructed; no slip, snag, cable damage or hidden calibration validity|
|5 PATTERN_REFERENCE / DUTY_AND_EXPIRY|Reviewed single motor off-body, scope/current probe plus vibration sensor; then four channels only after individual acceptance|Actual waveform/onset/off/expiry and channel isolation match reviewed profile; no driver INT-as-enable shortcut|
|6 CAMERA_DISCONNECT / CONTROLLER_DISCONNECT|Reviewed source/link loss, synchronized external output measurement|Permission revoked, command expires and actual output off within approved bound; no automatic enable/replay after reconnect|
|7 EMERGENCY_STOP / REBOOT_OFF|Physical controls/independent energy cutoff, instrument every channel across reset/power-cycle|All off, no retained output; emergency persistence and new session/authorization externally demonstrated|
|8 OVERLOAD / POWER_INTEGRITY|Bounded non-destructive CPU/IO stalls and reviewed instrumented supply conditions|Central fault/stop, stable supply and independent motor cutoff; no intentional short or unsafe cell experiment|
|9 SUSTAINED_OPERATION|Manual Phase17 60/180/300s diagnostic rehearsals, then reviewed final intended-use duration|FPS/latency/RSS/process-tree/load/temperature/power/error/recovery criteria met; incomplete run FAIL, missing evidence BLOCKED|

Final endurance duration/physical thresholds are still TBD. Do not claim the short
software rehearsals satisfy them. Physical repeated packets/frames are nested in
session/assembly; they are not independent participants or evidence of user benefit.

## Stop and recovery

Any unexpected motion/output, uncontrolled vibration, heat/current/odor/swelling,
fan/power fault, loose mount/cable, incomplete instrument trace, unavailable source,
clock/profile mismatch or operator concern stops progression. Use STOP_ALL then the
verified independent power isolation if output persists; do not rely on BLE/OS alone.
Follow the approved local electrical/emergency response procedure; no battery/fire
procedure is invented here. Save failed observations without overwriting them. Inspect
unpowered, resolve cause, requalify affected source/calibration/assembly and obtain a
new explicitly enabled session. Restored connection alone never authorizes resumption.
