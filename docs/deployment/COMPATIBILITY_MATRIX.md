# VENTUNO Q / OAK-D S2 compatibility — Phase A

Checked 2026-11-03 using official documentation. **No EchoTouch hardware was inspected
or tested.** Confirmed means documented for this product, not measured integration.
Source inventory and retrieval failures: `deployment/research/sources.json`.

| Item | Official evidence | Status and integration gate |
|---|---|---|
| Processor | VENTUNO Q ABX00181: Qualcomm Dragonwing IQ8/QCS8275, octa-core Kryo Gen 6 up to 2.35 GHz; Adreno 623; Hexagon tensor accelerator up to 40 dense TOPS. STM32H5F5 Cortex-M33, 250 MHz, 4 MB flash/1.5 MB SRAM. | Product-specific confirmation [manual][manual], [datasheet][boardpdf]. Target Linux userspace is expected to be AArch64; record `uname -m`, OS architecture and ABI on the actual image before choosing wheels. The [exact IQ-8275 brief][iqbrief] lists four performance and four efficiency cores; exact core names, deployed ABI and HTP target still require inspection. TOPS is not EchoTouch throughput. |
| Operating systems | Manual documents Ubuntu Linux on MPU and Zephyr/Arduino Core on MCU. Product page says Debian support coming soon; newer PDF says Debian supported. | Ubuntu documented. Debian availability conflicts; do not select Debian without a downloadable product-specific image/support confirmation. Ubuntu release/kernel/image hash remain unverified. Desktop App Lab host OS support is not board OS support. [product][product] [boardpdf][boardpdf] |
| Memory/storage | 16 GB LPDDR5 (2×8 GB), 64 GB eMMC, M-key PCIe Gen4 x4 NVMe expansion. | Confirmed product specification, not free RAM/storage available to the application. Inspect memory reservations, filesystem, swap and usable capacity. [manual][manual] |
| Qualcomm SDK | QAIRT contains QNN/AI Engine Direct and SNPE with conversion, quantization and CPU/GPU/HTP runtimes. Public install guide offers direct download or Qualcomm Package Manager. | SDK availability confirmed generally. The checked guide uses version 2.43.0.260128; it is **not** asserted to be installed or the correct VENTUNO BSP match. Host toolchain documented as Ubuntu 22.04/Python 3.10; macOS Arm VM is expressly unsupported by that guide. Use a separate supported conversion host. Account/license requirements vary by route. [QAIRT][qairt] [install][install] |
| Supported inference routes | Arduino reports a VENTUNO Q ResNet-3D w8a8 QNNExecutionProvider power test. Edge Impulse has board-specific Ubuntu/NPU deployment instructions. | Evidence of vendor configurations, not arbitrary graph compatibility. Main ONNX Runtime QNN page describes Android/Windows and Windows prebuilt packages; `pip install onnxruntime-qnn` is **not** a verified Ubuntu solution. Pin product BSP/QNN libraries, HTP backend, operators and build provenance. CPU reference is a candidate, not installed here. [power][power] [EI][ei] [ORT][ort] |
| USB host | 2× USB-A USB3 SuperSpeed, up to 5 Gb/s each; USB-C host/device role switching and PD; USB-A up to 5 V/1.71 A (8.55 W) each. | OAK-D S2 USB is the candidate connection, not MIPI. Actual hub/root-controller topology, current delivery, negotiated speed and concurrent-port bandwidth must be checked; do not add advertised port rates. Reserve USB-C for negotiated board power or development according to role. [manual][manual] |
| OAK compute/depth | USB OAK-D S2 is RVC2/Myriad X; onboard stereo, alignment, image manipulation, inference and object tracking. 75 mm stereo baseline; model/mode-dependent depth range. | Confirmed capabilities, not accuracy/uncertainty validation. Use exact USB S2 model, not Pro/PoE/OAK4. IMU varies by manufacture period. Do not recompute stereo on the host. [OAK][oak] |
| OAK USB bandwidth | Product page advertises USB2/3 up to 10 Gb/s; older datasheet contains both Gen2/10 Gb/s and Gen1 descriptions. | Host Type-A bounds the proposed link to at most 5 Gb/s, with lower usable throughput. USB2 enumeration is a degraded case, not equivalent operation. Measure negotiated link, delivered frames and drops for selected streams. [OAK][oak] [camera PDF][oakpdf] |
| OAK power | Current product page gives workload components: base streaming 2.5–3 W, AI up to 1 W, stereo up to .5 W, encoder up to .5 W. December 2021 PDF recommends 5–5.25 V and lists 4/6/7.5 W min/typ/max power. Its 2 A entry is in absolute-maximum ratings. | Different documents/workloads; use up to 7.5 W as a provisional operating budget, verify exact unit/revision and startup/transients. 8.55 W port rating leaves limited headroom after cable loss. Never use 3.5–5.5 V absolute maximum as a normal supply range or assume 2 A is a guaranteed negotiated USB demand. [OAK][oak] [camera PDF][oakpdf] |
| DepthAI host compatibility | Luxonis documents Linux/Ubuntu/Debian installation, libusb/libudev/udev setup and Python/C++ APIs; v3 supports RVC2 and RVC4. | Plausible Linux integration, **VENTUNO Q not certified by this evidence**. Resolve exact Python/ABI/AArch64 wheel availability or supported source build and USB permissions. Pin v3 or v2 explicitly; APIs are not interchangeable. No DepthAI package installed into research environment. [v3][depthai] [install][daiinstall] [core][core] |
| Bluetooth hardware | Datasheet/product overview: NFA725B, Bluetooth 5.3. Wireless subsection of manual instead says 5.1. | Document conflict retained; neither version alone proves GATT interoperability. Do not infer MCU ArduinoBLE support from the Linux radio. [manual][manual] [boardpdf][boardpdf] |
| Bluetooth software | Arduino documents Ubuntu Bluetooth GUI and `bluetoothctl`. BlueZ exposes D-Bus GATT; Bleak Linux backend uses BlueZ/D-Bus. | Proposed VENTUNO Linux central/GATT client; wristband peripheral/server. Inspect controller LE support, BlueZ version, D-Bus permissions, bonding and actual notifications before selecting a pinned client. HAT UART pins shared with Bluetooth must not be repurposed while active. [manual][manual] [BlueZ][bluez] [Bleak][bleak] [power][power] |
| Board inputs | Manual/power page: USB-C PD 9–20 V up to 3 A; DC jack 7–24 V up to 5 A; terminal 7–24 V up to 10 A. Newer PDF table narrows DC jack to 12–24 V and lists USB-C 20 V. | Conflict: use a regulated 12 V/5 A bench supply through correct 5.5×2.1 mm jack, or documented negotiated 20 V PD, within exact adapter ratings. No 5 V-only board supply. Do not interpret terminal rating as application draw. Vendor recommends ≥60 W supply for heavy loads. Battery/regulator not selected. [manual][manual] [power][power] [boardpdf][boardpdf] |
| Cooling | Board includes active heatsink/fan; datasheet requires active cooling at sustained full performance. Vendor power figures depend on workload. | Keep fan/air path; record temperatures, throttling and fan failure with enclosure. Neither SoC shutdown limits nor camera chip temperature are acceptable skin-side limits. No EchoTouch thermal measurement. [power][power] [boardpdf][boardpdf] |
| Mechanical/body use | Board 160×100 mm, height 25.8 mm **excluding heatsink/fan**; standoffs required. Datasheet p.53 specifies ≥20 cm device-to-user separation during operation. | **Chest mounting is blocked** pending manufacturer clarification/integration assessment of the separation requirement. A concept drawing cannot override this. Full assembly height, camera dimensions/units, mass, cable and optical keepouts require CAD plus actual-part checks. [boardpdf][boardpdf] |

