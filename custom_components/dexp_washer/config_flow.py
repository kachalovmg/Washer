"""Set up DEXP Washer through the Home Assistant UI."""

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlowWithReload
from homeassistant.core import callback
from homeassistant.const import CONF_NAME
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import EntitySelector, EntitySelectorConfig

from .const import CONF_REMAINING, CONF_STAGE, CONF_UART_ACTIVE, DOMAIN, OPTIONAL_SOURCES, SOURCE_KEYS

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


    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlowWithReload:
        """Configure optional sensors once the bridge firmware provides them."""
        return WasherOptionsFlow()


class WasherOptionsFlow(OptionsFlowWithReload):
    """Select additional DP sensors from the existing ESPHome bridge."""

    async def async_step_init(self, user_input=None) -> ConfigFlowResult:
        registry = er.async_get(self.hass)
        required_ids = {
            er.async_resolve_entity_id(registry, self.config_entry.data[key])
            for key in SOURCE_KEYS
        }
        stage_id = er.async_resolve_entity_id(registry, self.config_entry.data[CONF_STAGE])
        stage = registry.async_get(stage_id) if stage_id else None
        errors = {}
        if user_input is not None:
            options = {}
            used_ids = required_ids.copy()
            for key, value in user_input.items():
                entity_id = er.async_resolve_entity_id(registry, value)
                entity = registry.async_get(entity_id) if entity_id else None
                if (
                    not entity or not stage or not stage.device_id
                    or entity.device_id != stage.device_id
                    or entity.platform != "esphome" or entity.domain != "sensor"
                    or entity_id in used_ids
                ):
                    errors[key] = "invalid_optional_source"
                else:
                    options[key] = entity.id
                    used_ids.add(entity_id)
            if not errors:
                return self.async_create_entry(title="", data=options)

        candidates = [
            entity.entity_id
            for entity in er.async_entries_for_device(registry, stage.device_id)
            if entity.platform == "esphome" and entity.domain == "sensor"
            and entity.entity_id not in required_ids
        ] if stage and stage.device_id else []
        schema = vol.Schema({
            vol.Optional(key): EntitySelector(EntitySelectorConfig(
                domain="sensor", integration="esphome",
                include_entities=candidates,
            ))
            for key in OPTIONAL_SOURCES
        })
        values = user_input if user_input is not None else self.config_entry.options
        suggested = {
            key: entity_id
            for key in OPTIONAL_SOURCES
            if (value := values.get(key))
            and (entity_id := er.async_resolve_entity_id(registry, value))
        }
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(schema, suggested),
            errors=errors,
        )
