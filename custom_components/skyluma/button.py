"""Button platform for SkyLuma: feedback on ventilation recommendations."""

from typing import override

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .adaptation import FeedbackError
from .const import DOMAIN
from .coordinator import SkyLumaConfigEntry
from .entity import SkyLumaEntity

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

    _attr_translation_key = "too_cold"

    def __init__(self, entry: SkyLumaConfigEntry) -> None:
        """Initialize the button."""
        super().__init__(entry, "too_cold")

    @override
    async def async_press(self) -> None:
        """Count the rating, or say why it cannot be counted."""
        try:
            await self._snapshots.async_submit_too_cold()
        except FeedbackError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key=f"feedback_{err.problem}",
            ) from err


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
