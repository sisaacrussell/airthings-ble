from enum import StrEnum

import cbor2
from airthings_ble.const import ATOM_HUMIDITY, ATOM_PRESSURE, ATOM_TEMPERATURE


class AtomRequestPath(StrEnum):
    """Request paths for Airthings BLE Atom API"""

    LATEST_VALUES = "29999/0/31012"
    CONNECTIVITY_MODE = "17/0/31100"
    TEMPERATURE = "3303/0/5700"
    HUMIDITY = "3304/0/5700"
    PRESSURE = "3323/0/5700"

    def as_cbor(self) -> bytes:
        """Get URL as bytes"""
        return cbor2.dumps(self.value)

    def as_bytes(self) -> bytes:
        """Get URL as bytes"""
        return bytes(self.value, "utf-8")


SPACE_CO2_MINI_RESOURCES = {
    AtomRequestPath.TEMPERATURE: ATOM_TEMPERATURE,
    AtomRequestPath.HUMIDITY: ATOM_HUMIDITY,
    AtomRequestPath.PRESSURE: ATOM_PRESSURE,
}
