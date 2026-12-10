"""Select one ESPHome bridge for DEXP Washer."""

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import DeviceSelector, DeviceSelectorConfig

from .bridge import bridge_sources
from .const import CONF_BRIDGE, DOMAIN


class WasherConfigFlow(ConfigFlow, domain=DOMAIN):
    """Create one entry per compatible bridge."""

    VERSION = 1

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        errors = {}
        if user_input is not None:
            device_id = user_input[CONF_BRIDGE]
            active, pages = bridge_sources(er.async_get(self.hass), device_id)
            if not active or not all(pages):
                errors[CONF_BRIDGE] = "invalid_bridge"
            else:
                await self.async_set_unique_id(device_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="DEXP WF-7S1H", data={CONF_BRIDGE: device_id}
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_BRIDGE): DeviceSelector(
                    DeviceSelectorConfig(integration="esphome")
                )
            }),
            errors=errors,
        )
