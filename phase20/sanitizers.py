"""Bounded host ASan/UBSan checks; vendor SDK and physical HAL are excluded."""

import argparse
import json
import os
import platform
import shutil
import subprocess
from pathlib import Path


def classify(code, log, *, negative):
    if negative:
        return code != 0 and "ERROR: AddressSanitizer: heap-buffer-overflow" in log
    return code == 0 and "AddressSanitizer" not in log and "runtime error:" not in log


def run(output):
    output.mkdir(parents=True, exist_ok=False)
    compiler = shutil.which("clang++") or shutil.which("g++")
    rows = []
    negative = output / "negative.cpp"
    negative.write_text(
        "#include <cstdlib>\nint main(int argc,char**){volatile char*p="
        "(char*)malloc(8); p[argc+15]=1; free((void*)p);return 0;}\n"
    )
    for name, source, control in (
        ("v3", Path("deployment/phase12/native_sanitizer.cpp"), False),
        ("v4", Path("deployment/phase20_sanitizer.cpp"), False),
        ("negative", negative, True),
    ):
        binary = output / name
        command = [
            compiler or "clang++",
            "-std=c++17",
            "-O1",
            "-g",
            "-fno-omit-frame-pointer",
            "-fsanitize=address,undefined",
            str(source),
            "-o",
            str(binary),
        ]
        log = ""
        try:
            build = subprocess.run(command, capture_output=True, text=True, timeout=60)
            log += build.stdout + build.stderr
            if build.returncode:
                raise RuntimeError("sanitizer build failed")
            env = dict(
                os.environ,
                ASAN_OPTIONS="halt_on_error=1:abort_on_error=0",
                UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1",
            )
            result = subprocess.run(
                [str(binary.resolve())], capture_output=True, text=True, timeout=30, env=env
            )
            log += result.stdout + result.stderr
            status = "PASS" if classify(result.returncode, log, negative=control) else "FAIL"
            code = result.returncode
        except (OSError, subprocess.TimeoutExpired, RuntimeError) as e:
            log += str(e)
            status, code = "INCOMPLETE", None
        (output / f"{name}.log").write_text(log)
        rows.append(
            {
                "check": name,
                "status": status,
                "exit_code": code,
                "command": command,
                "negative_control": control,
            }
        )
    report = {
        "scope": __doc__,
        "platform": platform.platform(),
        "checks": rows,
        "status": "PASS"
        if all(r["status"] == "PASS" for r in rows)
        else ("FAIL" if any(r["status"] == "FAIL" for r in rows) else "INCOMPLETE"),
        "excluded": [
            "vendor SDK binaries",
            "camera acquisition",
            "MCU target HAL",
            "physical actuation",
            "all-path memory safety proof",
        ],
    }
    (output / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    return report["status"] == "PASS"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    raise SystemExit(0 if run(a.output) else 2)


if __name__ == "__main__":
    main()
