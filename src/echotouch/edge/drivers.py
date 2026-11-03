"""TI register-level injected HAL. No pin mapping or motor voltage is assumed."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MotorProfile:
    motor_part: str
    evidence: str
    rated_register: int
    clamp_register: int
    verified: bool = False

    def validate(self):
        if (
            self.verified is not True
            or not self.motor_part
            or not self.evidence
            or type(self.rated_register) is not int
            or type(self.clamp_register) is not int
            or not 1 <= self.rated_register <= 255
            or not 1 <= self.clamp_register <= 255
        ):
            raise ValueError("verified motor voltage/clamp profile required")


class DRV2605Array:
    """bus.write(addr, bytes), bus.read_register(addr,reg); enable(False) hard-disables.

    The caller must wire/validate the independent EN shutdown path. I2C alone cannot
    guarantee off after a stuck bus. TI RTP signed mode; amplitude is a register code,
    not measured motor acceleration. Each operation deselects all mux channels.
    """

    def __init__(self, bus, enable, profiles, mux_address=0x70, *, electrical_approval=False):
        if mux_address not in range(0x70, 0x78) or len(profiles) != 4:
            raise ValueError("mux/profile count")
        self.bus, self.enable, self.profiles = bus, enable, profiles
        self.address, self.ready, self.fault = mux_address, False, None
        self.electrical_approval = electrical_approval is True
        self.enable(False)

    def select(self, channel):
        self.bus.write(self.address, bytes([1 << channel]))

    def register(self, register, value):
        self.bus.write(0x5A, bytes([register, value]))

    def initialize(self):
        self.enable(False)
        if not self.electrical_approval:
            raise RuntimeError("EN transient behavior and electrical configuration unverified")
        for profile in self.profiles:
            profile.validate()
        try:
            self.enable(True)  # EN needed for communication; startup pins must be safe
            for channel, profile in enumerate(self.profiles):
                self.select(channel)
                if self.bus.read_register(0x5A, 0x00) >> 5 != 7:
                    raise OSError("unexpected DRV2605L device ID")
                self.register(0x01, 0x40)  # standby
                self.register(0x02, 0)  # RTP zero before leaving standby
                self.register(0x16, profile.rated_register)
                self.register(0x17, profile.clamp_register)
                feedback = self.bus.read_register(0x5A, 0x1A)
                self.register(0x1A, feedback & 0x7F)  # ERM, preserve calibration/gain
                control3 = self.bus.read_register(0x5A, 0x1D)
                self.register(0x1D, (control3 | 0x20) & ~0x08)  # ERM open loop, signed RTP
                self.register(0x01, 0x05)  # RTP, exit standby only at zero output
                if self.bus.read_register(0x5A, 0x00) & 3:
                    raise OSError("overcurrent/overtemperature status")
                self.bus.write(self.address, b"\x00")
            self.ready = True
        except Exception as exc:
            self.ready, self.fault = False, str(exc)
            raise
        finally:
            self.enable(False)

    def apply(self, mask, amplitude):
        if (
            type(mask) is not int
            or type(amplitude) is not int
            or mask not in range(16)
            or not 0 <= amplitude <= 102
        ):
            self.enable(False)
            return 0
        if not self.ready:
            self.enable(False)
            return 0
        self.enable(False)
        try:
            # EN is required for bus transfers. Old levels must be cleared before enabling
            # a real shared EN. Consequently board must supply per-driver shutdown or a
            # validated zero-on-enable design; final physical wiring remains blocked.
            self.enable(True)
            for channel in range(4):
                self.select(channel)
                self.register(0x02, amplitude if mask & (1 << channel) else 0)
                if self.bus.read_register(0x5A, 0x00) & 3:
                    raise OSError("driver fault")
                self.bus.write(self.address, b"\x00")
            if not mask:
                self.enable(False)
            return 1
        except Exception as exc:
            self.fault, self.ready = str(exc), False
            self.enable(False)
            return 0
