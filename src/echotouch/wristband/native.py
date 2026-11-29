"""Actual native MCU decision core with an injected, nonphysical motor HAL."""

import ctypes
from pathlib import Path

from echotouch.wristband.protocol import SIZE


class NativeController:
    CALLBACK = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_uint8))

    def __init__(
        self,
        library: Path,
        drive=None,
        *,
        device=123,
        boot=1,
        dry_run=True,
        ready=False,
        latched=False,
        persistence_valid=True,
        persist=None,
    ):
        self.changes = []
        self.lib = ctypes.CDLL(str(library))
        self.persisted = bool(latched)
        self.persist_type = ctypes.CFUNCTYPE(ctypes.c_int)

        def save_latch():
            self.persisted = True
            return 1

        self.persist_callback = self.persist_type(persist or save_latch)
        self.callback = self.CALLBACK(
            drive or (lambda amps: self.changes.append(tuple(amps[i] for i in range(4))) or 1)
        )
        self.lib.wristband_new.argtypes = [
            self.CALLBACK,
            self.persist_type,
            ctypes.c_uint32,
            ctypes.c_uint64,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
        ]
        self.lib.wristband_new.restype = ctypes.c_void_p
        self.ptr = self.lib.wristband_new(
            self.callback,
            self.persist_callback,
            device,
            boot,
            dry_run,
            ready,
            latched,
            persistence_valid,
        )
        signatures = {
            "delete": [],
            "tick": [ctypes.c_uint32],
            "mask": [],
            "state": [],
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
            getattr(self.lib, "wristband_" + name).argtypes = [ctypes.c_void_p, *args]

    def _alive(self):
        if not self.ptr:
            raise ConnectionError("native controller closed")

    def exchange(self, data, now, *, authorized=True):
        self._alive()
        out = ctypes.create_string_buffer(SIZE)
        self.lib.wristband_command(self.ptr, data, len(data), now, authorized, out)
        return bytes(out.raw)

    def tick(self, now):
        self._alive()
        self.lib.wristband_tick(self.ptr, now)

    def controls(self, first, second, now):
        self._alive()
        self.lib.wristband_controls(self.ptr, first, second, now)

    def button(self, now):
        self._alive()
        out = ctypes.create_string_buffer(SIZE)
        return bytes(out.raw) if self.lib.wristband_button(self.ptr, now, out) else None

    def fault_event(self, now):
        self._alive()
        out = ctypes.create_string_buffer(SIZE)
        return bytes(out.raw) if self.lib.wristband_fault_event(self.ptr, now, out) else None

    def disconnect(self):
        if self.ptr:
            self.lib.wristband_disconnect(self.ptr)

    def fault(self):
        self._alive()
        self.lib.wristband_fault(self.ptr)

    @property
    def mask(self):
        return self.lib.wristband_mask(self.ptr) if self.ptr else 0

    def close(self):
        if self.ptr:
            self.lib.wristband_delete(self.ptr)
            self.ptr = None
