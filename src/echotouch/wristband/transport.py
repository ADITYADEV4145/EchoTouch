"""Version4 framing over the existing bounded serial and authenticated BLE adapters."""

from echotouch.wearable.transport import BleLink as BaseBleLink
from echotouch.wearable.transport import SerialLink as BaseSerialLink
from echotouch.wristband.protocol import (
    BUTTON_UUID,
    COMMAND_UUID,
    SERVICE,
    STATUS_UUID,
    BleFragments,
    Framer,
)


class SerialLink(BaseSerialLink):
    def __init__(self, port):
        super().__init__(port, framer=Framer())


class BleLink(BaseBleLink):
    service_uuid, command_uuid, status_uuid, button_uuid = (
        SERVICE,
        COMMAND_UUID,
        STATUS_UUID,
        BUTTON_UUID,
    )
    fragment_type = BleFragments
