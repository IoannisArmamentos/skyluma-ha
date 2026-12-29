"""Button platform for SkyLuma: feedback on ventilation recommendations."""

from typing import override

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import TOO_COLD_KEY
from .coordinator import SkyLumaConfigEntry
from .entity import SkyLumaEntity
from .services import async_rate

# Pressing a button changes local state only; nothing is sent anywhere.
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SkyLumaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the SkyLuma buttons of a config entry."""
    async_add_entities([TooColdButton(entry), ResetAdaptationButton(entry)])


class TooColdButton(SkyLumaEntity, ButtonEntity):
    """Says that following the latest ventilation recommendation was too cold."""

    _attr_translation_key = TOO_COLD_KEY

    def __init__(self, entry: SkyLumaConfigEntry) -> None:
        """Initialize the button."""
        super().__init__(entry, TOO_COLD_KEY)

    @override
    async def async_press(self) -> None:
        """Count the rating, or say why it cannot be counted."""
        await async_rate(self._snapshots)


class ResetAdaptationButton(SkyLumaEntity, ButtonEntity):
    """Restores the configured minimum outdoor temperature."""

    _attr_translation_key = "reset_adaptation"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, entry: SkyLumaConfigEntry) -> None:
        """Initialize the button."""
        super().__init__(entry, "reset_adaptation")

    @override
    async def async_press(self) -> None:
        """Forget what was learned from feedback."""
        await self._snapshots.async_reset_adaptation()
