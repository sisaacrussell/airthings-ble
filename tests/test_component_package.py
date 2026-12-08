"""Exercise the Bluetooth reader exactly as installed by the Marketplace."""

import importlib
import json
import logging
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from fakes import FakeClient, atom_service, ble_device, device_info_gatt

COMPONENT = (
    Path(__file__).resolve().parents[1] / "custom_components" / "airthings_space_mini"
)


@pytest.mark.asyncio
async def test_packaged_reader(monkeypatch):
    manifest = json.loads((COMPONENT / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["domain"] == COMPONENT.name
    assert manifest["config_flow"]
    assert not any("airthings-ble" in item for item in manifest["requirements"])

    monkeypatch.syspath_prepend(str(COMPONENT))
    reader = importlib.import_module("reader")
    parser = importlib.import_module("reader.parser")
    assert reader.AirthingsBluetoothDeviceData.__module__ == "reader.parser"
    fake = FakeClient(
        device_info_gatt("3120", "T-SUB-1.7.0-master+0"),
        [atom_service()],
        atom_resources={"3303/0/5700": 29465, "3304/0/5700": 0, "3323/0/5700": 6400000},
    )

    async def connect(*args, **kwargs):
        fake.disconnected_callback = kwargs["disconnected_callback"]
        return fake

    monkeypatch.setattr(parser, "establish_connection", AsyncMock(side_effect=connect))
    device = await reader.AirthingsBluetoothDeviceData(
        logging.getLogger(__name__)
    ).update_device(ble_device())
    assert device.model is reader.AirthingsDeviceType.SPACE_CO2_MINI
    assert device.sensors == {"temperature": 21.5, "humidity": 0, "pressure": 1000}
    assert fake.disconnected and not fake.notifying
