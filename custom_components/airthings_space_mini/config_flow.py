"""Set up a Model 312 discovered through a connectable Bluetooth source."""

import probatio
from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigFlow
from homeassistant.const import CONF_ADDRESS

from .const import DOMAIN, MANUFACTURER_ID, SERVICE_UUID
from .reader import AirthingsDeviceType, parse_advertisement_data


def mini_title(info):
    """Identify the Mini without opening connections to other Airthings devices."""
    if not info.connectable or SERVICE_UUID not in info.service_uuids:
        return None
    advertisement = parse_advertisement_data(
        info.manufacturer_data.get(MANUFACTURER_ID)
    )
    if (
        advertisement is None
        or advertisement.model != AirthingsDeviceType.SPACE_CO2_MINI
    ):
        return None
    return f"Space CO₂ Mini ({advertisement.serial_number[-6:]})"


class SpaceMiniConfigFlow(ConfigFlow, domain=DOMAIN):
    """Choose a Mini from Bluetooth discovery."""

    VERSION = 1

    async def async_step_bluetooth(self, discovery_info):
        title = mini_title(discovery_info)
        if title is None:
            return self.async_abort(reason="unsupported_device")
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        self.context["title_placeholders"] = {"name": title}
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input=None):
        self._abort_if_unique_id_configured()
        if user_input is None:
            return self.async_show_form(
                step_id="confirm",
                data_schema=probatio.Schema({}),
                description_placeholders=self.context["title_placeholders"],
            )
        return self.async_create_entry(
            title=self.context["title_placeholders"]["name"],
            data={CONF_ADDRESS: self.unique_id},
        )

    async def async_step_user(self, user_input=None):
        configured = self._async_current_ids()
        choices = {
            info.address: title
            for info in bluetooth.async_discovered_service_info(
                self.hass, connectable=True
            )
            if info.address not in configured and (title := mini_title(info))
        }
        if not choices:
            return self.async_abort(reason="no_devices_found")
        if user_input is not None and (address := user_input[CONF_ADDRESS]) in choices:
            await self.async_set_unique_id(address, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=choices[address], data={CONF_ADDRESS: address}
            )
        return self.async_show_form(
            step_id="user",
            data_schema=probatio.Schema(
                {probatio.Required(CONF_ADDRESS): probatio.In(choices)}
            ),
        )
