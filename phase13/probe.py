"""Bounded supervisor for the separate OpenNI diagnostic. No live qualification switch."""

import argparse
import hashlib
import json
import math
import os
import platform
import selectors
import signal
import subprocess
import time
from pathlib import Path

from echotouch.jsonio import loads, read_json
from phase12.common import save, sha
from phase13.inventory import elf_inventory, linux_inventory

STAGES = (
    "DEVICE_ENUMERATED",
    "DEVICE_OPENED",
    "DEPTH_STREAM_CREATED",
    "DEPTH_STREAM_STARTED",
    "VALID_DEPTH_FRAME_RECEIVED",
    "DEPTH_VALIDATED",
)


def supervise(
    command,
    output,
    *,
    seconds=10,
    total_timeout_s=20,
    idle_timeout_s=5,
    origin="live_unverified",
    env=None,
    cwd=None,
):
    if (
        not 0 < seconds <= 300
        or not 0 < idle_timeout_s <= 30
        or not 0 < total_timeout_s <= 360
        or origin not in ("live_unverified", "synthetic")
    ):
        raise ValueError("bounded diagnostic policy required")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    reached = []
    events = []
    errors = []
    valid_frames = 0
    invalid_frames = 0
    cleanup = False
    capture_completed = False
    origin_seen = False
    total_bytes = 0
    start = time.monotonic()
    last = start
    timed_out = None
    group_signal_denied = False
    try:
        proc = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            cwd=cwd,
            start_new_session=True,
            bufsize=0,
        )
    except (OSError, ValueError) as exc:
        report = {
            "schema": 1,
            "status": "FAIL",
            "origin": origin,
            "reached_stages": [],
            "stage_status": {s: "NOT TESTED" for s in STAGES},
            "valid_raw_frames": 0,
            "cleanup_completed": False,
            "hardware_qualified": False,
            "depth_validated": False,
            "physical_guidance": False,
            "errors": [{"stage": "LAUNCH_FAILED", "detail": str(exc)}],
        }
        save(output / "report.json", report)
        return report

    def signal_owned(sig):
        nonlocal group_signal_denied
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            pass
        except PermissionError:
            group_signal_denied = True
            try:
                proc.send_signal(sig)
            except ProcessLookupError:
                pass

    selector = selectors.DefaultSelector()
    pending = {}
    for name, stream in (("stdout", proc.stdout), ("stderr", proc.stderr)):
        selector.register(stream, selectors.EVENT_READ, name)
        pending[name] = bytearray()

    def consume(line):
        nonlocal valid_frames, invalid_frames, cleanup, origin_seen, capture_completed
        if not line.startswith(b"ET13 "):
            return
        event = loads(line[5:])
        if (
            not isinstance(event, dict)
            or type(event.get("schema")) is not int
            or event["schema"] != 1
            or not isinstance(event.get("stage"), str)
        ):
            raise ValueError("diagnostic event schema")
        stage = event["stage"]
        if stage == "PROBE_STARTED":
            if event.get("origin") != origin or origin_seen:
                raise ValueError("probe origin mismatch/repeated startup")
            origin_seen = True
        elif not origin_seen:
            raise ValueError("event before origin declaration")
        if (
            type(event.get("host_s")) not in (int, float)
            or not math.isfinite(event["host_s"])
            or event["host_s"] < 0
        ):
            raise ValueError("invalid diagnostic host timestamp")
        if stage == "DEPTH_VALIDATED":
            raise ValueError("raw diagnostic cannot qualify physical depth")
        if stage in STAGES:
            index = STAGES.index(stage)
            if stage not in reached:
                if index != len(reached):
                    raise ValueError("invalid diagnostic stage progression")
                if stage == "DEVICE_ENUMERATED" and (event.get("vid"), event.get("pid")) != (
                    0x2BC5,
                    0x0403,
                ):
                    raise ValueError("sensor identity mismatch")
                if stage != "VALID_DEPTH_FRAME_RECEIVED":
                    reached.append(stage)
            elif stage != "VALID_DEPTH_FRAME_RECEIVED":
                raise ValueError("repeated acquisition stage")
        if stage == "VALID_DEPTH_FRAME_RECEIVED":
            fields = (
                "width",
                "height",
                "stride_bytes",
                "pixel_format",
                "valid_pixels",
                "invalid_pixels",
                "sequence",
                "sensor_us",
            )
            if any(type(event.get(k)) is not int for k in fields):
                raise ValueError("malformed frame metadata")
            w, h = event["width"], event["height"]
            if (
                not 1 <= w <= 4096
                or not 1 <= h <= 2160
                or w * h > 4194304
                or event["stride_bytes"] < w * 2
                or event["stride_bytes"] % 2
                or event["valid_pixels"] <= 0
                or event["invalid_pixels"] < 0
                or event["sequence"] < 0
                or event["sensor_us"] < 0
                or any(
                    type(event.get(k)) not in (int, float)
                    or not math.isfinite(event[k])
                    or event[k] <= 0
                    for k in ("minimum_axial_m", "median_axial_m", "maximum_axial_m")
                )
                or not event["minimum_axial_m"]
                <= event["median_axial_m"]
                <= event["maximum_axial_m"]
                or event["valid_pixels"] + event["invalid_pixels"] != w * h
                or event["pixel_format"] not in (100, 101)
                or event.get("scale_m") != ({100: 0.001, 101: 0.0001}[event["pixel_format"]])
                or event.get("units_verified") is not False
                or event.get("alignment_verified") is not False
            ):
                raise ValueError("invalid frame/units/qualification claim")
            prior = next(
                (e for e in reversed(events) if e["stage"] == "VALID_DEPTH_FRAME_RECEIVED"), None
            )
            if prior and (
                event["sensor_us"] <= prior["sensor_us"] or event["sequence"] <= prior["sequence"]
            ):
                raise ValueError("stale/repeated depth metadata")
            if stage not in reached:
                reached.append(stage)
            valid_frames += 1
        if stage == "CAPTURE_COMPLETED":
            if (
                capture_completed
                or event.get("usable_frames") != valid_frames
                or type(event.get("attempts")) is not int
                or event["attempts"] < valid_frames
            ):
                raise ValueError("inconsistent capture summary")
            capture_completed = True
        if stage in ("INVALID_DEPTH_FRAME", "FRAME_TIMEOUT"):
            invalid_frames += 1
        if stage == "ERROR":
            errors.append(event)
        if stage == "CLEANUP_COMPLETED":
            cleanup = True
        if len(events) >= 14000:
            raise ValueError("event count exceeded")
        events.append(event)

    try:
        with (output / "stdout.log").open("xb") as out, (output / "stderr.log").open("xb") as err:
            while selector.get_map():
                now = time.monotonic()
                if now - start > total_timeout_s or now - last > idle_timeout_s:
                    timed_out = (
                        "total_deadline" if now - start > total_timeout_s else "idle_deadline"
                    )
                    break
                for key, _ in selector.select(0.05):
                    data = os.read(key.fd, 32768)
                    name = key.data
                    if not data:
                        selector.unregister(key.fileobj)
                        if pending[name] and name == "stdout":
                            consume(bytes(pending[name]))
                        continue
                    total_bytes += len(data)
                    if total_bytes > 8388608:
                        raise ValueError("driver output byte cap")
                    (out if name == "stdout" else err).write(data)
                    if name == "stdout":
                        pending[name].extend(data)
                        while b"\n" in pending[name]:
                            line, _, tail = pending[name].partition(b"\n")
                            pending[name] = bytearray(tail)
                            consume(line)
                        if len(pending[name]) > 65536:
                            raise ValueError("driver line cap")
                    # All driver bytes are retained; only valid stage events are evidence.
                    last = time.monotonic()
            if selector.get_map() and timed_out is None:
                timed_out = "stream_incomplete"
    except (ValueError, TypeError, KeyError) as exc:
        errors.append({"stage": "SUPERVISOR_ERROR", "detail": str(exc)})
    finally:
        selector.close()
        if not timed_out and not errors:
            try:
                proc.wait(timeout=0.2)
            except subprocess.TimeoutExpired:
                pass
        if proc.poll() is None:
            # Kill only the owned process group; do not touch other camera users.
            signal_owned(signal.SIGTERM)
            try:
                proc.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                signal_owned(signal.SIGKILL)
                proc.wait(timeout=2)
        proc.stdout.close()
        proc.stderr.close()
    if timed_out:
        errors.append({"stage": "TIMEOUT", "detail": timed_out})
    success = (
        proc.returncode == 0
        and cleanup
        and capture_completed
        and origin_seen
        and valid_frames > 0
        and invalid_frames == 0
        and not errors
    )
    report = {
        "schema": 1,
        "status": "PASS" if success else "FAIL",
        "origin": origin,
        "reached_stages": reached,
        "stage_status": {s: "PASS" if s in reached else "NOT TESTED" for s in STAGES},
        "valid_raw_frames": valid_frames,
        "raw_capture_status": "PASS" if valid_frames else "FAIL",
        "stream_quality_status": "PASS"
        if valid_frames and not invalid_frames and not errors
        else "FAIL",
        "invalid_or_timeout_frames": invalid_frames,
        "cleanup_completed": cleanup,
        "process_group_signal_denied": group_signal_denied,
        "owned_process_exited": proc.poll() is not None,
        "exit_code": proc.returncode,
        "errors": errors,
        "elapsed_s": time.monotonic() - start,
        "units_verified": False,
        "depth_validated": False,
        "physical_guidance": False,
        "hardware_qualified": False,
        "events": events,
        "scope": "Raw states only; synthetic is test-only; no physical distance qualification",
    }
    save(output / "report.json", report)
    return report