The PDF also differs from the web manual on ISP naming (690/692); no camera design
depends on choosing one. The direct USB OAK link does not use the board's CSI ISP.
The IQ-8275 brief lists V66/V73 **audio DSPs**; those labels are not an HTP
revision or evidence contradicting the power page's HTP V75 benchmark. Query the
actual SDK/device instead of selecting an acceleration target from audio-DSP names.

## Phase A decision

Proceed with an **isolated bench integration plan and software transport mock**.
Do not alter the working research pipeline, install acceleration packages into its
lock, buy a finalized battery, or release a chest enclosure. Product documentation
supports investigating this combination; end-to-end compatibility is still unproven.
Phase B documents validation gates rather than treating the strategy as validated.

[manual]: https://docs.arduino.cc/tutorials/ventuno-q/user-manual/
[product]: https://docs.arduino.cc/hardware/ventuno-q/
[boardpdf]: https://docs.arduino.cc/resources/datasheets/ABX00181-datasheet.pdf
[power]: https://docs.arduino.cc/tutorials/ventuno-q/power-specifications/
[oak]: https://docs.luxonis.com/hardware/products/OAK-D%20S2
[oakpdf]: https://github.com/luxonis/depthai-hardware/raw/refs/heads/master/DM9098_OAK-D-S2/Datasheet/OAK-D-S2_Datasheet.pdf
[qairt]: https://docs.qualcomm.com/doc/80-80022-15B/topic/qairt.html?product=895724676033554725&facet=AI+Developer+Workflow&latest=true
[install]: https://docs.qualcomm.com/doc/80-80022-15B/topic/qairt-install.html?product=895724676033554725&facet=AI%20Developer%20Workflow&version=2.0-rc3
[ort]: https://onnxruntime.ai/docs/execution-providers/QNN-ExecutionProvider.html
[ei]: https://docs.edgeimpulse.com/hardware/boards/arduino-ventuno-q
[depthai]: https://docs.luxonis.com/software-v3/depthai/
[daiinstall]: https://docs.luxonis.com/software/depthai/manual-install/
[core]: https://github.com/luxonis/depthai-core
[bluez]: https://bluez.readthedocs.io/en/latest/gatt-api/
[bleak]: https://bleak.readthedocs.io/en/latest/backends/linux.html

[iqbrief]: https://docs.qualcomm.com/doc/87-83839-1/87-83839-1_REV_C_Qualcomm_Dragonwing_IQ8_Series_Platform_Product_Brief.pdf
