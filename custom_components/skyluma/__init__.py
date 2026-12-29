"""The SkyLuma integration."""

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv, issue_registry as ir
from homeassistant.helpers.typing import ConfigType

from .card import async_load_card, async_serve_card, async_unload_card
from .const import DOMAIN
from .coordinator import SkyLumaConfigEntry, SkyLumaCoordinator, SkyLumaRuntimeData
from .indoor_sensors import async_follow_sensors
from .manager import SENSOR_ISSUES, SkyLumaContext, sensor_issue_id
from .services import async_setup_services
from .store import async_get_store

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SENSOR,
    Platform.WEATHER,
]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Serve the dashboard card and register the actions."""
    await async_serve_card(hass)
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: SkyLumaConfigEntry) -> None:
    """Set up SkyLuma from a config entry."""
    # Before anything can fail: without its code a card on a dashboard is an
    # error, with it the card says that there is no data at the moment.
    await async_load_card(hass)
    # Before anything can fail as well: a sensor renamed while SkyLuma could not be
    # reached must not be lost by the time it can.
    async_follow_sensors(hass, entry)
    coordinator = SkyLumaCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()

    store = async_get_store(hass, entry.entry_id)
    context = SkyLumaContext(hass, entry, coordinator, store, await store.async_load())
    context.async_start()
    entry.async_on_unload(context.async_stop)
    entry.runtime_data = SkyLumaRuntimeData(coordinator=coordinator, context=context)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)


async def async_unload_entry(hass: HomeAssistant, entry: SkyLumaConfigEntry) -> None:
    """Unload a SkyLuma config entry."""
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: SkyLumaConfigEntry) -> None:
    """Delete what was kept for the entry, above all what feedback taught."""
    await async_get_store(hass, entry.entry_id).async_remove()
    ir.async_delete_issue(hass, DOMAIN, f"feedback_storage_{entry.entry_id}")
    for problem in SENSOR_ISSUES:
        ir.async_delete_issue(hass, DOMAIN, sensor_issue_id(problem, entry.entry_id))
    # Not when an entry is unloaded: a page opened during a reload would be
    # without the card until it is loaded again.
    if not hass.config_entries.async_entries(DOMAIN):
        async_unload_card(hass)
