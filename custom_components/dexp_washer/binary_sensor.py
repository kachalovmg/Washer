"""Binary sensors for DEXP Washer."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import WasherConfigEntry
from .entity import WasherEntity
from .telemetry import Stage


async def async_setup_entry(
    hass: HomeAssistant, entry: WasherConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add the completion and panel activity indicators."""
    async_add_entities(
        [
            WasherCycleFinished(entry, "cycle_finished"),
            WasherPanelActive(entry, "panel_active"),
            WasherMute(entry, "mute"),
            WasherChildLock(entry, "child_lock"),
        ]
    )


class WasherPanelActive(WasherEntity, BinarySensorEntity):
    """Indicate whether the ESPHome bridge is receiving washer traffic."""

    _attr_icon = "mdi:connection"

    @property
    def is_on(self) -> bool | None:
        """Return the observed UART activity."""
        return self.coordinator.data.panel_active


class WasherCycleFinished(WasherEntity, BinarySensorEntity):
    """Indicate the confirmed endpoint of the cycle."""

    _attr_icon = "mdi:check-circle-outline"

    @property
    def is_on(self) -> bool | None:
        """Return whether the current phase confirms completion."""
        stage = self.coordinator.data.stage
        if stage in (None, Stage.NO_DATA, Stage.UNKNOWN_STAGE):
            return None
        return stage == Stage.FINISHED


class WasherMute(WasherEntity, BinarySensorEntity):
    """Report the washer's mute setting."""

    _attr_icon = "mdi:volume-off"

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.mute


class WasherChildLock(WasherEntity, BinarySensorEntity):
    """Report the child lock setting."""

    _attr_icon = "mdi:lock-outline"

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.child_lock
