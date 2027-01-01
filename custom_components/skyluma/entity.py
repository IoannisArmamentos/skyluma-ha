"""Base entity for the SkyLuma integration."""

from typing import override

from homeassistant.core import CALLBACK_TYPE
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity import Entity

from .attribution import Credit
from .const import DOMAIN
from .coordinator import SkyLumaConfigEntry, server_url
from .manager import SkyLumaContext


def device_name(title: str) -> str:
    """Return what the device of a location is called.

    The card and the dashboard leave the first word out.
    """
    return f"SkyLuma {title}"


class SkyLumaEntity(Entity):
    """An entity that shows part of a location's context snapshot."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: SkyLumaConfigEntry, key: str) -> None:
        """Initialize the entity."""
        self._snapshots: SkyLumaContext = entry.runtime_data.context
        self._coordinator = entry.runtime_data.coordinator
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=device_name(entry.title),
            manufacturer="SkyLuma",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=server_url(entry.data) or "https://open-meteo.com",
        )

    @property
    def _credit(self) -> Credit:
        """Return how the source of the data is named here."""
        return Credit(
            direct=self._coordinator.direct, language=self._snapshots.language
        )

    async def async_update(self) -> None:
        """Fetch new data from the source.

        Only the `homeassistant.update_entity` action calls this.
        """
        await self._snapshots.async_request_refresh()

    @override
    async def async_added_to_hass(self) -> None:
        """Write a new state whenever what the entity shows has changed."""
        self.async_on_remove(self._async_follow())

    def _async_follow(self) -> CALLBACK_TYPE:
        """Start following what the entity shows. Returns a function to stop."""
        return self._snapshots.async_add_listener(self.async_write_ha_state)
