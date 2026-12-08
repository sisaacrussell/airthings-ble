"""Home Assistant integration for the Airthings Space CO₂ Mini."""

import logging
from datetime import timedelta

from bleak import BleakError
from homeassistant.components import bluetooth
from homeassistant.const import CONF_ADDRESS, Platform
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN
from .reader import (
    AirthingsBluetoothDeviceData,
    AirthingsDeviceType,
    DisconnectedError,
    UnsupportedDeviceError,
)

_LOGGER = logging.getLogger(__name__)
PLATFORMS = [Platform.SENSOR]


class MiniCoordinator(DataUpdateCoordinator):
    """Poll one Mini through Home Assistant's connectable Bluetooth sources."""

    def __init__(self, hass, entry):
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(minutes=5),
        )
        self.address = entry.data[CONF_ADDRESS]
        self.reader = AirthingsBluetoothDeviceData(logger=_LOGGER, max_attempts=1)

    async def _async_update_data(self):
        device = bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )
        if device is None:
            raise UpdateFailed("No connectable Bluetooth source sees the Mini")
        try:
            reading = await self.reader.update_device(device)
        except (
            BleakError,
            DisconnectedError,
            UnsupportedDeviceError,
            TimeoutError,
        ) as err:
            raise UpdateFailed(f"Bluetooth read failed: {err}") from err
        if reading.model != AirthingsDeviceType.SPACE_CO2_MINI:
            raise UpdateFailed("The device does not report Model 3120")
        if not any(value is not None for value in reading.sensors.values()):
            raise UpdateFailed("The Mini returned no measurements")
        return reading.sensors


async def async_setup_entry(hass, entry):
    """Load the sensor platform after the first successful Bluetooth read."""
    coordinator = MiniCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    """Remove the sensors and stop their polling subscriptions."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
