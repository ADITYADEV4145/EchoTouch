"""Complete software entrypoint: offline/live → A/B/C → explicit virtual output/UNO.

Physical mode is unavailable until electrical, MCU and independent watchdog tests
are completed. It cannot silently fall back to virtual actuation.
"""

import argparse
import csv
import json
import resource
import sys
import threading
import time
from collections import defaultdict, deque
from contextlib import ExitStack
from dataclasses import asdict
from pathlib import Path

import numpy as np

from echotouch.camera import arguments, settings, source
from echotouch.evidence import freeze_package
from echotouch.live import (
    Dashboard,
    LatestObservations,
    LivePipeline,
    json_default,
)
from echotouch.research.intelligence import Policy
from echotouch.sensors.orbbec import Observation, Registration, Sample
from echotouch.sensors.recording import replay
from echotouch.sensors.stream import RGBStream, process_usage
from echotouch.tactile import Preferences
from echotouch.uno import AdbJSONTransport, UnoClient
from echotouch.vision.backend import IsolatedDetector, ModelConfig, ReplayDetector
from echotouch.vision.recording import PNGRecording
from echotouch.vision.telemetry import thermal_snapshot

MODEL_SHA = "c789161ed43c8269fcd4e67c67eeeb4e80c622da2eb296a20bc6007bd18a0b7d"


