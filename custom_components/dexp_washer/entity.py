"""Entities belonging to the same washer device."""

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from . import WasherConfigEntry
from .const import DOMAIN
from .telemetry import Telemetry


class WasherEntity(CoordinatorEntity[DataUpdateCoordinator[Telemetry]]):
    """Share the washer's identity and telemetry."""

    _attr_has_entity_name = True

    def __init__(self, entry: WasherConfigEntry, key: str) -> None:
        super().__init__(entry.runtime_data)
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="DEXP",
            model="WF-7S1H",
            name=entry.title,
        )

    @property
    def available(self) -> bool:
        """Represent bridge failure separately from UART silence."""
        return super().available and self.coordinator.data.panel_active is not None
