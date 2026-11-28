"""Astra probe/preview/record/diagnose; RGB is never silently promoted to RGB-D."""

import argparse
import ctypes.util
import json
import platform
import time
from dataclasses import asdict
from pathlib import Path

from echotouch.sensors.orbbec import AstraPro, NativeRGB, OpenNIDepth
from echotouch.sensors.recording import ObservationRecorder
from echotouch.sensors.stream import RGBStream
from echotouch.sensors.uvc import UVC, UVCConfig


def settings(args):
    interval = getattr(args, "diagnostic_interval", 1)
    if not 0.1 <= interval <= 60:
        raise ValueError("diagnostic interval must be .1..60 seconds")
    profile = {}
    if getattr(args, "camera_config", None):
        profile = json.loads(args.camera_config.read_text())
        if profile.pop("schema", None) != 1 or set(profile) - {"capture", "stream", "recording"}:
            raise ValueError("camera config requires schema1 capture/stream/recording")
    capture = dict(profile.get("capture", {}))
    for option, key in (
        ("uvc_device", "device"),
        ("width", "width"),
        ("height", "height"),
        ("fps", "fps"),
        ("capture_backend", "backend"),
        ("read_timeout", "read_timeout_s"),
        ("open_timeout", "open_timeout_s"),
    ):
        value = getattr(args, option, None)
        if value is not None:
            capture[key] = value
    stream = dict(profile.get("stream", {}))
    for option, key in (
        ("queue_capacity", "capacity"),
        ("max_age", "max_age_s"),
        ("reconnect_attempts", "reconnect_attempts"),
        ("backoff", "backoff_s"),
    ):
        value = getattr(args, option, None)
        if value is not None:
            stream[key] = value
    duration = getattr(args, "duration", None)
    args.duration = duration if duration is not None else stream.pop("duration_s", 60)
    if not 0 < args.duration <= 3600:
        raise ValueError("duration must be 0..3600 seconds")
    stream["duration_s"] = args.duration
    recording = dict(profile.get("recording", {}))
    for option, key in (
        ("record_compression", "compression"),
        ("record_max_frames", "max_frames"),
        ("record_max_bytes", "max_bytes"),
    ):
        value = getattr(args, option, None)
        if value is not None:
            recording[key] = value
    return UVCConfig(**capture), stream, recording


def source(args):
    config, stream, _ = settings(args)
    rgb = depth = None
    uvc = bool(getattr(args, "uvc_device", None) or getattr(args, "camera_config", None))
    if getattr(args, "rgb_helper", None):
        if uvc:
            raise ValueError("choose the native RGB helper or Linux UVC, not both")
        rgb = NativeRGB(args.rgb_helper, args.duration + 5)
    elif uvc:
        rgb = UVC(config=config)
    if getattr(args, "openni_bridge", None):
        depth = OpenNIDepth(args.openni_bridge, getattr(args, "depth_uri", ""))
    if getattr(args, "require_depth", False) and depth is None:
        raise RuntimeError(
            "Real depth required: supply a matching OpenNI bridge; no fabricated depth"
        )
    if uvc and depth is None:
        managed = RGBStream(lambda: UVC(config=config), **stream)
        managed.requested_config = asdict(config)
        return managed
    return AstraPro(rgb, depth)


def arguments(parser):
    parser.add_argument("--backend", choices=["orbbec"], default="orbbec")
    parser.add_argument("--camera-config", type=Path)
    parser.add_argument("--rgb-helper", type=Path)
    parser.add_argument("--uvc-device")
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    parser.add_argument("--fps", type=float)
    parser.add_argument("--capture-backend", choices=["v4l2", "any"])
    parser.add_argument("--open-timeout", type=float)
    parser.add_argument("--read-timeout", type=float)
    parser.add_argument("--queue-capacity", type=int)
    parser.add_argument("--max-age", type=float)
    parser.add_argument("--reconnect-attempts", type=int)
    parser.add_argument("--backoff", type=float)
    parser.add_argument("--record-compression", choices=["compressed", "none"])
    parser.add_argument("--record-max-frames", type=int)
    parser.add_argument("--record-max-bytes", type=int)
    parser.add_argument("--diagnostic-interval", type=float, default=1)
    parser.add_argument("--no-dashboard", action="store_true")
    parser.add_argument("--openni-bridge", type=Path)
    parser.add_argument("--depth-uri", default="")
    parser.add_argument("--require-depth", action="store_true")
    parser.add_argument("--duration", type=float)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--port", type=int, default=8765)


