# Exact-device compatibility and inventory

Reviewed 2026-11-03. Manufacturer capability, USB enumeration, software test and
physical validation are separate evidence levels.

| Item | Evidence | Status / limitation |
|---|---|---|
| Board | Photos: Arduino UNO Q; ADB `/proc/device-tree/model`: Arduino UnoQ | Verified actual board. Earlier VENTUNO/OAK documentation remains historical. |
| Linux | Actual Debian13/trixie13.1, aarch64, Python3.13.5, four CPUs; MemTotal3,755,160kB | Verified snapshot; no accelerated inference benchmark. |
| Architecture | Official UNO manual: QRB2210 quad Cortex-A53 2GHz Linux + STM32U585 MCU; 2/4GB RAM,16/32GB eMMC variants | Official specifications; actual observed RAM corresponds to4GB class; storage variant not independently established here. |
| USB board | VID2341/PID0078,480Mbps descriptor; ADB real command ACKs | Actual USB transport verified. Descriptor power is not measured power headroom. |
| Camera | Photos/product label Astra Pro 3D; USB depth2bc5:0403, RGB2bc5:0501 | Verified product pair. Unique-unit calibration binding not implemented. |
| RGB | Astra Pro HD Camera UVC; native AVFoundation79 frames1280×720/3s | Actual capture; later integrated live EOF and FFmpeg lock failure preserved. |
| Depth | Vendor OpenNI SDK explicitly supports Astra Pro on Windows/Linux/Android | Mac legacy runtime missing; actual stream and ARM64 UNO ABI blocked/unverified. |
| Modern Orbbec SDK | v2 explicitly excludes legacy OpenNI devices | Do not substitute Astra2/macOS support as proof for this Astra Pro. |
| Physical interfaces | Actual `/dev/i2c-*`,`/dev/gpiochip*`,`/dev/video*` nodes | Enumeration only; no bus scan/actuation or assertion that Linux nodes map to MCU headers. |
| Radio | Official UNO manual lists Linux radio and RouterBridge architecture | MCU BLE and wrist peripheral implementation unverified. Phase5 uses USB. |
| Motors | Four separate PID1201 Adafruit disc-motor packages photographed | Inventory evidence, not tested operation. Nominal rated2.5–3.8V; typical60mA at3V. No directGPIO drive. |
| Drivers | At least two distinct PID2305 packages photographed | Four channels require four drivers; quantity not confirmed by repeated images. |
| Mux | One TCA9548A PID2717 package photographed | Address0x70 default, configurable0x70–77. DRV2605L fixed0x5a separated by muxchannels. |
| Controls | Two4-leg buttons visible | Contact pairs, pin assignment, debounce and pause behavior not physically tested. |
| Power | USB-powered board; no protected cell/regulator inventory established | Current, voltage sag, motor stall and charger/protection design pending. |
| Thermal | UNO snapshot39.5–44.5°C across reported zones | No thermal/power/endurance characterization. |

## Integration strategy

Keep camera and AI on the supported acquisition host initially. Stream explicit
RGB and depth into the same spatial runtime; use UNO Q Linux USB/ADB only for
virtual acknowledged patterns. Then qualify the vendor Linux depth runtime before
moving camera or inference onto the UNO. Avoid double object inference on both
hosts. The actual Astra is not the OAK-D; no onboard neural inference is assumed.

The future Linux→MCU link is the documented RouterBridge architecture. The MCU
must own motor timing, pause and independent output timeout. UNO Q header signals
are3.3V: D20/SDA=PB11, D21/SCL=PB10 on MCU Wire. Qwiic Wire1 uses PD13/PD12 and
is a separate bus. These are documentation findings, not an instruction to connect
unverified power rails. MPU pins can be1.8V. No Linux I²C scan was performed.

A compact future haptic assembly needs four independently addressed motor drivers
behind TCA channels, appropriate pull-ups, protected power/regulation and physical
pause. Never connect a motor to a GPIO or infer supply adequacy from USB descriptors.
The hardware phase must first present and verify the exact circuit and then test
one driver/motor. Physical mode remains disabled in software.

## Mechanical and radio gates

The exact UNO Q datasheet includes a≥20cm user separation requirement. Treat this
as a design blocker for a mount that violates it; a cane location does not waive
it. No CAD fit check or validated enclosure exists. Measure actual camera/board,
connector and cable envelopes, mass, optical clearance, cane swing loads, attachment
slip, strain relief, serviceability, ventilation and weather protection. Package
specifications for the small parts alone cannot validate the enclosure or power.
Do not modify JCTL/USB-host wiring from generic board assumptions: official host
mode has1.8V control requirements and specific power arrangements.

## Official/primary references

- [UNO Q user manual](https://docs.arduino.cc/tutorials/uno-q/user-manual/)
- [UNO Q ADB workflow](https://docs.arduino.cc/tutorials/uno-q/adb/)
- [UNO Q full pinout](https://docs.arduino.cc/resources/pinouts/ABX00162-full-pinout.pdf)
- [UNO Q exact datasheet and radio separation](https://docs.arduino.cc/resources/datasheets/ABX00162-datasheet.pdf)
- [UNO Q host mode](https://docs.arduino.cc/tutorials/uno-q/host-mode/)
- [Orbbec OpenNI SDK](https://www.orbbec.com/developers/openni-sdk/)
- [Vendor OpenNI source and Astra Pro support](https://github.com/orbbec/OpenNI_SDK/)
- [Modern Orbbec SDK legacy exclusion](https://github.com/orbbec/OrbbecSDK)
- [OpenCV Astra Pro UVC/OpenNI distinction](https://opencv.org/working-with-orbbec-astra-3d-cameras-using-opencv/)
- [Adafruit PID1201](https://www.adafruit.com/product/1201)
- [Adafruit PID2305](https://www.adafruit.com/product/2305)
- [Adafruit PID2717](https://www.adafruit.com/product/2717)

Vendor SDK ZIPs remain ignored, not redistributed or relicensed. Download metadata:
Linux2.3.0.86-beta6 SHA256
`ca0ae28698e04185939a735695ed91313de1d1490edd84f2b3fa9bc14726f0b4`;
Google platform-tools Darwin SHA256
`ee39ad5967e95c2a07f04dbcbde96b1a0c916ba376096db5d2f498b7727a5d1d`.
Source URLs and these hashes are reproducibility identifiers, not SDK ABI validation.
