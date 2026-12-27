"""Local storage of what the integration learned from feedback."""

import asyncio
from typing import Any

from homeassistant.core import CoreState, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.util.hass_dict import HassKey

from .adaptation import AdaptationState
from .const import DOMAIN, LOGGER

STORAGE_VERSION = 1

_STORES: HassKey[dict[str, AdaptationStore]] = HassKey(f"{DOMAIN}_stores")


@callback
def async_get_store(hass: HomeAssistant, entry_id: str) -> AdaptationStore:
    """Return the storage of a config entry, always the same object for an entry.

    A write can still be under way when the entry is reloaded or removed. With
    one object, and so one lock, loading and removing wait for that write.
    """
    stores = hass.data.setdefault(_STORES, {})
    if entry_id not in stores:
        stores[entry_id] = AdaptationStore(hass, entry_id)
    return stores[entry_id]


class AdaptationStore:
    """Keeps the adaptation state of one config entry in Home Assistant's storage.

    The state never leaves this Home Assistant instance. Use `async_get_store`
    to obtain it.
    """

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """Initialize the storage of a config entry."""
        self._hass = hass
        self._entry_id = entry_id
        self._key = f"{DOMAIN}.{entry_id}"
        self._store = self._open(self._key)
        self._lock = asyncio.Lock()
        # True while something is stored that could not be read. It is then
        # left alone until the user decides to start again.
        self.unreadable = False
        self._removed = False

    def _open(self, key: str) -> Store[dict[str, Any]]:
        return Store(self._hass, STORAGE_VERSION, key)

    async def async_load(self) -> AdaptationState:
        """Return the stored state, or as much of it as can be trusted."""
        async with self._lock:
            return await self._async_load()

    async def _async_load(self) -> AdaptationState:
        self.unreadable = False
        try:
            data = await self._store.async_load()
        except (HomeAssistantError, KeyError, TypeError) as err:
            # Among others a file written by a newer version, or one without
            # the frame Home Assistant puts around stored data. Home Assistant
            # itself moves a file aside that is not JSON at all.
            LOGGER.error(
                "What was learned from feedback could not be read and is left "
                "untouched; feedback is not saved until it is reset: %s",
                err,
            )
            self.unreadable = True
            return AdaptationState()
        if data is None:
            return AdaptationState()
        try:
            return AdaptationState.from_dict(data)
        except ValueError as err:
            state = AdaptationState.salvage(data)
            copy = f"{self._key}.damaged"
            await self._open(copy).async_save({"data": data})
            LOGGER.warning(
                "What was learned from feedback is partly damaged (%s). "
                "Continuing with a learned adjustment of %s °C and %s ratings; "
                "the damaged data is kept in .storage/%s",
                err,
                state.adjustment,
                state.ratings,
                copy,
            )
            return state

    async def async_save(
        self, state: AdaptationState, *, overwrite: bool = False
    ) -> bool:
        """Write the state and return whether it is in storage afterwards.

        Something stored that could not be read is only replaced with
        `overwrite`.
        """
        if self.unreadable and not overwrite:
            return False
        data = state.as_dict()
        async with self._lock:
            if self._removed:
                return False
            await self._store.async_save(data)
            if self._hass.state is CoreState.stopping:
                # Home Assistant writes it with everything else as it stops.
                return True
            # Home Assistant logs a failed write but does not report it, so
            # read back what is in storage now.
            try:
                written = await self._open(self._key).async_load()
            except HomeAssistantError, KeyError, TypeError:
                return False
        if written != data:
            return False
        self.unreadable = False
        return True

    async def async_remove(self) -> None:
        """Delete everything stored for the config entry, for good.

        A write under way is finished first, and later ones are refused.
        """
        self._removed = True
        async with self._lock:
            await self._store.async_remove()
            await self._open(f"{self._key}.damaged").async_remove()
        self._hass.data.get(_STORES, {}).pop(self._entry_id, None)
