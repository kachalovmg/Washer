"""DEXP Washer integration."""

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .bridge import bridge_sources
from .const import CONF_BRIDGE, DOMAIN, OPTIONAL_SOURCES, SOURCE_KEYS
from .telemetry import Stage, Telemetry, read_bridge, read_telemetry

PLATFORMS = (Platform.SENSOR, Platform.BINARY_SENSOR)
type WasherConfigEntry = ConfigEntry[DataUpdateCoordinator[Telemetry]]


async def async_setup_entry(hass: HomeAssistant, entry: WasherConfigEntry) -> bool:
    """Track the bridge, with a fallback while the old firmware is installed."""
    registry = er.async_get(hass)
    device_id = entry.data.get(CONF_BRIDGE) or entry.unique_id
    active_id: str | None = None
    page_ids: tuple[str | None, ...] = ()
    legacy_ids: dict[str, str | None] = {}
    unsub_states = None
    confirmed_off = False

    @callback
    def async_untrack() -> None:
        nonlocal unsub_states
        if unsub_states is not None:
            unsub_states()
            unsub_states = None
    confirmed_off = False

    @callback
    def async_source_value(entity_id: str | None) -> str | None:
        state = hass.states.get(entity_id) if entity_id else None
        return state.state if state else None

    @callback
    def async_read() -> Telemetry:
        nonlocal confirmed_off
        if active_id and any(page_ids):
            telemetry = read_bridge(
                async_source_value(active_id),
                tuple(async_source_value(entity_id) for entity_id in page_ids),
            )
            if telemetry.stage == Stage.NO_DATA and confirmed_off:
                return Telemetry(Stage.OFF, None, False)
            confirmed_off = telemetry.stage == Stage.OFF
            return telemetry
        confirmed_off = False
        stage, remaining, uart_active = (
            async_source_value(legacy_ids.get(key)) for key in SOURCE_KEYS
        )
        return read_telemetry(
            uart_active, stage, remaining,
            **{key: async_source_value(legacy_ids.get(key)) for key in OPTIONAL_SOURCES},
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
    def async_refresh(_event: Event[EventStateChangedData] | None = None) -> None:
        telemetry = async_read()
        if coordinator.data != telemetry or not coordinator.last_update_success:
            coordinator.async_set_updated_data(telemetry)

    @callback
    def async_bind_sources(_event: Event | None = None) -> None:
        nonlocal active_id, page_ids, legacy_ids, unsub_states
        new_active_id, new_page_ids = bridge_sources(registry, device_id)
        new_legacy_ids = {
            key: er.async_resolve_entity_id(registry, value)
            for key, value in {
                **{key: entry.data[key] for key in SOURCE_KEYS if key in entry.data},
                **{key: entry.options[key] for key in OPTIONAL_SOURCES if key in entry.options},
            }.items()
        }
        if (new_active_id, new_page_ids, new_legacy_ids) == (active_id, page_ids, legacy_ids):
            return
        async_untrack()
        active_id, page_ids, legacy_ids = new_active_id, new_page_ids, new_legacy_ids
        sources = (active_id, *page_ids) if active_id and any(page_ids) else legacy_ids.values()
        tracked_ids = [entity_id for entity_id in sources if entity_id]
        if tracked_ids:
            unsub_states = async_track_state_change_event(hass, tracked_ids, async_refresh)
        async_refresh()

    entry.async_on_unload(async_untrack)
    entry.async_on_unload(
        hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, async_bind_sources)
    )
    async_bind_sources()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: WasherConfigEntry) -> bool:
    """Unload the washer entities."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
