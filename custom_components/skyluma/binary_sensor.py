"""Binary sensors that say whether SkyLuma's endpoints are being reached."""

from typing import Any, override

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import SkyLumaConfigEntry
from .entity import SkyLumaEntity
from .health import Endpoint, data_status, measurements, unusable

# Entities only read what is already known; nothing is fetched per entity.
PARALLEL_UPDATES = 0

CONNECTIONS: dict[Endpoint, BinarySensorEntityDescription] = {
    endpoint: BinarySensorEntityDescription(
        key=f"{endpoint}_connection",
        translation_key=f"{endpoint}_connection",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
    )
    for endpoint in Endpoint
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SkyLumaConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the SkyLuma binary sensors of a config entry."""
    async_add_entities(ConnectionSensor(entry, endpoint) for endpoint in Endpoint)


class ConnectionSensor(SkyLumaEntity, BinarySensorEntity):
    """Whether the last request to one SkyLuma endpoint was answered.

    The state changes only when a request is made: an endpoint that waits for
    its next regular request stays as it is, and one endpoint failing says
    nothing about the other. Whether the values can still be used is a
    different matter and is given as an attribute.
    """

    def __init__(self, entry: SkyLumaConfigEntry, endpoint: Endpoint) -> None:
        """Initialize the binary sensor."""
        self.entity_description = CONNECTIONS[endpoint]
        super().__init__(entry, self.entity_description.key)
        self._endpoint = endpoint

    @property
    @override
    def is_on(self) -> bool | None:
        """Return whether the last request was answered properly."""
        return self._coordinator.endpoints[self._endpoint].connected

    @property
    @override
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return what is being used in place of an answer, and until when."""
        status = self._coordinator.endpoints[self._endpoint]
        values = measurements(self._endpoint, self._snapshots.snapshot.outdoor)
        return {
            "using_cached_data": status.cached,
            "data_status": data_status(values).value,
            "unusable_measurements": unusable(values),
            "retry_at": status.retry_at,
            "last_error": None if status.error is None else status.error.value,
        }
