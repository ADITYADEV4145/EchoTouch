# Mechanical requirements and cane-top mount specification

Status: BLOCKED for physical fit, manufacture and handling acceptance. Layout is
camera by handle → flexible cable → separately carried VENTUNO Q enclosure; wristband
wireless. The conventional cane is the primary mechanical mobility tool. No compute
board/battery is added to its shaft in this design. No rendered image or CAD fit is claimed.

## Measurements required before detailed geometry

Use actual cane/camera/connector revisions. Record instrument ID, resolution, uncertainty,
operator/date, measurement photo/file hash and repeats. Store images privately. Blank
means unknown, never zero. `configs/phase17/mechanical_measurements.json` is the editable
measurement record; its null values are deliberate, not manufacturing dimensions.

| Quantity | Method and reference | Current result |
|---|---|---|
| Bare cane, camera, mount, cane-borne cable masses | Calibrated scale; weigh separately and assembled; split carried cable/support load | NOT MEASURED |
| Total added mass and balance | Same reference grip datum, balance fixture; compare baseline and assembly | NOT MEASURED |
| Cane diameter/taper/ovality/wall/finish | Calipers at attachment stations, several rotations; manufacturer restrictions | NOT MEASURED |
| Grip/control/hand envelope | Actual cane plus collaborator-informed envelope; unpowered bench clearance first | NOT MEASURED |
| Camera body/stand/connector/cable envelope | Calipers plus plug removal and bend space; do not use photo scale | NOT MEASURED |
| Angle/extrinsics and reinstall repeatability | Reference target/inclinometer and Phase14 mount protocol | NOT MEASURED |
| Actual FOV and optical obstruction | Exact stream intrinsics/image target, all retained settings | NOT MEASURED |
| Carried enclosure dimensions and mass | Actual board/cooling/stand-offs/connectors, cable access and service tools | NOT MEASURED |

`phase17.tools mechanical` computes mass-weighted 1D balance and added static moment
from supplied measurements. PASS means arithmetic inputs complete, not safe handling.
The signed x coordinate is along the cane from the chosen grip datum. Static moment
uses the horizontal gravity-worst-case projection; it excludes transverse offsets,
sweeping inertia, user load and snag tension. Weighing a separate carried enclosure
must not enter cane balance. Record 3D/inertial/reference evidence before dynamic claims.
Acceptable added mass/moment/grip clearance are not invented universal limits: determine
with cane constraints, accessibility collaborators and reviewed handling protocol.

## Mount interface specification (requirements, not dimensioned drawing)

- Removable two-part clamped collar with compatible soft liner is a candidate, subject
  to actual cane geometry/manufacturer constraints. No drilling, crushing, adhesive
  damage or permanent modification. Clamp torque, liner, wall/material and fastener
  selection remain TBD after coupon/fixture evaluation and measurement.
- All retained hardware captive or secured against loss; rounded edges, insulated
  fasteners/wiring, no protruding snag points. Grip, wrist loop, folding joints, sweep
  envelope, tip contact and emergency release must remain accessible and functional.
- Camera optical windows clear of collar, cable, fingers and protective lip throughout
  proposed adjustment. Impact shield must not occlude IR/projector/RGB paths or trap heat.
- Keyed orientation datum and witness marks support repeatable reinstallation. Adjustment
  is locked only after measured calibration; removal, slipping or adjustment invalidates
  the physical mount qualification and requires Phase14 review/recalibration.
- Route cable toward carried unit using a measured service loop and strain relief at
  each enclosure. Do not tie a taut cable to hand/neck or use electrical USB retention
  as load-bearing hardware. Define a deliberate release strategy after fixture trials;
  do not invent a breakaway force or disconnect under unsafe tension.
- Compute enclosure must support board/cooling assembly without loading PCB connectors;
  preserve fan intake/exhaust and service access. No ingress/drop/skin-contact rating.
  Vendor board envelope is reference information, not measured as-built enclosure size.

## Fit and non-user-loaded motion protocol

Record baseline clearances/balance. Use an unoccupied fixture and soft catcher; no
person relies on the modified cane. Inspect stationary optical views, then manually
exercise ordinary sweep geometry at low energy, repeat removal/reinstallation, examine
cable travel/abrasion/connector play, controlled occlusion and tilt. Moderate cable
loading/vibration require a separately bounded, instrumented fixture procedure with
forces/angles/cycles selected in advance; no destructive loading is authorized here.

Stop at any slip, crack, pinch, obstruction, snag, unintended force transfer, damaged
cable/connector, loss of tip clearance, sudden heat or unexpected power reset. Record
failures without retightening away the original evidence. Missing slip sensor means
runtime mount status UNVERIFIED; host temperature cannot certify mount integrity.

Physical PASS requires actual dimensional fit/CAD interference check, measured optical
clearance, reinstall stability and cane-function acceptance. Only then consider reviewed
supervised handling; formal participant research needs institutional ethics determination.
