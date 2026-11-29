"""Reuse the one-in-flight host with explicit version4 policy."""

from echotouch.wearable.host import Host as BaseHost
from echotouch.wristband.protocol import PATTERNS, Op, Packet


class Host(BaseHost):
    packet_type = Packet
    patterns = PATTERNS
    firmware_id = 1500
    status_state_limit = 6
    stop_ops = (Op.STOP_ALL, Op.DISABLE_OUTPUT)

    def receive(self, data, now):
        try:
            packet = Packet.unpack(data)
        except ValueError:
            self.fail("invalid_response")
            raise
        if packet.op == Op.WATCHDOG_EXPIRED:
            self.fail("mcu_watchdog_expired")
            raise ConnectionError("MCU watchdog expired")
        return super().receive(data, now)
