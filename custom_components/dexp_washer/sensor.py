"""Cycle sensors for DEXP Washer."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import WasherConfigEntry
from .entity import WasherEntity
from .telemetry import PROGRAMS, Stage


async def async_setup_entry(
    hass: HomeAssistant, entry: WasherConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add the phase and remaining time to the washer."""
    async_add_entities([
        WasherStage(entry, "stage"), WasherRemaining(entry, "remaining"),
        WasherProgram(entry, "program"), WasherTemperature(entry, "temperature"),
        WasherSpinSpeed(entry, "spin_speed"),
    ])


class WasherStage(WasherEntity, SensorEntity):
    """Current cycle phase."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [stage.value for stage in Stage]

    @property
    def icon(self) -> str:
        """Show the current phase at a glance."""
        return {
            Stage.RINSING: "mdi:waves",
            Stage.SPINNING: "mdi:rotate-right",
            Stage.DRAINING: "mdi:water-pump",
            Stage.PAUSED: "mdi:pause-circle-outline",
            Stage.FINISHED: "mdi:check-circle-outline",
            Stage.NO_DATA: "mdi:washing-machine-off",
            Stage.OFF: "mdi:washing-machine-off",
        }.get(self.coordinator.data.stage, "mdi:washing-machine")

    @property
    def native_value(self) -> str | None:
        """Return the current phase key."""
        stage = self.coordinator.data.stage
        return stage.value if stage is not None else None


class WasherRemaining(WasherEntity, SensorEntity):
    """Minutes remaining in the current cycle."""

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_icon = "mdi:timer-outline"

    @property
    def native_value(self) -> int | None:
        """Return the latest applicable estimate."""
        return self.coordinator.data.remaining


class WasherProgram(WasherEntity, SensorEntity):
    """Selected program reported by the washer."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [*PROGRAMS.values(), "unknown_program"]
    _attr_icon = "mdi:tshirt-crew-outline"

    @property
    def native_value(self) -> str | None:
        return self.coordinator.data.program


class WasherTemperature(WasherEntity, SensorEntity):
    """Selected wash temperature."""

    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS

    @property
    def native_value(self) -> int | None:
        return self.coordinator.data.temperature


class WasherSpinSpeed(WasherEntity, SensorEntity):
    """Selected spin speed."""

    _attr_native_unit_of_measurement = "rpm"
    _attr_icon = "mdi:speedometer"

    @property
    def native_value(self) -> int | None:
        return self.coordinator.data.spin_speed
