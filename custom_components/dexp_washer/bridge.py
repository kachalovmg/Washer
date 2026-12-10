"""Locate the generic UART data sources for one ESPHome device."""

from homeassistant.helpers import entity_registry as er

from .const import RAW_PAGE_NAMES, UART_ACTIVE_NAME


def bridge_sources(
    registry: er.EntityRegistry, device_id: str | None
) -> tuple[str | None, tuple[str | None, ...]]:
    """Use firmware names from the registry so user renames are preserved."""
    entries = {
        (entity.domain, entity.original_name_unprefixed or entity.original_name): entity.entity_id
        for entity in er.async_entries_for_device(registry, device_id)
        if entity.platform == "esphome" and not entity.disabled
    } if device_id else {}
    return (
        entries.get(("binary_sensor", UART_ACTIVE_NAME)),
        tuple(entries.get(("sensor", name)) for name in RAW_PAGE_NAMES),
    )
