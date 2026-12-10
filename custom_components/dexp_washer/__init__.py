"""DEXP Washer integration."""

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import DOMAIN, OPTIONAL_SOURCES, SOURCE_KEYS
from .telemetry import Telemetry, read_telemetry

PLATFORMS = (Platform.SENSOR, Platform.BINARY_SENSOR)
type WasherConfigEntry = ConfigEntry[DataUpdateCoordinator[Telemetry]]


async def async_setup_entry(hass: HomeAssistant, entry: WasherConfigEntry) -> bool:
    """Subscribe to the configured ESPHome sensors."""
    registry = er.async_get(hass)
    source_ids = tuple(
        er.async_resolve_entity_id(registry, entry.data[key]) for key in SOURCE_KEYS
    )

    optional_ids = {
        key: er.async_resolve_entity_id(registry, entry.options[key])
        for key in OPTIONAL_SOURCES
        if key in entry.options
    }

    @callback
    def async_source_value(entity_id: str | None) -> str | None:
        state = hass.states.get(entity_id) if entity_id else None
        return state.state if state else None

    @callback
    def async_read() -> Telemetry:
        stage, remaining, uart_active = (
            async_source_value(entity_id) for entity_id in source_ids
        )
        return read_telemetry(
            uart_active, stage, remaining,
            **{key: async_source_value(entity_id) for key, entity_id in optional_ids.items()},
        )

    async def async_update() -> Telemetry:
        return async_read()

    coordinator = DataUpdateCoordinator[Telemetry](
        hass,
        logging.getLogger(__name__),
        name=DOMAIN,
        config_entry=entry,
        update_method=async_update,
        always_update=False,
    )
    entry.runtime_data = coordinator

    @callback
    def async_refresh(_event: Event[EventStateChangedData]) -> None:
        telemetry = async_read()
        if coordinator.data != telemetry or not coordinator.last_update_success:
            coordinator.async_set_updated_data(telemetry)

    tracked_ids = [entity_id for entity_id in (*source_ids, *optional_ids.values()) if entity_id]
    if tracked_ids:
        entry.async_on_unload(
            async_track_state_change_event(hass, tracked_ids, async_refresh)
        )
    coordinator.async_set_updated_data(async_read())
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: WasherConfigEntry) -> bool:
    """Unload the washer entities."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
