# Paper compatibility screen — no substitution or purchase

| Device | Manufacturer evidence | Integration implication | VENTUNO Q acceptance |
|---|---|---|---|
| Actual Astra Pro0403 | [OpenNI SDK supported list](https://github.com/orbbec/OpenNI_SDK), [2.3.0.86 download](https://www.orbbec.com/developers/openni-sdk/) | Legacy OpenNI, actual ARM64 open timeout; current [SDKv1 list](https://github.com/orbbec/OrbbecSDK) distinguishes Pro Plus. Modern v2 is not a demonstrated fix. | FAIL current profile; calibration BLOCKED |
| Gemini2 | [Product](https://www.orbbec.com/products/stereo-vision-camera/gemini-2/), [SDKv2](https://github.com/orbbec/OrbbecSDK_v2) | Vendor nominal0.15–10m, USB3 TypeC, average<2.5W,90×25×30mm98g. v2 supports ARM64 on named platforms; generic support is not Qualcomm validation. | NOT TESTED |
| OAK-D S2 | [Hardware](https://docs.luxonis.com/hardware/products/OAK-D%20S2), [Python bindings](https://github.com/luxonis/depthai-python) | RVC2 onboard depth; vendor ideal~0.8–12m, near limit depends on mode. Base2.5–3W plus enabled workloads. Different adapter/units/calibration and optical clearance. | NOT TESTED |
| D435i | [Product](https://realsenseai.com/products/depth-camera-d435i), [librealsense](https://github.com/realsenseai/librealsense) | Vendor ideal0.3–3m, global depth/rolling RGB. Exact ARM64/QCOM kernel/backend, USB/power and fit remain unverified. | NOT TESTED |

Manufacturer ranges/power are specifications, not EchoTouch measurements. Each candidate
needs pinned ARM64 runtime/model, actual capture, metric units/invalid encoding,
independent alignment/range/timing, failure recovery, latency, power/thermal and cane
fit testing. None is authorized as a replacement. Official upstream
[OpenNI transport source](https://github.com/OpenNI/OpenNI2/blob/master/Source/Drivers/PS1080/Sensor/XnDeviceSensorIO.cpp)
allows a missing bulk-control endpoint to fall back; this is not proof that the opaque
Orbbec binary implements the identical path. Vendor source could not be verified.
