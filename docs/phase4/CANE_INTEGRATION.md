# Removable upper-cane assembly: blocked integration specification

This preserves the VENTUNO Q, USB OAK-D S2, conventional cane, UNO Q development
role, four ERMs, four DRV2605Ls, TCA9548A and two buttons. No replacement controller,
battery, regulator, antenna or radio is silently introduced.

## Radio separation gate

Rechecked the [actual ABX00181 datasheet](https://docs.arduino.cc/resources/datasheets/ABX00181-datasheet.pdf),
modified 2026-10-30. Its English safety instructions (p.53), RED/UK body separation
(p.57), FCC (p.59) and ISED (p.61) retain at least 20 cm separation during operation.
A reference to similar boards is not the evidence. Do not assume a cane accessory
exempts the assembly or that only a few millimeters of enclosure matter.

The gripping hand, other hand, torso and bystanders may enter the required distance
throughout the cane sweep and handling. Measure minimum separation from the relevant
radiating assembly to the closest person over full use, not just static shaft-to-chest
spacing. If the actual upper-shaft arrangement cannot satisfy applicable instructions,
**wearable operation is blocked** pending manufacturer/integration assessment.
No antenna relocation, board substitution or acceptance of reduced separation is
approved. Any proposed remedy needs an explicit design decision before deployment.

## Dimensional and mechanical inputs

| Component | Vendor dimension input | Limit |
|---|---|---|
| VENTUNO Q | 160×100 mm; 25.8 mm stated height excludes heatsink/fan | Full assembly/fan/connector height not fitted |
| OAK-D S2 USB | [December 2021 product PDF](https://github.com/luxonis/depthai-hardware/raw/refs/heads/master/DM9098_OAK-D-S2/Datasheet/OAK-D-S2_Datasheet.pdf) lists 97×29.5×22.9 mm | Verify exact revision, enclosure and mounting interfaces on actual unit |
| Power, cables, protective enclosure | Not selected or measured | No final box dimensions, battery runtime or mass claim |

A CAD fit check has **not** been completed. Board footprint is only a lower bound;
allow actual fan intake/exhaust, connector bends, USB-C/A strain relief, board
standoffs, insulated fasteners, retention and service clearances. Use removable,
non-slip, non-sharp clamping without weakening the cane shaft. Verify pull-off,
torsional slip and emergency detachment on a fixture before any mobility trial.

The [exact camera product page](https://docs.luxonis.com/hardware/products/OAK-D%20S2)
lists color HFOV/VFOV 66°/54°, stereo 80°/55° and 75 mm baseline. These are nominal
sensor optics, not guaranteed aligned output FOV after resizing/cropping. Model the
actual output frustum, hand/shaft occlusion, ground visibility and camera pitch/roll
through the entire swing. Autofocus/rolling shutter, blur and stereo failures under
motion must be measured. No additional IMU is assumed or required by the implementation.

Measure assembly mass and center of mass. About the grip, added static moment is
`sum(m_i * g * r_perp_i)`; swing inertia grows with `sum(m_i * r_i^2)`. Values are
unknown until parts are weighed and mount offsets measured. Do not infer acceptable
fatigue or balance from a drawing. Keep cables clear of the grip and cane sweep;
protect connectors against repeated bending and snagging without obstructing folding.

Power regulation, battery protection/charging, fusing/current limits and hard-off
controls are **additional required circuitry**, not already supplied. Vendor supply
capacity is not actual current draw. Validate isolation from conductive shaft,
short circuit behavior, charging interlocks and cable transients on the bench.
Retain the fan and measure hot surfaces under fault/load. No ingress/impact rating
is assigned; unsealed openings, water and impacts require separate protection testing.
Accessible button placement and distinguishability require user feedback and an
approved protocol. This accessory has no validated mobility-safety performance.
