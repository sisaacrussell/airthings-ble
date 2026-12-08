"""Run in the Home Assistant image with the checkout on PYTHONPATH."""

import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from custom_components.airthings_space_mini import MiniCoordinator
from custom_components.airthings_space_mini.config_flow import mini_title
from custom_components.airthings_space_mini.const import DOMAIN, SERVICE_UUID
from custom_components.airthings_space_mini.reader import AirthingsDeviceType
from custom_components.airthings_space_mini.sensor import SENSORS, MiniSensor
from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.helpers.update_coordinator import UpdateFailed


def advertisement(serial):
    return SimpleNamespace(
        manufacturer_data={820: serial.to_bytes(4, "little")},
        service_uuids=[SERVICE_UUID],
        connectable=True,
    )


class ComponentTest(unittest.IsolatedAsyncioTestCase):
    def test_mini_discovery(self):
        self.assertEqual(
            mini_title(advertisement(3120000001)), "Space CO₂ Mini (000001)"
        )
        self.assertIsNone(mini_title(advertisement(2930000001)))
        passive = advertisement(3120000001)
        passive.connectable = False
        self.assertIsNone(mini_title(passive))

    async def test_read_and_recover(self):
        # Exercise the real HA coordinator with the Bluetooth transport replaced.
        entry = MagicMock()
        entry.data = {"address": "01:02:03:04:05:06"}
        entry.unique_id = entry.data["address"]
        entry.title = "Space CO₂ Mini"
        entry.runtime_data = coordinator = MiniCoordinator(MagicMock(), entry)
        readings = dict(temperature=21.25, humidity=0.0, pressure=None)
        device = SimpleNamespace(
            model=AirthingsDeviceType.SPACE_CO2_MINI, sensors=readings
        )
        coordinator.reader.update_device = AsyncMock(
            side_effect=[TimeoutError(), device]
        )
        with patch(
            "custom_components.airthings_space_mini.bluetooth.async_ble_device_from_address",
            side_effect=[None, object(), object()],
        ) as select:
            for _ in range(2):
                with self.assertRaises(UpdateFailed):
                    await coordinator._async_update_data()
            coordinator.data = await coordinator._async_update_data()
            select.assert_called_with(
                coordinator.hass, entry.unique_id, connectable=True
            )

        sensors = [MiniSensor(entry, description) for description in SENSORS]
        self.assertEqual(
            [sensor.native_value for sensor in sensors], [21.25, 0.0, None]
        )
        self.assertEqual(
            sensors[2].device_class, SensorDeviceClass.ATMOSPHERIC_PRESSURE
        )
        self.assertEqual(len({sensor.unique_id for sensor in sensors}), 3)
        self.assertEqual(
            sensors[0].device_info["identifiers"], {(DOMAIN, entry.unique_id)}
        )
