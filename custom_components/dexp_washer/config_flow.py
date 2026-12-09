"""Set up DEXP Washer through the Home Assistant UI."""

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_NAME
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import EntitySelector, EntitySelectorConfig

from .const import CONF_REMAINING, CONF_STAGE, CONF_UART_ACTIVE, DOMAIN, SOURCE_KEYS

FORM = vol.Schema(
    {
        vol.Required(CONF_NAME, default="DEXP WF-7S1H"): str,
        vol.Required(CONF_STAGE): EntitySelector(
            EntitySelectorConfig(domain="sensor", integration="esphome")
        ),
        vol.Required(CONF_REMAINING): EntitySelector(
            EntitySelectorConfig(domain="sensor", integration="esphome")
        ),
        vol.Required(CONF_UART_ACTIVE): EntitySelector(
            EntitySelectorConfig(domain="binary_sensor", integration="esphome")
        ),
    }
)


class WasherConfigFlow(ConfigFlow, domain=DOMAIN):
    """Select the ESPHome bridge entities."""

    VERSION = 1

    async def async_step_user(self, user_input=None) -> ConfigFlowResult:
        """Create one integration entry per source bridge."""
        errors = {}
        if user_input is not None:
            registry = er.async_get(self.hass)
            stage, remaining, uart = (
                registry.async_get(entity_id) if entity_id is not None else None
                for entity_id in (
                    er.async_resolve_entity_id(registry, user_input[key])
                    for key in SOURCE_KEYS
                )
            )
            if (
                stage is None
                or remaining is None
                or uart is None
                or not stage.device_id
                or not stage.device_id == remaining.device_id == uart.device_id
                or stage.entity_id == remaining.entity_id
                or (stage.domain, remaining.domain, uart.domain)
                != ("sensor", "sensor", "binary_sensor")
                or {stage.platform, remaining.platform, uart.platform} != {"esphome"}
            ):
                errors["base"] = "invalid_sources"
            else:
                await self.async_set_unique_id(stage.device_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input[CONF_NAME],
                    data={
                        CONF_STAGE: stage.id,
                        CONF_REMAINING: remaining.id,
                        CONF_UART_ACTIVE: uart.id,
                    },
                )

        return self.async_show_form(step_id="user", data_schema=FORM, errors=errors)
