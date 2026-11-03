"""Astra Pro probe, RGB/depth preview and raw recording. No synthetic fallback."""

import argparse
import ctypes.util
import json
import platform
import time
from pathlib import Path

from echotouch.sensors.orbbec import UVC, AstraPro, NativeRGB, OpenNIDepth
from echotouch.sensors.recording import ObservationRecorder


def source(args):
    rgb = None
    depth = None
    if args.rgb_helper:
        rgb = NativeRGB(args.rgb_helper, args.duration + 5)
    elif args.uvc_device:
        rgb = UVC(args.uvc_device)
    if args.openni_bridge:
        depth = OpenNIDepth(args.openni_bridge, args.depth_uri)
    if args.require_depth and depth is None:
        raise RuntimeError(
            "Real depth required: supply a built matching OpenNI bridge; no depth "
            "will be fabricated"
        )
    return AstraPro(rgb, depth)


def arguments(parser):
    parser.add_argument("--backend", choices=["orbbec"], default="orbbec")
    parser.add_argument("--rgb-helper", type=Path)
    parser.add_argument("--uvc-device")
    parser.add_argument("--openni-bridge", type=Path)
    parser.add_argument("--depth-uri", default="")
    parser.add_argument("--require-depth", action="store_true")
    parser.add_argument("--duration", type=float, default=60)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--port", type=int, default=8765)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    arguments(parser)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--probe", action="store_true")
    action.add_argument("--preview", action="store_true")
    action.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if not 0 < args.duration <= 3600:
        parser.error("duration must be 0..3600 seconds")
    if args.probe and not any((args.rgb_helper, args.uvc_device, args.openni_bridge)):
        print(
            json.dumps(
                {
                    "backend": "exact Astra Pro (2bc5:0403 depth, 2bc5:0501 RGB)",
                    "host": platform.platform(),
                    "OpenNI2_library": ctypes.util.find_library("OpenNI2"),
                    "capture_tested": False,
                    "message": (
                        "Select explicit RGB helper/UVC and/or OpenNI bridge to "
                        "test streams. Enumeration is not capture."
                    ),
                },
                indent=2,
            )
        )
        return
    if args.preview:
        from echotouch.run import run

        if args.output is None:
            parser.error("--preview requires a new --output directory")
        run(args, detector_enabled=False)
        return
    camera = source(args)
    recorder = None
    try:
        camera.start()
        if args.record:
            if args.output is None:
                parser.error("--record requires a new --output directory")
            recorder = ObservationRecorder(
                args.output, {"sensor": "Astra Pro", "registration": "unverified"}
            )
        deadline = time.monotonic() + args.duration
        count = 0
        last = None
        while count == 0 or (not args.probe and time.monotonic() < deadline):
            last = camera.read()
            count += 1
            if recorder:
                recorder.append(last)
        print(
            json.dumps(
                {
                    "frames": count,
                    "status": last.status,
                    "pairing": last.pairing,
                    "rgb_shape": last.rgb.image.shape if last.rgb else None,
                    "depth_shape": last.depth.image.shape if last.depth else None,
                    "depth_units_m": last.depth.units_m if last.depth else None,
                    "alignment": "not verified",
                    "physical_output": False,
                },
                indent=2,
            )
        )
    finally:
        camera.close()


if __name__ == "__main__":
    main()
