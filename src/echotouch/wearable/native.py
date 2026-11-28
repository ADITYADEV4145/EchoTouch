"""Actual native MCU decision core with an injected, nonphysical motor HAL."""

import ctypes
from pathlib import Path

from echotouch.wearable.protocol import SIZE


class NativeController:
    CALLBACK = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_uint8, ctypes.c_uint8)

    def __init__(self, library: Path, drive=None, *, device=123, boot=1, dry_run=True, ready=False):
        self.changes = []
        self.lib = ctypes.CDLL(str(library))
        self.callback = self.CALLBACK(drive or (lambda m, a: self.changes.append((m, a)) or 1))
        self.lib.wearable_new.argtypes = [
            self.CALLBACK,
            ctypes.c_uint32,
            ctypes.c_uint64,
            ctypes.c_int,
            ctypes.c_int,
        ]
        self.lib.wearable_new.restype = ctypes.c_void_p
        self.ptr = self.lib.wearable_new(self.callback, device, boot, dry_run, ready)
        signatures = {
            "delete": [],
            "tick": [ctypes.c_uint32],
            "mask": [],
            "disconnect": [],
            "fault": [],
            "controls": [ctypes.c_int, ctypes.c_int, ctypes.c_uint32],
            "button": [ctypes.c_uint32, ctypes.c_void_p],
            "fault_event": [ctypes.c_uint32, ctypes.c_void_p],
            "command": [
                ctypes.c_void_p,
                ctypes.c_int,
                ctypes.c_uint32,
                ctypes.c_int,
                ctypes.c_void_p,
            ],
        }
        for name, args in signatures.items():
            getattr(self.lib, "wearable_" + name).argtypes = [ctypes.c_void_p, *args]

    def _alive(self):
        if not self.ptr:
            raise ConnectionError("native controller closed")

    def exchange(self, data, now, *, authorized=True):
        self._alive()
        out = ctypes.create_string_buffer(SIZE)
        self.lib.wearable_command(self.ptr, data, len(data), now, authorized, out)
        return bytes(out.raw)

    def tick(self, now):
        self._alive()
        self.lib.wearable_tick(self.ptr, now)

    def controls(self, first, second, now):
        self._alive()
        self.lib.wearable_controls(self.ptr, first, second, now)

    def button(self, now):
        self._alive()
        out = ctypes.create_string_buffer(SIZE)
        return bytes(out.raw) if self.lib.wearable_button(self.ptr, now, out) else None

    def fault_event(self, now):
        self._alive()
        out = ctypes.create_string_buffer(SIZE)
        return bytes(out.raw) if self.lib.wearable_fault_event(self.ptr, now, out) else None

    def disconnect(self):
        if self.ptr:
            self.lib.wearable_disconnect(self.ptr)

    def fault(self):
        self._alive()
        self.lib.wearable_fault(self.ptr)

    @property
    def mask(self):
        return self.lib.wearable_mask(self.ptr) if self.ptr else 0

    def close(self):
        if self.ptr:
            self.lib.wearable_delete(self.ptr)
            self.ptr = None