def _run(args, detector_enabled=True):
    if getattr(args, "runtime_config", None):
        from echotouch.runtime.coordinator import run_config

        return run_config(args)
    with ExitStack() as resources:
        _, _, recording_options = settings(args)
        if getattr(args, "mode", "live-virtual") == "live-physical":
            raise RuntimeError(
                "Physical mode disabled: verified wiring, one-motor tests, MCU output "
                "and independent watchdog evidence required"
            )
        if args.output is None:
            raise ValueError("new output directory required")
        args.output.mkdir(parents=True, exist_ok=False)
        startup = time.perf_counter_ns()
        source_digest = freeze_package(args.output)
        algorithm = getattr(args, "algorithm", "C")
        detector = None
        model = {}
        replay_outputs = getattr(args, "detection_replay", None)
        if replay_outputs:
            if getattr(args, "mode", None) != "offline-virtual" or not getattr(
                args, "observation_recording", None
            ):
                raise ValueError("detection replay requires offline observation recording")
            replay_log = resources.enter_context(replay_outputs.open())
            detector = ReplayDetector(json.loads(line)["perception"] for line in replay_log)
            model = detector.provenance
        elif detector_enabled:
            config = (
                ModelConfig.load(args.model_config)
                if getattr(args, "model_config", None)
                else ModelConfig(path=str(args.model))
            )
            overrides = {
                name: getattr(args, option)
                for option, name in (
                    ("provider", "provider"),
                    ("inference_threads", "threads"),
                    ("inference_timeout", "inference_timeout_s"),
                )
                if getattr(args, option, None) is not None
            }
            if getattr(args, "allow_cpu_fallback", False):
                overrides["allow_cpu_fallback"] = True
            from dataclasses import replace

            config = replace(config, **overrides)
            detector = IsolatedDetector(config)
            resources.callback(detector.close)
            model = detector.provenance
        preferences = Preferences(notifications_per_minute=getattr(args, "budget", 30))
        registration = (
            Registration.load(args.calibration) if getattr(args, "calibration", None) else None
        )
        pipeline = LivePipeline(
            detector,
            registration,
            preferences,
            Policy.load(args.hazard_policy) if getattr(args, "hazard_policy", None) else None,
        )
        summary = {
            "recording": {
                "dataset": "live Astra Pro or explicitly selected offline replay",
                "license": "private laboratory capture; no independent labels",
                "calibration_limit": "RGB-depth fusion gated by calibration/timing evidence",
            },
            "model": model,
            "source_sha256": source_digest,
            "timing_scope": "local software + explicit USB ACK; no physical motor latency",
            "mode": getattr(args, "mode", "live-virtual"),
            "physical_output": False,
            "hazard_policy": asdict(pipeline.hazard_policy),
        }
        dashboard = Dashboard(args.output, summary)
        resources.callback(dashboard.close)
        dashboard.recording_options = recording_options
        dashboard.enable_images = not getattr(args, "no_dashboard", False)
        if not getattr(args, "no_dashboard", False):
            port = dashboard.serve(args.port)
            print(f"Dashboard http://127.0.0.1:{port} ; physical output DISABLED", flush=True)
        if getattr(args, "record", False):
            dashboard.set_recording(True)
        node = None
        if getattr(args, "adb", None):
            if not args.uno_device or not args.uno_service:
                raise ValueError("explicit UNO device/service required")
            node = UnoClient(AdbJSONTransport(args.adb, args.uno_device, args.uno_service))
            resources.callback(node.close)
            summary["uno"] = node.connect()
        stop = threading.Event()
        latest = LatestObservations()
        errors = []
        offline = getattr(args, "mode", "live-virtual") == "offline-virtual"
        camera = None
        recorded = None
        managed = False
        if offline:
            if getattr(args, "manifest", None):
                recording = PNGRecording(args.manifest)
                recorded = iter(recording)
                summary["recording"] = {
                    k: recording.metadata.get(k)
                    for k in ("dataset", "license", "calibration_limit")
                }
            elif getattr(args, "observation_recording", None):
                recorded = iter(replay(args.observation_recording))
            else:
                raise ValueError("offline requires --manifest or --observation-recording")
        else:
            camera = source(args)
            resources.callback(camera.close)
            camera.start()
            managed = isinstance(camera, RGBStream)
            if managed:
                latest = camera.queue

            def acquire():
                while not stop.is_set():
                    start = time.perf_counter_ns()
                    try:
                        observation = camera.read()
                    except Exception as exc:
                        if not stop.is_set():
                            errors.append(f"acquisition:{type(exc).__name__}:{exc}")
                        stop.set()
                        return
                    latest.put((observation, time.perf_counter_ns() - start))

            if not managed:
                threading.Thread(target=acquire, daemon=True).start()
        # UNO command calls and the source watchdog are serialized; no concurrent RPCs.
        node_lock = threading.Lock()

        def guarded_watchdog():
            while not stop.wait(0.02):
                if node:
                    with node_lock:
                        try:
                            node.tick()
                        except Exception as exc:
                            errors.append(f"uno_watchdog:{type(exc).__name__}")
                            stop.set()

        threading.Thread(target=guarded_watchdog, daemon=True).start()
        timings = defaultdict(lambda: deque(maxlen=4096))
        frames = 0
        detections = 0
        depth_frames = 0
        statuses = defaultdict(int)
        perception_statuses = defaultdict(int)
        last_perception_status = "no_observations"
        start_wall = time.monotonic()
        cpu = resource.getrusage(resource.RUSAGE_SELF)
        init_ns = time.perf_counter_ns() - startup
        next_diagnostic = start_wall
        diagnostics = resources.enter_context((args.output / "camera_diagnostics.jsonl").open("x"))
        try:
            with (args.output / "trace.jsonl").open("x") as trace:
                while not stop.is_set() and time.monotonic() - start_wall < args.duration:
                    compute_start = time.perf_counter_ns()
                    offline_frame = None
                    if offline:
                        try:
                            value = next(recorded)
                        except StopIteration:
                            break
                        if getattr(args, "manifest", None):
                            offline_frame = value
                            observation = Observation(
                                Sample(value.rgb, value.timestamp_s, frames, None),
                                Sample(
                                    value.depth_m.copy(),
                                    value.timestamp_s,
                                    frames,
                                    None,
                                    1.0,
                                ),
                                1,
                                "offline_registered_recording",
                                "recording_registration_declared",
                                0,
                            )
                        else:
                            observation = value
                        acquisition_ns = time.perf_counter_ns() - compute_start
                    else:
                        if managed:
                            now = time.monotonic()
                            if now >= next_diagnostic:
                                diagnostic = camera.snapshot()
                                proc = getattr(detector, "process", None)
                                diagnostic["inference_worker"] = (
                                    process_usage(proc.pid) if proc and proc.is_alive() else None
                                )
                                diagnostic["thermal"] = thermal_snapshot()
                                diagnostics.write(json.dumps(diagnostic, allow_nan=False) + "\n")
                                diagnostics.flush()
                                next_diagnostic = now + getattr(args, "diagnostic_interval", 1)
                            try:
                                observation, acquisition_ns = camera.read()
                            except TimeoutError:
                                if not camera.available():
                                    pipeline.__init__(
                                        detector, registration, preferences, pipeline.hazard_policy
                                    )
                                    dashboard.invalidate("camera_unavailable", camera.snapshot())
                                continue
                            except StopIteration:
                                if camera.terminal_state == "UNAVAILABLE":
                                    errors.append("camera_unavailable: " + str(camera.last_fault))
                                break
                        else:
                            item = latest.latest()
                            if item is None:
                                time.sleep(0.002)
                                continue
                            observation, acquisition_ns = item
                        stamps = [
                            s.host_s for s in (observation.rgb, observation.depth) if s is not None
                        ]
                        if (
                            not 0
                            <= time.monotonic() - min(stamps)
                            < (camera.max_age if managed else 0.25)
                        ):
                            raise TimeoutError("stale queued camera frame")
                    source_ms = (
                        time.monotonic_ns() // 1000000 if offline else int(min(stamps) * 1000)
                    )
                    row = (
                        pipeline.offline(offline_frame, recording.camera)
                        if offline_frame is not None
                        else pipeline.process(observation)
                    )
                    if not offline and time.monotonic() - min(stamps) >= (
                        camera.max_age if managed else 0.25
                    ):
                        if managed:
                            with camera.lock:
                                camera.counters["post_processing_stale"] += 1
                            pipeline.__init__(
                                detector, registration, preferences, pipeline.hazard_policy
                            )
                            dashboard.invalidate("post_perception_stale", camera.snapshot())
                            continue
                        raise TimeoutError("post-perception source deadline")
                    row["timing_ns"]["camera_acquisition_ns"] = acquisition_ns
                    if not offline:
                        row["timing_ns"]["input_to_observation_ns"] = int(
                            (time.monotonic() - min(stamps)) * 1e9
                        )
                    row["uno"] = {"status": "not_connected", "physical_output": False}
                    if node and observation.depth is not None:
                        command_start = time.perf_counter_ns()
                        with node_lock:
                            if node.last_ack is None:
                                node.command("arm", source_ms)
                            messages = row["systems"][algorithm]["transport"]
                            selected = next(
                                (m["pattern"] for m in messages if m["reason"] == "emitted"), None
                            )
                            ack = node.command(
                                "pattern" if selected else "heartbeat", source_ms, selected
                            )
                        row["uno"] = ack
                        row["timing_ns"]["host_to_uno_roundtrip_ns"] = (
                            time.perf_counter_ns() - command_start
                        )
                        if "processing_ns" in ack:
                            row["timing_ns"]["uno_processing_ns"] = ack["processing_ns"]
                    if node and observation.depth is None:
                        with node_lock:
                            node.close()
                        row["uno"] = {"status": "inhibited_rgb_only", "physical_output": False}
                    if managed:
                        row["camera"] = {
                            "epoch": observation.epoch,
                            "frame_id": observation.rgb.sequence,
                            "depth_available": False,
                        }
                    if "perception" in row:
                        row["perception"]["camera_diagnostics"] = row.get("camera")
                    row["timing_ns"]["end_to_end_software_ns"] = (
                        time.perf_counter_ns() - compute_start
                    )
                    row["selected_scheduler"] = algorithm
                    for stage, ns in row["timing_ns"].items():
                        timings[stage].append(ns / 1e6)
                    last_perception_status = row.get("perception", {}).get("status", "legacy")
                    perception_statuses[last_perception_status] += 1
                    frames += 1
                    detections += len(row["detections"])
                    depth_frames += observation.depth is not None
                    statuses[row.get("spatial_status", row["sensor_status"])] += 1
                    metrics = {
                        "processed_frames": frames,
                        "fps": frames / max(time.monotonic() - start_wall, 0.001),
                        "queue_drops": latest.dropped,
                        "queue_drop_percent": 100 * latest.dropped / max(latest.seen, 1),
                        "source_sequence_gaps": observation.dropped,
                        "uno": "USB virtual-only" if node else "not connected",
                        "algorithm": algorithm,
                        "software_latency_ms": row["timing_ns"]["end_to_end_software_ns"] / 1e6,
                    }
                    if managed:
                        metrics["camera"] = camera.snapshot()
                    if detector is not None:
                        proc = getattr(detector, "process", None)
                        metrics["inference_worker"] = (
                            process_usage(proc.pid) if proc and proc.is_alive() else None
                        )
                        metrics["perception_status"] = row.get("perception", {}).get("status")
                    dashboard.update(observation, row, metrics)
                    trace.write(json.dumps(row, default=json_default, allow_nan=False) + "\n")
                    trace.flush()
        except Exception as exc:
            errors.append(f"pipeline:{type(exc).__name__}:{exc}")
        finally:
            stop.set()
            if node:
                with node_lock:
                    node.close()
            if detector:
                detector.close()
            if camera:
                camera.close()
                if managed:
                    summary["camera"] = camera.snapshot()
            dashboard.health = "stopped: " + (";".join(errors) if errors else "run complete")
            dashboard.close()
        duration = time.monotonic() - start_wall
        end_cpu = resource.getrusage(resource.RUSAGE_SELF)
        rows = [
            {
                "stage": k,
                "n_window": len(v),
                "median_ms": float(np.median(v)),
                "p90_ms": float(np.percentile(v, 90)),
                "p95_ms": float(np.percentile(v, 95)),
                "p99_ms": float(np.percentile(v, 99)),
                "max_ms": max(v),
            }
            for k, v in timings.items()
            if v
        ]
        if rows:
            with (args.output / "latency.csv").open("x", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        summary.update(
            frames=frames,
            rgb_detections=detections,
            depth_frames=depth_frames,
            states=dict(statuses),
            perception_states=dict(perception_statuses),
            perception_status=last_perception_status,
            perception_success=(last_perception_status in ("ok", "legacy")) if detector else None,
            errors=errors,
            initialization_ms=init_ns / 1e6,
            duration_s=duration,
            throughput_fps=frames / max(duration, 0.001),
            queue_drops=latest.dropped,
            queue_drop_percent=100 * latest.dropped / max(latest.seen, 1),
            process_peak_rss_raw=end_cpu.ru_maxrss,
            rss_units="bytes macOS; KiB Linux",
            process_cpu_percent=100
            * ((end_cpu.ru_utime - cpu.ru_utime) + (end_cpu.ru_stime - cpu.ru_stime))
            / max(duration, 0.001),
            timing_window="last 4096 samples/stage; nested totals must not be added twice",
            hardware_motor_latency=None,
            hazard_accuracy=None,
            limits=(
                "No independent real hazard labels. USB descriptors/virtual ACKs do "
                "not prove physical haptics. Unaligned RGB boxes never receive depth "
                "distances."
            ),
        )
        (args.output / "summary.json").write_text(
            json.dumps(summary, indent=2, allow_nan=False) + "\n"
        )
        print(json.dumps(summary, indent=2, allow_nan=False))
        return summary


def run(args, detector_enabled=True):
    existed = args.output is not None and args.output.exists()
    try:
        return _run(args, detector_enabled)
    except Exception as exc:
        if (
            not existed
            and args.output is not None
            and not args.output.exists()
            and getattr(args, "runtime_config", None)
        ):
            args.output.mkdir(parents=True, mode=0o700)
        if not existed and args.output is not None and args.output.exists():
            with (args.output / "FAILED.json").open("x") as stream:
                json.dump(
                    {"error": type(exc).__name__, "message": str(exc), "physical_output": False},
                    stream,
                    indent=2,
                )
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    arguments(parser)
    parser.add_argument(
        "--mode",
        choices=["offline-virtual", "live-virtual", "live-physical"],
        default="live-virtual",
    )
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--observation-recording", type=Path)
    parser.add_argument("--calibration", type=Path)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--model", type=Path, default=Path("data/phase3/yolox_nano.onnx"))
    parser.add_argument("--detection-replay", type=Path)
    parser.add_argument("--model-config", type=Path)
    parser.add_argument("--hazard-policy", type=Path)
    parser.add_argument("--runtime-config", type=Path)
    parser.add_argument(
        "--activate", action="store_true", help="Explicit native diagnostic activation only"
    )
    parser.add_argument(
        "--bench-pulse",
        type=int,
        choices=range(4),
        help="Single motor bench action; separate explicit approval required",
    )
    parser.add_argument("--electrical-reviewed", action="store_true")
    parser.add_argument("--provider")
    parser.add_argument("--allow-cpu-fallback", action="store_true")
    parser.add_argument("--inference-threads", type=int)
    parser.add_argument("--inference-timeout", type=float)
    parser.add_argument("--algorithm", choices=list("ABC"), default="C")
    parser.add_argument("--budget", type=int, default=30)
    parser.add_argument("--adb", type=Path)
    parser.add_argument("--uno-device")
    parser.add_argument("--uno-service")
    args = parser.parse_args()
    try:
        if args.runtime_config:
            allowed = {
                "help",
                "runtime_config",
                "output",
                "activate",
                "bench_pulse",
                "electrical_reviewed",
            }
            legacy = {
                flag
                for action in parser._actions
                if action.dest not in allowed
                for flag in action.option_strings
            }
            if any(token.split("=", 1)[0] in legacy for token in sys.argv[1:]):
                parser.error("runtime config cannot be mixed with legacy configuration flags")
        else:
            if args.bench_pulse is not None or args.electrical_reviewed:
                parser.error("bench action requires --runtime-config")
            if args.activate:
                parser.error("--activate requires --runtime-config")
            settings(args)
    except (ValueError, TypeError) as exc:
        parser.error(str(exc))
    report = run(args)
    if (
        report["errors"]
        or (
            not report["frames"] and report.get("mode") not in ("haptic_bench", "haptic_bench_test")
        )
        or report.get("perception_success") is False
        or report.get("success") is False
    ):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
