# Phase 5A hardware inventory

Status: 2026-11-03; current deployment is **UNO Q + Orbbec Astra Pro**.
VENTUNO Q and OAK-D S2 remain intended future targets, not available test devices.
No substitution, wiring, flashing or physical actuation was performed in this increment.

## Evidence levels and current access

- **Verified:** repository artifacts, prior USB/product identities, actual prior RGB
  frames and prior UNO Linux USB acknowledgments, within their stated scope.
- **Tested only in simulation:** injected camera/fault/calibration tests, mock BLE,
  native portable wrist logic and virtual motor masks.
- **Inferred:** approximate RAM variant from reported memory; not a board revision.
- **Unverified:** PCB revisions, assembled circuit, camera firmware, battery and
  complete four-driver inventory.
- **Blocked by unavailable hardware:** fresh device/capture/electrical checks.

The refreshed host USB inventory is empty and `adb devices -l` lists no devices.
The user will reconnect equipment in the lab tomorrow. This supersedes any
assumption of a *currently* connected device, not the validity of earlier captured
evidence. The prior diagnostic JSONs remain in ignored `results/local/phase5-baseline`;
shareable identity fields are summarized in `evidence/inventory-refresh.json`.

## Parts register

| Part | Quantity supported by evidence | Identity / connection | Voltage and unresolved requirements |
|---|---|---|---|
| Arduino UNO Q | 1 photographed and previously enumerated | USB-C; standard UNO headers and Qwiic. Prior USB2341:0078 and device tree Arduino UnoQ | Official USB-C input5V/3A; GPIO/header logic3.3V, some MPU signals1.8V. Actual rail/load margin unmeasured. |
| Orbbec Astra Pro | 1 photographed/boxed and previously enumerated | Depth2bc5:0403, separate UVC RGB2bc5:0501; camera USB lead visible through hub | Exact camera connector and power-label rating need close inspection; negotiated500mA allocations were descriptors, not current measurements. |
| Adafruit PID1201 mini disc motor | 4 distinct packages visible | Two wires per motor; ERM product identification | Product rated2.5–3.8V, typical60mA at3V; stall/startup current and exact lot unmeasured. Never direct GPIO. |
| Adafruit PID2305 haptic controller | At least2 distinct packages visible | Product is DRV2605L breakout; fixed I²C0x5a | Product3–5V compatible. PCB revision, populated connector/solder state and total quantity unverified. Need4 drivers for4 independently driven motors. |
| Adafruit PID2717 mux | 1 package visible | TCA9548A I²C mux, default0x70, configurable0x70–77 | Supply, pull-up rail, jumpers and actual channel routing must be verified before wiring. |
| Push buttons | 2 visible | Four-leg tactile buttons | Part number, contact-pair orientation and ratings unknown; continuity test needed unpowered. |
| USB hub/cables | Visible in photos | Exact hub model/PD behavior not established | No approved camera-on-UNO host-power topology validated. |
| Protected battery/charger/regulator | None confirmed | No approved power assembly | Inventory and electrical design pending. Do not infer a missing item has been purchased. |
| Wrist BLE MCU | None confirmed for separate wristband | UNO Linux radio is not a verified wrist peripheral | Part selection remains unresolved; retain existing abstract/mock BLE interfaces. |

Repeated photographs do not establish additional quantities. The reported “three
haptic-related components” is consistent with two PID2305 driver packages plus
one PID2717 mux; the mux is not a third haptic driver. This interpretation is based
on visible labels, and must be confirmed by counting the actual boards in the lab.

## Revision and firmware fields requiring inspection

| Field | Known evidence | Missing evidence |
|---|---|---|
| UNO PCB revision/SKU | UNO Q visible; prior memory3,755,160kB | Underside/silkscreen revision, actual SKU/storage capacity |
| UNO Linux version | Prior Debian13.1/aarch64, kernel7.0.0-g122c2c22d838, Python3.13.5 | Fresh image/app/core version snapshot |
| UNO MCU firmware | No deployment performed | Installed sketch/core/Zephyr/RouterBridge versions and checksum |
| Astra USB revision descriptors | Prior depth bcdDevice0x0001; RGB0x2702 | Vendor-reported firmware and per-unit serial; descriptors are not firmware verification |
| Camera model/revision | Astra Pro box/product and USB identity | Label/silkscreen revision and exact connector/power rating |
| Drivers/mux | Product packages PID2305/PID2717 | Actual PCB chip markings, revision, solder/connector state |

## Historical status correction

The Phase4 records support245 tests,1170 reproduced comparisons,1560 calibration
candidate runs,30 recorded frames,29 supported motion estimates and3 duty refusals.
No calibration fallback or moving-camera guidance was enabled. That phase had no
actual board/camera validation. However, “not committed/pushed” is now historical:
commit `d9b1906` contains the Phase3–5 software/evidence and was pushed to main.
Later tests total269; later real measurements establish RGB and USB/Linux ACKs,
not real depth or physical haptics. See `ACCEPTANCE.md` and `SOFTWARE_HANDOFF.md`.

Specifications and official links: [COMPATIBILITY_MATRIX.md](COMPATIBILITY_MATRIX.md)
and [COMPATIBILITY.md](COMPATIBILITY.md). No hardware acceptance follows from photos.
