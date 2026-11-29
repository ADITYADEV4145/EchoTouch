"""Read-only sysfs/descriptor and ELF inventory. No SDK load, USB reset or ldd execution."""

import hashlib
import os
import platform
import stat
import struct
from pathlib import Path


def read_bytes(path, limit):
    with Path(path).open("rb") as stream:
        result = stream.read(limit + 1)
    if len(result) > limit:
        raise ValueError("inventory input size limit")
    return result


def text(path):
    try:
        return read_bytes(path, 4096).decode(errors="replace").replace("\x00", "").strip()
    except OSError:
        return None


def usb_descriptors(data):
    """All descriptor configurations/alternates in this capture, not just active alt0."""
    if not 18 <= len(data) <= 65536:
        raise ValueError("invalid descriptor capture length")
    result = {
        "schema": 1,
        "sha256": hashlib.sha256(data).hexdigest(),
        "configurations": [],
        "endpoint_zero": "implicit control endpoint; not a normal endpoint descriptor",
    }
    offset = 0
    config = interface = None
    config_end = None
    while offset < len(data):
        if offset + 2 > len(data):
            raise ValueError("truncated descriptor header")
        length, kind = data[offset : offset + 2]
        if length < 2 or offset + length > len(data):
            raise ValueError("truncated/zero-length descriptor")
        d = data[offset : offset + length]
        if kind == 1:
            if offset != 0 or length < 18:
                raise ValueError("invalid device descriptor")
            result.update(
                vid=struct.unpack_from("<H", d, 8)[0],
                pid=struct.unpack_from("<H", d, 10)[0],
                bcd_device=struct.unpack_from("<H", d, 12)[0],
                declared_configurations=d[17],
                endpoint_zero_packet_size=d[7],
            )
        elif kind == 2:
            if length < 9 or (config_end is not None and offset != config_end):
                raise ValueError("invalid configuration boundary")
            total = struct.unpack_from("<H", d, 2)[0]
            if total < length or offset + total > len(data):
                raise ValueError("configuration length exceeds capture")
            config_end = offset + total
            config = {
                "value": d[5],
                "declared_interfaces": d[4],
                "maximum_power_descriptor_raw": d[8],
                "interfaces": [],
            }
            interface = None
            result["configurations"].append(config)
        elif kind == 4:
            if length < 9 or config is None or offset + length > config_end:
                raise ValueError("interface outside configuration")
            interface = {
                "number": d[2],
                "alternate": d[3],
                "declared_endpoints": d[4],
                "class": d[5],
                "subclass": d[6],
                "protocol": d[7],
                "endpoints": [],
            }
            config["interfaces"].append(interface)
        elif kind == 5:
            if length < 7 or interface is None or offset + length > config_end:
                raise ValueError("endpoint without interface")
            interface["endpoints"].append(
                {
                    "address": f"0x{d[2]:02x}",
                    "direction": "in" if d[2] & 128 else "out",
                    "transfer_type": ("control", "isochronous", "bulk", "interrupt")[d[3] & 3],
                    "maximum_packet_size_raw": struct.unpack_from("<H", d, 4)[0],
                    "interval": d[6],
                }
            )
        offset += length
    if (
        "vid" not in result
        or len(result["configurations"]) != result["declared_configurations"]
        or config_end != len(data)
    ):
        raise ValueError("incomplete descriptor/configuration capture")
    for c in result["configurations"]:
        if len({i["number"] for i in c["interfaces"]}) != c["declared_interfaces"]:
            raise ValueError("interface count mismatch")
        for i in c["interfaces"]:
            if len(i["endpoints"]) != i["declared_endpoints"]:
                raise ValueError("endpoint count mismatch")
    result["bulk_out_01_in_any_captured_alternate"] = any(
        e["address"] == "0x01" and e["transfer_type"] == "bulk"
        for c in result["configurations"]
        for i in c["interfaces"]
        for e in i["endpoints"]
    )
    return result


