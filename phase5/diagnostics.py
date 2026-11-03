"""Read-only host/UNO Q inventory. USB descriptors are not streaming evidence."""

import argparse
import glob
import json
import platform
import re
import shlex
import shutil
import subprocess
from pathlib import Path

UNO_SCRIPT = r"""
import glob, json, os, platform, shutil
from pathlib import Path


def text(path):
    try:
        return Path(path).read_text().replace("\x00", "").strip()
    except OSError:
        return None


usb = []
for path in glob.glob("/sys/bus/usb/devices/*"):
    p = Path(path)
    if (p / "idVendor").exists():
        usb.append(
            {
                k: text(p / k)
                for k in ["idVendor", "idProduct", "product", "manufacturer", "speed", "bMaxPower"]
            }
        )
print(
    json.dumps(
        {
            "os_release": text("/etc/os-release"),
            "machine": platform.machine(),
            "kernel": platform.release(),
            "device_tree_model": text("/proc/device-tree/model"),
            "memory": {
                line.split(":")[0]: line.split(":")[1].strip()
                for line in (text("/proc/meminfo") or "").splitlines()
                if line.startswith(("MemTotal:", "MemAvailable:"))
            },
            "python": platform.python_version(),
            "cpu_count": os.cpu_count(),
            "interfaces": {
                key: glob.glob(pattern)
                for key, pattern in {
                    "i2c": "/dev/i2c-*",
                    "gpio": "/dev/gpiochip*",
                    "video": "/dev/video*",
                }.items()
            },
            "temperatures_millidegC": {
                p: text(p) for p in glob.glob("/sys/class/thermal/thermal_zone*/temp")
            },
            "tools": {
                p: shutil.which(p)
                for p in ["python3", "arduino-app-cli", "i2cdetect", "lsusb", "gcc", "c++"]
            },
            "usb": usb,
            "actuation_performed": False,
        },
        indent=2,
    )
)
"""


def host_inventory():
    result = {
        "os": platform.system(),
        "release": platform.release(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "usb": [],
        "errors": [],
        "tools": {p: shutil.which(p) for p in ["adb", "ffmpeg", "arduino-cli", "ssh"]},
    }
    if platform.system() == "Darwin":
        proc = subprocess.run(
            ["ioreg", "-p", "IOUSB", "-l", "-w", "0"], text=True, capture_output=True, timeout=10
        )
        if proc.returncode:
            result["errors"].append(proc.stderr[:500])
        keys = [
            "USB Product Name",
            "USB Vendor Name",
            "idVendor",
            "idProduct",
            "bcdDevice",
            "bDeviceClass",
            "bcdUSB",
            "UsbLinkSpeed",
            "UsbPowerSinkAllocation",
        ]
        for block in proc.stdout.split("+-o ")[1:]:
            row = {}
            for key in keys:
                m = re.search(r'"' + re.escape(key) + r'" = (.*)', block)
                if m:
                    row[key] = m[1].strip('"')
            if row.get("idVendor") in ("11205", "9025"):
                result["usb"].append(row)
    elif platform.system() == "Linux":
        for path in Path("/sys/bus/usb/devices").glob("*"):
            if (path / "idVendor").exists():
                result["usb"].append(
                    {
                        p: (path / p).read_text().strip() if (path / p).exists() else None
                        for p in ["idVendor", "idProduct", "product", "speed"]
                    }
                )
    else:
        result["errors"].append("USB inventory not implemented for this host")
    result["serial_paths"] = glob.glob("/dev/cu.*") if platform.system() == "Darwin" else []
    result["interpretation"] = (
        "Enumeration only; no claim of RGB/depth capture, electrical inventory or power margin"
    )
    return result


def uno_inventory(adb, device):
    command = [str(adb), "-s", device, "shell", "python3", "-c", shlex.quote(UNO_SCRIPT)]
    proc = subprocess.run(command, capture_output=True, text=True, timeout=20)
    if proc.returncode:
        raise RuntimeError(f"UNO diagnostic failed: {proc.stderr[:500]}")
    return json.loads(proc.stdout)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", type=Path)
    parser.add_argument("--device")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = uno_inventory(args.adb, args.device) if args.adb and args.device else host_inventory()
    with args.output.open("x") as stream:
        json.dump(report, stream, indent=2)
    print(json.dumps(report, indent=2))
