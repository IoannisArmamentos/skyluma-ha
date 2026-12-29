"""Serving the SkyLuma dashboard card to Home Assistant's frontend.

The card is a part of the integration, so both always have the same version
and nothing has to be installed or added as a dashboard resource.
"""

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url, remove_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback
from homeassistant.loader import async_get_integration
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN

CARD_PATH = Path(__file__).parent / "www" / "skyluma-card.js"
# The logos beside the card have the same address with their own name.
FOLDER_URL = "/skyluma_card"
CARD_URL = f"{FOLDER_URL}/{CARD_PATH.name}"

_LOADED: HassKey[str] = HassKey(f"{DOMAIN}_card")


async def async_serve_card(hass: HomeAssistant) -> None:
    """Make the files available. A path cannot be taken back, so once per run."""
    await hass.http.async_register_static_paths(
        [StaticPathConfig(FOLDER_URL, str(CARD_PATH.parent), cache_headers=False)]
    )


async def async_load_card(hass: HomeAssistant) -> None:
    """Have every page of the frontend load the card."""
    if _LOADED in hass.data:
        return
    # Browsers fetch the file again when the version in its address is new.
    version = (await async_get_integration(hass, DOMAIN)).version
    hass.data[_LOADED] = url = f"{CARD_URL}?v={version}"
    add_extra_js_url(hass, url)


@callback
def async_unload_card(hass: HomeAssistant) -> None:
    """Stop loading the card."""
    if (url := hass.data.pop(_LOADED, None)) is not None:
        remove_extra_js_url(hass, url)
