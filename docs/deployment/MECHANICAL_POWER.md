# Mechanical and power planning — Phase E, not fit-validated

## Manufacturer constraints and measured-file provenance

Arduino's [ABX00181 datasheet](https://docs.arduino.cc/resources/datasheets/ABX00181-datasheet.pdf),
modified 2026-10-30, documents board outline **160×100 mm** and **25.8 mm height
excluding the SoM heatsink/fan** (mechanical section pp.49–52). Its safety section
p.53 instructs at least **20 cm device-to-user separation during operation**.
Chest integration is therefore **blocked**, not approved by this planning exercise.
Obtain product-specific clarification/compliance assessment; switching off Wi-Fi or
using BLE does not by itself waive the published instruction.

Luxonis' [official mechanical directory](https://github.com/luxonis/oak-hardware/tree/master/DM9098_OAK-D-S2/Mechanical)
links the exact USB S2 [enclosure STEP](https://oak-files.fra1.cdn.digitaloceanspaces.com/OAK-D-S2/DM9098S2_enclosure.stp),
[STL](https://oak-files.fra1.cdn.digitaloceanspaces.com/OAK-D-S2/DM9098S2_enclosure.STL)
and PCBA STEP. The retrieved binary STL has 245488 triangles and coordinate extents
**97.0000×29.5000×23.1009**. The associated enclosure STEP explicitly declares
millimeter length units. Treat **approximately 97×29.5×23.1 mm as a provisional CAD
envelope**, inferred from these associated files; STL has no intrinsic units and
same-revision correspondence/physical dimensions are not independently checked.
This is mesh inspection, **not an assembly collision/fit check**.

Hashes, unit records and the bounding calculation are under `deployment/research/`;
vendor CAD bytes stay in ignored `deployment/local/cad/`. No third-party CAD asset
license or redistribution permission is asserted. The manufacturer's 2021 camera
PDF and current production unit may differ; record AF/FF variant, USB model and date.

## Concept layout

`deployment/mechanical/bench_envelope.scad` is a **bench envelope concept**, not
manufacturing CAD or a validated chest enclosure. It refuses to render without an
explicit full assembled board height. Render axes are X width, Y height, Z depth;
camera optical axis and final STEP orientation must be checked separately.

Place the camera above the board in an unobstructed front opening, on a removable
rigid cross-member. Keep the stereo baseline horizontal and do not twist or clamp
the optical housing. Locate compute on required standoffs behind a removable
ventilated cover; keep fan inlet/exhaust open with a protected plenum. Put the
battery outside the hot compute bay with strain-relieved interconnects and a
serviceable protected power module. This layout can inform a future harness only
after the body-separation gate is resolved.

Initial *design allowances* (not measured clearances): 5 mm outline margin,
10 mm camera/board separator, 30 mm side service/cable bay, 3 mm front/rear void,
2.4 mm conceptual wall. Before connector, cable, fan and mounting details, the
concept outer XY envelope is about **204.8×154.3 mm** with that side bay; depth is
`full_board_height + 10.8 mm`, or greater if actual camera/cable protrusions require.
These are arithmetic concept dimensions, not validated usable volume. The board
does not support describing this as a compact badge without a measured redesign.

## Fit checklist before dimension release

- Import Arduino's [actual STEP](https://docs.arduino.cc/resources/models/ABX00181-step.zip)
  for the correct revision and Luxonis S2 STEP/PCBA into a CAD kernel. Confirm units,
  origins and optical axes; save imported file hashes and assembly transforms.
- Measure full heatsink/fan envelope, underside solder/standoff clearance, fastener
  heads, connector shells, radio antenna keepouts and actual board mounting holes.
  PDF extracted drawing numbers are not sufficient to locate holes reliably.
- Model actual USB-A/USB-C/PD/barrel plugs and bends, cable shield/strain relief and
  connector extraction space. A nominal 30 mm bay is not a bend-radius approval.
  Secure both camera and board cables so pulls do not load PCB sockets.
- Do not cover any RGB/stereo lens or add uncalibrated optical material. For each
  aperture use its actual sensor/lens FOV, standoff and tolerance; a forward recess
  d needs additional aperture margin `2*d*tan(FOV/2)` in each applicable axis.
  Check full field, disparity calibration, alignment and flare after assembly.
- Verify airflow in mounted orientation and with plausible clothing/strap obstruction.
  Fan clearance, grilles, service access and thermal barriers require physical tests;
  chip maximum temperature is not a human-contact limit. Do not design a sealed case.
- Provide tactilely distinguishable pause/mode/power controls accessible without
  opening the enclosure, connector guards, rounded edges, serviceable battery and
  a harness/quick release whose load is not carried by cables. Quantify mass and
  center of gravity after actual parts are weighed; none is estimated as measured.
- Save interference volumes, minimum clearances, section views, lens rays, mounting
  drawings and a reviewer-signed fit report. Then caliper-check a nonpowered fit
  prototype and run thermal/power/strain tests off-body. No such report exists.

## Power architecture and budget

Bench compute: regulated 12 V/5 A supply with correct polarity/connector, current
limit and vendor active cooling. Compare negotiated 20 V PD only with a known
supported source/cable. Neither supply rating is a measurement of consumption.
Prefer bench supply before choosing a wearable pack. Do not power VENTUNO from
a single raw Li-ion cell or 5 V-only USB source.

Use 7.5 W as provisional camera operating budget from its older PDF, then verify
startup and cable loss against the actual port capability. Combine with measured
compute, storage, radio, conversion and transient loads; preserve rail/connector
ratings. External board-input power already includes its USB camera. Measure camera
rail separately to attribute costs, **not to add it a second time** to total input.
Vendor application/NPU workloads are reference conditions, not EchoTouch numbers.

For a future separate battery with measured average load P and requested hours T,
planning energy is `E_Wh >= P*T/(conversion_efficiency*usable_cell_fraction)` plus an
explicit reserve. Derive peak regulator/cell/connector ratings from worst measured
transients and fault protection, not average energy. Capacity, chemistry, mass,
run-time target, efficiency and derating remain unspecified; no battery-life claim.

Wrist power is separate: protected cell, chemistry-matched charger/load sharing,
regulated logic, motor-profile-specific driver supply, fuse, local enable and
decoupling. Scope concurrent ERM startup/stall, bus errors, brownout and charging
temperature. Final motor rated/stall current, voltage and mechanical preload are
required before PCB traces, regulators, protection and cell capacity are selected.
