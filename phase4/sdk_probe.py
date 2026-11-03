"""No-device DepthAI ABI/API probe; run in an isolated pinned SDK environment."""

import argparse
import json
from datetime import timedelta


def probe():
    import depthai as dai

    methods = {
        "Pipeline(defaultDevice)": dai.Pipeline.__init__,
        "createOutputQueue": dai.Node.Output.createOutputQueue,
        "Camera.build": dai.node.Camera.build,
        "Camera.requestOutput": dai.node.Camera.requestOutput,
        "Device.getPlatform": dai.Device.getPlatform,
        "getAllAvailableDevices": dai.Device.getAllAvailableDevices,
        "readCalibration": dai.Device.readCalibration,
        "eepromToJson": dai.CalibrationHandler.eepromToJson,
        "ImgFrame.getTimestamp": dai.ImgFrame.getTimestamp,
        "ImgFrame.getTimestampDevice": dai.ImgFrame.getTimestampDevice,
        "ImgFrame.getTransformation": dai.ImgFrame.getTransformation,
        "ImgTransformation.getIntrinsicMatrix": dai.ImgTransformation.getIntrinsicMatrix,
        "ImgTransformation.isAlignedTo": dai.ImgTransformation.isAlignedTo,
        "Pipeline.stop": dai.Pipeline.stop,
    }
    p = dai.Pipeline(False)  # explicitly creates NO implicit device
    try:
        p.create(dai.node.StereoDepth)
        graph_status = "constructed without device; not started"
    except RuntimeError as exc:
        graph_status = f"device-free construction blocked by SDK: {exc}"
    frame = dai.ImgFrame()
    frame.setTimestampDevice(timedelta(seconds=1.25))
    frame.setSequenceNum(8)
    assert frame.getTimestampDevice().total_seconds() == 1.25
    assert frame.getSequenceNum() == 8
    return {
        "sdk": dai.__version__,
        "hardware_access": False,
        "pipeline_started": False,
        "checks": ["device-clock timestamp and sequence roundtrip", "API signature presence"],
        "graph_status": graph_status,
        "signatures": {k: v.__doc__ for k, v in methods.items()},
        "limits": "no actual camera/node build, USB, registration, clock sync or target ABI test",
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", required=True)
    a = p.parse_args()
    result = probe()
    with open(a.output, "x") as stream:
        json.dump(result, stream, indent=2)
    print(json.dumps({k: v for k, v in result.items() if k != "signatures"}, indent=2))