def plan(config, output):
    c = read_json(config)
    expected = {
        "schema",
        "source_url",
        "sdk_version",
        "sdk_files",
        "runtime_directory",
        "executable",
        "executable_sha256",
        "uri",
        "width",
        "height",
        "fps",
        "max_frames",
        "seconds",
        "driver_change_evidence",
    }
    if (
        set(c) != expected
        or c["schema"] != 1
        or not c["source_url"].startswith("https://")
        or not c["sdk_version"]
    ):
        raise ValueError("exact diagnostic config/source/version required")
    for key, lo, hi in (
        ("width", 1, 4096),
        ("height", 1, 2160),
        ("fps", 1, 120),
        ("max_frames", 1, 12000),
    ):
        if type(c[key]) is not int or not lo <= c[key] <= hi:
            raise ValueError("invalid diagnostic limits")
    if not 0 < c["seconds"] <= 300 or c["width"] * c["height"] > 4194304:
        raise ValueError("invalid bounded capture request")
    if not isinstance(c["sdk_files"], dict) or not 1 <= len(c["sdk_files"]) <= 100:
        raise ValueError("explicit SDK/runtime/plugin/config hashes required")
    runtime = Path(c["runtime_directory"]).resolve(strict=True)
    if not runtime.is_dir():
        raise ValueError("isolated runtime directory required")
    actual = {
        str(p.resolve())
        for p in runtime.rglob("*")
        if p.is_file() and (".so" in p.name or p.suffix.lower() == ".ini")
    }
    if actual != {str(Path(p).resolve()) for p in c["sdk_files"]}:
        raise ValueError("manifest must pin every runtime/plugin/INI; no unlisted objects")
    for path, digest in {c["executable"]: c["executable_sha256"], **c["sdk_files"]}.items():
        if sha(path) != digest:
            raise ValueError("executable/runtime/config hash mismatch")
    inventory = linux_inventory()
    reasons = []
    if platform.system() != "Linux" or platform.machine() not in ("aarch64", "arm64"):
        reasons.append("target_linux_arm64_unavailable")
    if c["sdk_version"].startswith("2.3.0.86") and not c["driver_change_evidence"]:
        reasons.append("known_failing_profile_requires_new_causal_evidence")
    if any(os.environ.get(k) for k in ("LD_PRELOAD", "LD_AUDIT")):
        reasons.append("unreviewed_loader_injection")
    depth = [d for d in inventory["devices"] if d["pid"] == "0403"]
    if len(depth) != 1:
        reasons.append("exactly_one_astra_depth_device_required")
    elif depth[0].get("errors") or not depth[0].get("readable") or not depth[0].get("writable"):
        reasons.append("depth_descriptor_or_permissions_unavailable")
    binary = elf_inventory(c["executable"])
    if binary["architecture"] != "aarch64":
        reasons.append("probe_not_aarch64_elf")
    for path in c["sdk_files"]:
        if ".so" in Path(path).name and elf_inventory(path)["architecture"] != "aarch64":
            reasons.append("sdk_plugin_architecture_mismatch")
    causal = {
        k: v
        for k, v in c.items()
        if k
        not in (
            "source_url",
            "driver_change_evidence",
            "uri",
            "runtime_directory",
            "sdk_files",
            "executable",
        )
    }
    causal["runtime_hashes"] = {
        str(Path(k).resolve().relative_to(runtime)): v for k, v in c["sdk_files"].items()
    }
    causal["kernel"] = platform.release()
    causal["machine"] = platform.machine()
    causal["descriptors"] = [d.get("descriptors", {}).get("sha256") for d in depth]
    fingerprint = hashlib.sha256(json.dumps(causal, sort_keys=True).encode()).hexdigest()
    result = {
        "schema": 1,
        "status": "BLOCKED" if reasons else "PASS",
        "reasons": reasons,
        "inventory": inventory,
        "fingerprint": fingerprint,
        "config": c,
        "config_sha256": sha(config),
        "executable": binary,
        "scope": "static preflight; not SDK initialization or hardware depth qualification",
    }
    save(output, result)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("inventory", "plan", "capture"))
    p.add_argument("--config", type=Path)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--ledger", type=Path, default=Path("results/local/phase13/attempts.json"))
    a = p.parse_args()
    os.umask(0o077)
    if a.output.exists():
        raise FileExistsError(a.output)
    if a.command == "inventory":
        save(a.output, linux_inventory())
        return
    if not a.config:
        p.error("--config is required")
    if a.command == "plan":
        result = plan(a.config, a.output)
        raise SystemExit(0 if result["status"] == "PASS" else 2)
    a.output.mkdir(parents=True, exist_ok=False, mode=0o700)
    result = plan(a.config, a.output / "preflight.json")
    if result["status"] != "PASS":
        raise SystemExit(2)
    import fcntl

    a.ledger.parent.mkdir(parents=True, exist_ok=True)
    with a.ledger.open("a+") as ledger:
        fcntl.flock(ledger, fcntl.LOCK_EX | fcntl.LOCK_NB)
        ledger.seek(0)
        previous = ledger.read(1048577)
        if len(previous) > 1048576:
            raise ValueError("attempt ledger limit")
        history = loads(previous) if previous else []
        if any(row["fingerprint"] == result["fingerprint"] for row in history):
            raise PermissionError(
                "Identical attempt recorded; reconnect alone is not new causal evidence"
            )
        history.append(
            {"fingerprint": result["fingerprint"], "status": "STARTED", "output": str(a.output)}
        )
        ledger.seek(0)
        ledger.truncate()
        ledger.write(json.dumps(history, indent=2))
        ledger.flush()
        os.fsync(ledger.fileno())
        c = result["config"]
        save(
            a.output / "environment.json",
            {
                "schema": 1,
                "os": platform.platform(),
                "machine": platform.machine(),
                "config_sha256": sha(a.config),
                "executable_sha256": c["executable_sha256"],
                "sdk_files": c["sdk_files"],
                "physical_guidance": False,
                "scope": "Standalone diagnostic; package dependencies not required or measured",
            },
        )
        command = [
            str(Path(c["executable"]).resolve()),
            c["uri"],
            str(c["width"]),
            str(c["height"]),
            str(c["fps"]),
            str(c["max_frames"]),
            str(c["seconds"]),
        ]
        isolated = a.output / "runtime"
        isolated.mkdir(mode=0o700)
        runtime_root = Path(c["runtime_directory"]).resolve()
        total = 0
        for filename, digest in c["sdk_files"].items():
            source = Path(filename).resolve(strict=True)
            relative = source.relative_to(runtime_root)
            size = source.stat().st_size
            total += size
            if size > 128 * 1048576 or total > 256 * 1048576:
                raise ValueError("runtime copy limit")
            copied = isolated / relative
            copied.parent.mkdir(parents=True, exist_ok=True)
            with source.open("rb") as reader, copied.open("xb") as writer:
                remaining = size
                while remaining:
                    block = reader.read(min(1048576, remaining))
                    if not block:
                        raise ValueError("runtime truncated during copy")
                    writer.write(block)
                    remaining -= len(block)
            if sha(copied) != digest:
                raise ValueError("runtime changed during private copy")
        loader = os.environ.copy()
        loader["LD_LIBRARY_PATH"] = str(isolated.resolve())
        loader.pop("LD_PRELOAD", None)
        loader.pop("LD_AUDIT", None)
        # No global replacement: standard relative OpenNI2/Drivers lookup in private copy.
        report = supervise(
            command,
            a.output / "capture",
            seconds=c["seconds"],
            total_timeout_s=min(360, c["seconds"] + 30),
            idle_timeout_s=15,
            cwd=isolated.resolve(),
            env=loader,
        )
        history[-1]["status"] = report["status"]
        ledger.seek(0)
        ledger.truncate()
        ledger.write(json.dumps(history, indent=2))
        ledger.flush()
    raise SystemExit(0 if report["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
