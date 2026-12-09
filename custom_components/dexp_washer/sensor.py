"""Cycle sensors for DEXP Washer."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import WasherConfigEntry
from .entity import WasherEntity
from .telemetry import Stage


async def async_setup_entry(
    hass: HomeAssistant, entry: WasherConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add the phase and remaining time to the washer."""
    async_add_entities([WasherStage(entry, "stage"), WasherRemaining(entry, "remaining")])


class WasherStage(WasherEntity, SensorEntity):
    """Current cycle phase."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [stage.value for stage in Stage]

    @property
    def native_value(self) -> str | None:
        """Return the current phase key."""
        stage = self.coordinator.data.stage
        return stage.value if stage is not None else None


class WasherRemaining(WasherEntity, SensorEntity):
    """Minutes remaining in the current cycle."""

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES

    @property
    def native_value(self) -> int | None:
        """Return the latest applicable estimate."""
        return self.coordinator.data.remaining
