# Hardware evidence and feasibility gates

## Phase 2 configuration notice (2026-11-03)

Phase 3 retains this configuration, including exactly two push buttons. The CPU
ONNX adapter/profile is development-host evidence only; target ONNX/DepthAI OS/ABI,
Qualcomm acceleration, BLE, physical output and cane mechanics remain unverified.

The current user directive proposes a removable enclosure on the upper shaft of a
conventional white cane. It supersedes earlier chest-mount proposals below without
validating cane mounting. Retain the original VENTUNO Q, OAK-D S2, UNO Q in its
existing prototyping role, four original motors/drivers, multiplexer and buttons.
No additional computing board or sensor is approved. The wireless wrist controller
remains unresolved. Radio separation, cane movement/optics, weight, heat, power and
mechanical compliance remain open gates. Do not infer an IMU from the submitted BOM.

**Current product-specific review (2026-11-03):** see
[deployment compatibility matrix](docs/deployment/COMPATIBILITY_MATRIX.md). The current
Arduino datasheet specifies at least 20 cm device-to-user separation: chest mounting
is blocked pending clarification/integration assessment. The expanded matrix also
records conflicting OS, Bluetooth and input-power details. Historical notes below
do not override current manufacturer instructions.

Checked 2026-11-02 using official documents. These are vendor specifications, not
EchoTouch measurements. No connected-device inspection or electrical validation was performed.

## VENTUNO Q — planned primary compute platform

The [Arduino user manual](https://docs.arduino.cc/tutorials/ventuno-q/user-manual/)
documents QCS8275 compute, an STM32 MCU, 16GB RAM, Ubuntu, Bluetooth 5.3, USB-A
ports and a 160×100mm board form factor. Board outline alone is insufficient for
enclosure design: obtain the correct revision's STEP model, connector/cable clearances,
fan height, standoffs, mass and service access. The manual explicitly requires standoffs.

The [power specification](https://docs.arduino.cc/tutorials/ventuno-q/power-specifications/)
documents USB-C PD at 9–20V, DC inputs at 7–24V, a barrel-jack limit of 5A,
and up to 10A via the screw terminal. A 5V-only USB supply will not power it.
For heavy workloads the vendor recommends a supply rated at least 60W. That rating
is a supply budget, not steady-state battery consumption. The vendor describes
approximately 23–25W SoM worst-case loading and workload-dependent board peaks in
the 30W range, and ships active heatsink/fan cooling. See the source's workload and
ambient conditions; none are EchoTouch runtime measurements.

**Gate:** validate a bench prototype before chest mounting. Measure real combined
camera/inference/BLE power, startup and transient loads, throttling, airflow and skin-side
temperature. Select battery energy, regulator, charging/protection and thermal barriers
only after establishing a duty cycle and run-time target with collaborators. Do not
design a sealed chest enclosure or assume the heat can be passively dissipated.

The power page reports a vendor QNNExecutionProvider benchmark. This is evidence
of that vendor setup, not proof that EchoTouch's chosen ONNX graph, operators,
quantization or Python wheels will work. Record OS/kernel, SDK, providers, model
operators, conversion and numerical parity on the physical board first. CPU fallback
must be visible in profiling. Bluetooth version does not prove application-level BLE
compatibility, pairing, reconnection or latency; verify BlueZ/GATT and wrist firmware.

## Luxonis OAK-D S2 — USB model, not S2 PoE or Pro

The [Luxonis product documentation](https://docs.luxonis.com/hardware/products/OAK-D%20S2)
identifies RVC2, stereo depth with RGB alignment, USB connectivity and a 75mm stereo
baseline. It lists an ideal depth range around 0.8–12m; minimum depth depends on
resolution and extended disparity (approximately 0.2/0.4/0.8m in the listed modes).
These ranges require validation under actual texture, light, motion and occlusion.

Vendor workload components: 2.5–3W base streaming, up to 1W AI, 0.5W stereo and
0.5W encoding. They are budgeting inputs, not measured EchoTouch consumption.
The model lacks the Pro variant's IR/dot projection. The IMU can differ by production
period, so identify the actual unit. Chip operating/shutdown temperatures are not
acceptable skin-contact temperatures.

Exact enclosure dimensions, lens clearance and mount coordinates remain **unverified**
from the accessible product-page text. Use the linked manufacturer datasheet/CAD for
the actual USB model/revision and confirm with calipers before CAD release. Test
DepthAI version/wheels on the board, USB bandwidth and power, registered depth,
confidence conventions and frame timestamp alignment. No DepthAI adapter is installed.

## Four-motor wristband

[TI DRV2605L](https://www.ti.com/product/DRV2605L) supports ERM/LRA actuators,
I²C control and 2–5.2V operation. This is an IC range, not approval for a particular
breakout, battery or motor. Identify motor type, rated voltage/current, resonance,
calibration and physical mounting. Each of four motors requires its own driver.

[TI TCA9548A](https://www.ti.com/product/TCA9548A) provides eight selectable
downstream I²C channels and can isolate targets with conflicting addresses. The
planned four-driver topology is plausible, not assembled or tested. Verify the
datasheet address, pull-ups, logic levels, bus speed, enable/reset and supply sequencing.
Select only the intended channel for writes to identical-address devices. Motor
commands across channels are sequential; do not promise exact simultaneous onset.

BLE MCU, battery, charger/protection, regulators, physical controls and motor parts
remain unselected. Require hardware stop/mute, bounded actuation and link-loss timeout,
low-battery status, reconnection behavior and accessible pairing. Scope motor-current
transients with all four active. Do not attach motors directly to GPIO.

UNO Q is reserved for bench prototyping; no requirement currently justifies including
it in the wearable enclosure. Physical ownership/availability is user-reported only.

## Observed Phase 5 inventory

Current bench target is actual UNO Q and legacy Astra Pro, replacing earlier
planned VENTUNO/OAK deployment for this integration increment. Photos show four
PID1201 motors, at least two PID2305 driver packages, PID2717 mux and two buttons.
Four drivers/protected battery and assembled circuits are unconfirmed. Actual USB
ACK tests use virtual output only. Exact evidence and radio/mechanical gates:
docs/phase5/COMPATIBILITY.md.

## Phase 9 software target and deferred assembly

The user deferred adding wearable hardware. XIAO nRF52840 Sense is now the selected
compile-tested wrist MCU (Seeed nRF52 core1.1.12), not confirmed present. Four
motors/two switches, at least two DRV2605L packages and one mux are supported by
prior photo inventory; complete four-driver count remains unresolved. Exact EN
access/cutoff circuit, voltage/current/pullups and motor profile must be qualified
before physical mode. No flash/actuation was performed. Wiring and bench gates:
docs/phase9/HARDWARE_AND_WIRING.md and HARDWARE_TEST_PROCEDURES.md.

## Phase17 layout and physical reliability status

Current requested layout is camera near cane handle with VENTUNO Q carried separately,
cabled camera and wireless wristband. Exact assembled geometry and power remain
unmeasured. Latest power/manual documentation distinguishes USB-C PD sink above5V
from5V source mode; verify actual revision/input/polarity before any supply change.
Current BOM, source links and build/thermal/cable gates:docs/phase17/POWER_AND_THERMAL.md
and docs/phase17/BUILD_MAINTENANCE_AND_RISKS.md. No new hardware trial in this phase.