def linux_inventory(sys_root=Path("/sys"), dev_root=Path("/dev")):
    report = {
        "schema": 1,
        "os": platform.platform(),
        "machine": platform.machine(),
        "effective_uid": os.geteuid(),
        "device_tree_model": text("/proc/device-tree/model"),
        "os_release": text("/etc/os-release"),
        "kernel": platform.release(),
        "devices": [],
        "physical_output": False,
        "sdk_loaded": False,
    }
    for p in sorted((sys_root / "bus/usb/devices").glob("*")):
        vid, pid = text(p / "idVendor"), text(p / "idProduct")
        if vid != "2bc5" or pid not in ("0403", "0501"):
            continue
        row = {
            "vid": vid,
            "pid": pid,
            "sysfs_path": str(p),
            "speed_mbit_s": text(p / "speed"),
            "product": text(p / "product"),
            "bcdDevice": text(p / "bcdDevice"),
            "bcdDevice_is_not_verified_firmware": True,
            "errors": [],
        }
        try:
            bus, device = int(text(p / "busnum")), int(text(p / "devnum"))
            node = dev_root / f"bus/usb/{bus:03d}/{device:03d}"
            row["usb_node"] = str(node)
            row["node_is_character_device"] = stat.S_ISCHR(node.stat().st_mode)
            row["readable"] = os.access(node, os.R_OK)
            row["writable"] = os.access(node, os.W_OK)
        except (OSError, TypeError, ValueError) as exc:
            row["errors"].append("node:" + str(exc))
        try:
            row["descriptors"] = usb_descriptors(read_bytes(p / "descriptors", 65536))
        except (OSError, ValueError) as exc:
            row["errors"].append("descriptors:" + str(exc))
        row["interface_bindings"] = [
            {
                "interface": i.name,
                "driver": (i / "driver").resolve().name if (i / "driver").exists() else None,
            }
            for i in sorted(p.glob("*:*"))
        ]
        report["devices"].append(row)
    return report


def elf_inventory(path):
    """ELF64 little-endian headers/dynamic NEEDED only; never executes a loader."""
    path = Path(path)
    data = read_bytes(path, 134217728)
    if len(data) < 64 or data[:6] != b"\x7fELF\x02\x01":
        raise ValueError("expected ELF64 little-endian object")
    machine = struct.unpack_from("<H", data, 18)[0]
    start = struct.unpack_from("<Q", data, 32)[0]
    size, count = struct.unpack_from("<HH", data, 54)
    if size != 56 or count > 256 or start + size * count > len(data):
        raise ValueError("invalid ELF program headers")
    segments = []
    for n in range(count):
        kind, flags, off, addr, _, filesz, memsz, align = struct.unpack_from(
            "<IIQQQQQQ", data, start + n * size
        )
        if off + filesz > len(data):
            raise ValueError("ELF segment exceeds file")
        segments.append((kind, off, addr, filesz))
    dynamic = []
    for kind, off, _, filesz in segments:
        if kind == 2:
            if filesz % 16 or filesz > 1048576:
                raise ValueError("invalid ELF dynamic table")
            for index in range(off, off + filesz, 16):
                tag, value = struct.unpack_from("<qQ", data, index)
                if tag == 0:
                    break
                dynamic.append((tag, value))
    if sum(tag == 1 for tag, _ in dynamic) > 128:
        raise ValueError("ELF dependency count limit")
    table = dict(dynamic)
    needed = []
    if any(tag == 1 for tag, _ in dynamic):
        addr, length = table.get(5), table.get(10)
        if addr is None or length is None or length > 1048576:
            raise ValueError("missing/bounded ELF string table required")
        location = next(
            (
                off + addr - vaddr
                for kind, off, vaddr, size in segments
                if kind == 1 and vaddr <= addr and addr + length <= vaddr + size
            ),
            None,
        )
        if location is None:
            raise ValueError("ELF string table mapping absent")
        strings = data[location : location + length]
        for tag, value in dynamic:
            if tag == 1:
                if value >= len(strings) or b"\0" not in strings[value:]:
                    raise ValueError("invalid ELF NEEDED offset")
                name = strings[value:].split(b"\0", 1)[0]
                if len(name) > 512:
                    raise ValueError("ELF dependency name limit")
                needed.append(name.decode("ascii"))
    return {
        "schema": 1,
        "file": str(path),
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
        "elf_type": struct.unpack_from("<H", data, 16)[0],
        "machine": machine,
        "architecture": {183: "aarch64", 62: "x86_64"}.get(machine, "unsupported"),
        "needed": needed,
        "method": "static ELF inspection, not ldd or library execution",
    }
