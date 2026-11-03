# Target platform and deployment plan

Checked 2026-11-03. Vendor-documented capability is distinct from EchoTouch execution.
The existing [compatibility matrix](../deployment/COMPATIBILITY_MATRIX.md) retains
web/PDF conflicts. [SOURCES.json](SOURCES.json) records official pages reread in this phase.

| Topic | Confirmed documentation | Unverified target gate |
|---|---|---|
| Compute | [VENTUNO Q ABX00181 PDF](https://docs.arduino.cc/resources/datasheets/ABX00181-datasheet.pdf): IQ8/QCS8275, octa-core Arm CPU, Adreno 623, Hexagon NPU up to 40 dense TOPS | Actual image, ABI, available CPU affinity/frequencies, NPU backend and operators |
| OS | Ubuntu Linux documented; newer PDF lists Debian while earlier web documentation differed | Exact downloadable image/version/hash, kernel, Python ABI |
| Memory | 16 GB LPDDR5, 64 GB eMMC, M.2 expansion | Usable RAM/storage, reservations, runtime peak RSS and long-duration growth |
| Runtime | Vendor capabilities permit investigating CPU/QNN deployment | EchoTouch model conversion, QNN/QAIRT version tied to BSP, unsupported operators; no arbitrary ONNX→NPU assumption |
| USB | Two Type-A USB3 hosts, 5 V/1.71 A each; host-link speed ≤5 Gb/s in existing manual | Actual USB3 enumeration, root hub, cable loss, camera startup/transients and dropped frames |
| Bluetooth | NFA725B; overview says BT5.3, older subsection says 5.1 | Linux/BlueZ, D-Bus permissions, secure bonding, GATT/ACK interoperability |
| Board power | New PDF: jack 12–24 V, terminal 7–24 V, USB-C 20 V PD; vendor heavy-load supply recommendation ≥60 W | Actual system consumption, battery/regulator/protection; connector table conflicts do not authorize a 5 V board supply |
| Cooling | Active heatsink/fan, sustained operation requires cooling | Full fan height/clearances, enclosure airflow, throttling, fan failure, user-contact temperatures |
| Separation | Actual PDF pp.53/57/59/61 retains ≥20 cm user/radiator separation language | Upper-cane swept geometry and application-specific compliance assessment; deployment blocked |

The prior QAIRT/QNN installation research remains documented, not installed or newly
certified here. A macOS Arm development laptop is not the supported conversion host
identified in the previous Qualcomm guide. Freeze an approved Ubuntu conversion
container and target SDK/BSP only after target inspection. Do not install a generic
Windows/Android QNN wheel and claim Ubuntu compatibility.

## Computation partition

- **OAK-D S2 RVC2:** stereo, selected filters, synchronized RGB/depth alignment;
  optionally image resizing. Do not recompute stereo on the host. Do not run a second
  detector on the camera when using the CPU reference. On-camera NN export needs
  separately validated conversion, preprocessing and detection/hazard equivalence.
- **VENTUNO CPU candidate:** acquisition validation, tracking/scene, ego-motion,
  heuristic risk and scheduler, one-pending BLE host. CPU ONNX is the reference route;
  no target execution has occurred.
- **Qualcomm acceleration:** deferred conversion/partition experiment after exact
  backend/SDK/graph support is confirmed. No automatic provider replacement.
- **Wrist MCU:** BLE peripheral, sequence/freshness checks, local timer, buttons,
  status/battery, driver bus and motor patterns. MCU model remains a missing decision.
  UNO Q keeps its existing development role; it is not silently repurposed.

## Camera adapter preparation

[Official RVC2/RVC4 alignment example](https://docs.luxonis.com/software-v3/depthai/examples/image_align/depth_align)
supports the v3 Camera/StereoDepth/Sync pipeline. The implementation rejects a platform
other than RVC2 and requires the exact provisioned device identifier plus physical
model verification. USB identity alone does not prove the S2 SKU.

An **isolated macOS SDK 3.11.0 probe** verified callable signatures, constructor
overloads and device timestamp/sequence roundtrips. It also found that a host-only
pipeline cannot create StereoDepth without a device. This expected failure is
recorded in [probe evidence](evidence/depthai_3_11_0_probe.json). No claim of camera
node construction, USB streaming, target wheel compatibility or actual synchronization
is made. Research `uv.lock` was not changed by the isolated probe.

Physical packets must contain valid aligned frame transformations, with output
intrinsics matching the independently approved CameraModel. Calibration EEPROM JSON
is retrieved, but resized/undistorted output intrinsics use frame transformation
metadata; neither substitutes for a calibration/registration bench check. Host age
uses DepthAI's `dai.Clock` mapping, device timestamps use their own monotonic epoch.
Do not compare these clocks to Unix wall time or use device time as host capture time.
A nonblocking queue is polled for at most 100 ms per read; call `read` with a clock
callable to validate age after that bounded wait. Failure closes the device; a new
session/runtime is required after reconnect before actuation.

## Dependencies and diagnostics

The research/perception environment is the existing frozen uv lock. Native tests
also require C++17 (`c++`; Apple clang17 used locally). Hardware candidates are in
`deployment/requirements-phase4-hardware.txt`; that file is **not a target lock**.
DepthAI is deliberately isolated from the research environment. The current research
environment has neither DepthAI nor Bleak; see [diagnostics](evidence/laptop_diagnostics.json).
Bleak async methods follow the [official client API](https://bleak.readthedocs.io/en/latest/api/client.html),
and fake-client tests cover connect/service/security/write/notification boundaries.
OS-specific secure-bond verification remains an implementation gate.

Before target enablement record board model/serial (appropriately redacted), OS image
hash, `uname`, Python/ABI, libusb/udev/BlueZ versions, SDK/library hashes and model hash.
Perform USB3 power/load and calibration checks; then run the same deterministic
protocol suite, benchmark distributions and multi-hour memory/thermal soak. A matching
architecture or successful package import alone is insufficient.
