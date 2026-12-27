"""Tests for what the diagnostics say about the further sensors."""

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.diagnostics import REDACTED
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.diagnostics import async_get_config_entry_diagnostics

from .conftest import URL, advance, setup_integration
from .inventory import READINGS
from .test_weather import START, Server
from .weather_data import HOUR, without_pollen

pytestmark = pytest.mark.usefixtures("recorded_time")

POLLEN = [key for key in READINGS if key.startswith("pollen_")]


@pytest.fixture
def server(aioclient_mock: AiohttpClientMocker) -> Server:
    """Return a server with full answers from 12:00."""
    return Server(aioclient_mock)


async def test_diagnostics_say_what_each_sensor_has(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    assert server.environment is not None
    assert server.weather is not None
    without_pollen(server.environment)
    for entry in (server.environment["current"], *server.environment["hourly"]):
        entry["ozone"] = None
        entry["usAqi"] = "forty"
    server.weather["capabilities"] = {"supportsSolarRadiation": False}
    for entry in server.weather["hourly"]:
        entry["solarRadiation"] = None
    server.serve()
    await setup_integration(hass, mock_config_entry)

    diagnostics = await async_get_config_entry_diagnostics(hass, mock_config_entry)

    assert diagnostics["skyluma"]["uv_status"] == "available"
    assert diagnostics["skyluma"]["pollen_status"] == "unavailable"
    assert diagnostics["skyluma"]["supports_solar_radiation"] is False
    readings = diagnostics["readings"]
    # Every sensor is in it, in use or not.
    assert set(readings) == set(READINGS)
    assert readings["european_aqi"] == {
        "status": "reported",
        "value": 20.0,
        "kind": "forecast",
        "valid_from": START,
        "category": "good",
        "main_pollutant": "ozone",
    }
    assert readings["ozone"]["status"] == "not_reported"
    assert readings["us_aqi"] == {
        "status": "invalid",
        "value": None,
        "kind": "forecast",
        "valid_from": START,
        "category": None,
    }
    assert readings["solar_radiation"]["status"] == "not_supported"
    for key in POLLEN:
        assert readings[key]["status"] == "not_supported"
        assert readings[key]["value"] is None
    assert diagnostics["readings_next_change_at"] == START + HOUR
    # Unsupported pollen is no problem of the connection.
    assert diagnostics["connection"]["status"] == "operational"
    assert diagnostics["connection"]["problems"] == []
    # Nothing in it says where the location is.
    assert diagnostics["entry"]["latitude"] == REDACTED
    text = str(diagnostics)
    for private in ("37.98", "23.73", "Europe/Athens", "Athens", URL, "Home"):
        assert private not in text


async def test_diagnostics_without_any_answer(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    server.weather = server.environment = None
    server.serve()
    await advance(hass, recorded_time, 7 * HOUR)

    diagnostics = await async_get_config_entry_diagnostics(hass, mock_config_entry)

    assert {reading["status"] for reading in diagnostics["readings"].values()} == {
        "stale"
    }
    assert {reading["value"] for reading in diagnostics["readings"].values()} == {None}
    assert diagnostics["readings_next_change_at"] is None
