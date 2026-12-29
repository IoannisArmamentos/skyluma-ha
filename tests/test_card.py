"""The dashboard card: how the integration serves it, and the tests of its code."""

from http import HTTPStatus
import os
from pathlib import Path
import shutil
import subprocess
from typing import Any

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.card import CARD_PATH, CARD_URL
from custom_components.skyluma.const import DOMAIN

from .conftest import ENVIRONMENT_URL, WEATHER_URL, make_entry, setup_integration


def card_urls(hass: HomeAssistant) -> list[str]:
    """Return the addresses of the card that pages are told to load."""
    return [url for url in hass.data[DATA_EXTRA_MODULE_URL].urls if CARD_URL in url]


async def test_the_card_is_served_and_loaded(
    hass: HomeAssistant,
    hass_client_no_auth: Any,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)

    version = (await async_get_integration(hass, DOMAIN)).version
    assert card_urls(hass) == [f"{CARD_URL}?v={version}"]

    # A page loads its scripts without signing in.
    client = await hass_client_no_auth()
    response = await client.get(card_urls(hass)[0])
    assert response.status == HTTPStatus.OK
    assert "javascript" in response.headers["Content-Type"]
    assert await response.read() == CARD_PATH.read_bytes()


@pytest.mark.parametrize("name", ["openweather-logo", "openweather-logo-negative"])
async def test_the_logos_are_served(
    hass: HomeAssistant,
    hass_client_no_auth: Any,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    name: str,
) -> None:
    await setup_integration(hass, mock_config_entry)
    client = await hass_client_no_auth()
    response = await client.get(f"/skyluma_card/{name}.png")
    assert response.status == HTTPStatus.OK
    assert response.headers["Content-Type"] == "image/png"
    # Only files are given out, not what there is.
    folder = await client.get("/skyluma_card/")
    assert folder.status in (HTTPStatus.FORBIDDEN, HTTPStatus.NOT_FOUND)


async def test_the_card_is_loaded_while_the_source_is_down(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    aioclient_mock.get(ENVIRONMENT_URL, status=503)
    aioclient_mock.get(WEATHER_URL, status=503)
    mock_config_entry.add_to_hass(hass)

    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY
    assert len(card_urls(hass)) == 1


async def test_the_card_stays_loaded_until_the_last_location_is_removed(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    first, second = make_entry(), make_entry()
    await setup_integration(hass, first)
    await setup_integration(hass, second)
    assert len(card_urls(hass)) == 1

    assert await hass.config_entries.async_reload(first.entry_id)
    assert await hass.config_entries.async_unload(first.entry_id)
    assert len(card_urls(hass)) == 1

    await hass.config_entries.async_remove(first.entry_id)
    assert len(card_urls(hass)) == 1
    await hass.config_entries.async_remove(second.entry_id)
    assert card_urls(hass) == []

    # A location that is added later brings it back.
    await setup_integration(hass, make_entry())
    assert len(card_urls(hass)) == 1


async def test_a_location_that_was_never_set_up_can_be_removed(
    hass: HomeAssistant,
) -> None:
    entry = MockConfigEntry(domain=DOMAIN, disabled_by=ConfigEntryDisabler.USER)
    entry.add_to_hass(hass)

    result = await hass.config_entries.async_remove(entry.entry_id)

    assert result == {"require_restart": False}


def test_the_code_of_the_card() -> None:
    """Run tests/frontend with Node, which GitHub's runners have."""
    node = shutil.which("node")
    if node is None:
        if os.environ.get("CI"):
            pytest.fail("Node is needed for the tests of the card")
        pytest.skip("Node is not installed")
    tests = Path(__file__).parent / "frontend" / "card.test.mjs"
    result = subprocess.run(  # noqa: S603 - a fixed command
        [node, "--test", str(tests)],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
