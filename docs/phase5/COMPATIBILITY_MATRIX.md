# Phase 5A compatibility matrix

Reviewed2026-11-03. Manufacturer support, local runtime execution and physical
validation are separate. Current device access is unavailable until lab reconnection.

| Path | Confirmed support/evidence | Remaining gate | Decision |
|---|---|---|---|
| Astra Pro RGB→Mac | Actual UVC enumeration2bc5:0501;79-frame native capture and one adapter frame | Configuration-lock failures and later helper EOF; sustained retry needed | Use exact-name AVFoundation helper; never choose another camera implicitly. |
| Astra Pro depth→Mac | Actual depth enumeration2bc5:0403 | No usable legacy depth runtime or actual depth frame verified | Webcam RGB is insufficient. Investigate exact legacy SDK/host ABI; do not fabricate depth. |
| Astra Pro→legacy OpenNI | Vendor explicitly lists Astra Pro and Windows/Linux/Android | Downloaded SDK ABI/plugins, native link and stream on actual host | Existing OpenNI bridge is the intended depth interface, not DepthAI. |
| Astra Pro→modern Orbbec SDK | Legacy exclusion already documented in prior official review | No exact-product support established by modern macOS SDK | Do not infer support from Astra2 or other products. |
| Mac AI/spatial replay | Real TUM RGB-D/YOLOX CPU pipeline30 frames,198 detections, no errors | Recorded TUM geometry is not Astra geometry; no real hazard labels | Preserve current pipeline and calibration gates. |
| UNO Linux development | Official App Lab and Debian workflow; prior actual ADB/Python service | Fresh device absent; runtime/image/storage versions pending | Start read-only over USB; no Linux image replacement. |
| UNO MCU development | Official Arduino IDE2+ UNO Q Zephyr Core or App Lab sketch | Core install/version, compile and upload not yet verified | Compile/test without motors before approved flashing. |
| Linux↔MCU | Official RouterBridge, `Bridge.provide_safe` callbacks | No EchoTouch MCU bridge flashed or measured | Keep current diagnostic USB service virtual-only. |
| Host↔UNO USB | Prior100 real ADB duplex service ACKs, median1.1543ms | Device not connected now; not motor or serial-port evidence | Revalidate exact identity/session in lab. |
| Camera→UNO USB host | Official powered-host arrangements exist | Camera placement, host role, SDK ABI and power margin untested | No physical cable/power reassignment until exact topology is verified. |
| DRV2605L/TCA channels | Known fixed0x5a drivers separated behind mux0x70 | Board quantity, wiring, pull-ups, supply and current not tested | Begin one-driver/one-motor bench only after circuit review. |
| Separate wireless wrist | Existing simulated BLEv2 and portable controller logic | Actual wrist MCU/security/firmware/power missing | Preserve interface; do not equate UNO Linux Bluetooth with wrist validation. |
| VENTUNO/OAK future deployment | Historical profiles/adapters retained | Those exact devices not available in current inventory | Retain modular sources/runtimes; no claim of deployment equivalence. |

## Official development workflow

The [UNO Q user manual](https://docs.arduino.cc/tutorials/uno-q/user-manual/)
confirms App Lab for Linux/Python plus sketches, and Arduino IDE2+ for the MCU
only, using the UNO Q Zephyr Core. App Lab is not evidence that a particular AI
runtime/accelerator or camera SDK works. The manual identifies QRB2210 Linux and
STM32U585 MCU; it does not make them interchangeable execution targets.

The [official ADB workflow](https://docs.arduino.cc/tutorials/uno-q/adb/) is the
basis for prior device diagnostics. Our tested duplex command is `adb -s SELECTOR
shell -T python3 -u SERVICE`; the previous exec-out attempt failed and is retained.
No arbitrary USB modem port is treated as the command transport.

The [vendor OpenNI support register](https://github.com/orbbec/OpenNI_SDK/)
explicitly includes Astra Pro and Windows/Linux/Android. This supports investigation
of the legacy interface, not a modern Apple Silicon/macOS depth compatibility claim.
The [OpenCV Astra article](https://opencv.org/working-with-orbbec-astra-3d-cameras-using-opencv/)
distinguishes Astra Pro UVC color from OpenNI depth. Equal-sized frames do not prove
spatial or exposure registration.

Use the [exact UNO Q pinout](https://docs.arduino.cc/resources/pinouts/ABX00162-full-pinout.pdf)
and [datasheet](https://docs.arduino.cc/resources/datasheets/ABX00162-datasheet.pdf)
for electrical and radio constraints. Prior review found≥20cm user separation;
mechanical placement must meet it. No VENTUNO-specific fact is substituted.