def diagnostic_run(args):
    config, _, recording_config = settings(args)
    if not 0.1 <= args.diagnostic_interval <= 60:
        raise ValueError("diagnostic interval must be .1..60s")
    camera = source(args)
    managed = isinstance(camera, RGBStream)
    recorder = log = None
    if args.output:
        args.output.mkdir(parents=True, exist_ok=False)
        log = (args.output / "diagnostics.jsonl").open("x")
    elif not args.probe:
        raise ValueError("record/diagnose requires a new --output directory")
    count, last, error = 0, None, None
    start = time.monotonic()
    next_report = start
    try:
        if args.record:
            recorder = ObservationRecorder(
                args.output / "recording",
                {
                    "sensor": "Astra Pro",
                    "input_kind": "live_rgb" if managed else "live",
                    "depth_available": False if managed else "unverified",
                    "requested": asdict(config),
                    "privacy": "explicit opt-in, private images, no independent event labels",
                },
                **recording_config,
            )
        camera.start()
        while time.monotonic() - start < args.duration:
            try:
                last = camera.read()[0] if managed else camera.read()
                count += 1
                if recorder:
                    recorder.append(last)
            except TimeoutError:
                pass
            except StopIteration:
                break
            now = time.monotonic()
            if managed and now >= next_report:
                row = camera.snapshot()
                if recorder:
                    row["recording"] = recorder.status()
                if log:
                    log.write(json.dumps(row, allow_nan=False) + "\n")
                    log.flush()
                next_report = now + args.diagnostic_interval
            if args.probe and count:
                break
    except KeyboardInterrupt:
        error = "cancelled_by_user"
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
    finally:
        camera.close()
        if log:
            log.close()
    report = camera.snapshot() if managed else {}
    report.update(
        frames=count,
        status=last.status if last else "unavailable",
        capture_tested=bool(count),
        requested=asdict(config),
        error=error,
        physical_output=False,
        depth_available=False if managed else bool(last and last.depth),
        rgb_shape=list(last.rgb.image.shape) if last and last.rgb else None,
        recording=recorder.status() if recorder else None,
        elapsed_s=time.monotonic() - start,
    )
    report["success"] = (
        count > 0 and error is None and report.get("terminal_state") != "UNAVAILABLE"
    )
    if args.output:
        (args.output / "summary.json").write_text(
            json.dumps(report, indent=2, allow_nan=False) + "\n"
        )
    print(json.dumps(report, indent=2, allow_nan=False))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    arguments(parser)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--probe", action="store_true")
    action.add_argument("--preview", action="store_true")
    action.add_argument("--record", action="store_true")
    action.add_argument("--diagnose", action="store_true")
    args = parser.parse_args()
    try:
        settings(args)
    except (ValueError, TypeError) as exc:
        parser.error(str(exc))
    if args.probe and not any(
        (args.rgb_helper, args.uvc_device, args.camera_config, args.openni_bridge)
    ):
        print(
            json.dumps(
                {
                    "backend": "exact Astra Pro (2bc5:0403 depth, 2bc5:0501 RGB)",
                    "host": platform.platform(),
                    "OpenNI2_library": ctypes.util.find_library("OpenNI2"),
                    "capture_tested": False,
                    "message": "Select explicit streams; enumeration is not capture.",
                },
                indent=2,
            )
        )
        return
    if args.preview:
        from echotouch.run import run

        if args.output is None:
            parser.error("--preview requires a new --output directory")
        report = run(args, detector_enabled=False)
        if report["errors"]:
            raise SystemExit(2)
        return
    if not diagnostic_run(args)["success"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
