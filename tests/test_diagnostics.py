"""Tests for the SkyLuma diagnostics."""

from datetime import timedelta
from typing import Any
from unittest.mock import patch

from homeassistant.components.diagnostics import REDACTED
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import CONF_INDOOR_PM25
from custom_components.skyluma.diagnostics import async_get_config_entry_diagnostics

from .conftest import (
    ENVIRONMENT_URL,
    RECORDED_AT,
    URL,
    WEATHER_URL,
    make_entry,
    setup_integration,
)

pytestmark = pytest.mark.usefixtures("recorded_time")


async def test_diagnostics_redact_the_location(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    hass.states.async_set(
        "sensor.living_room_pm25", "40", {"unit_of_measurement": "μg/m³"}
    )
    entry = make_entry({CONF_INDOOR_PM25: "sensor.living_room_pm25"})
    await setup_integration(hass, entry)

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)

    assert diagnostics["entry"] == {
        "title": REDACTED,
        "source": "skyluma",
        # A server of the user's own says where it is.
        "url": REDACTED,
        "latitude": REDACTED,
        "longitude": REDACTED,
    }
    assert diagnostics["selected_sensors"] == ["pm25"]
    assert diagnostics["skyluma"]["air_quality_status"] == "available"
    assert diagnostics["skyluma"]["weather_provider"] == "openmeteo"
    snapshot = diagnostics["snapshot"]
    assert snapshot["indoor"]["pm25"]["status"] == "fresh"
    assert snapshot["indoor"]["pm25"]["value"] == 40.0
    assert snapshot["indoor"]["temperature"]["reason"] == "not_configured"
    assert snapshot["outdoor"]["pm25"]["value"] == 4.3
    assert diagnostics["connection"] == {
        "status": "operational",
        "problems": [],
        "weather": {
            "connected": True,
            "last_success": RECORDED_AT,
            "using_cached_data": False,
            "retry_at": None,
            "last_error": None,
            "data_status": "fresh",
        },
        "air_quality": {
            "connected": True,
            "last_success": RECORDED_AT,
            "using_cached_data": False,
            "retry_at": None,
            "last_error": None,
            "data_status": "fresh",
        },
    }
    for private in ("37.98", "23.73", "living_room", "skyluma.test", "Home"):
        assert private not in str(diagnostics)


async def test_diagnostics_with_missing_forecast(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    mock_config_entry: MockConfigEntry,
) -> None:
    aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
    aioclient_mock.get(WEATHER_URL, status=502)
    await setup_integration(hass, mock_config_entry)

    diagnostics = await async_get_config_entry_diagnostics(hass, mock_config_entry)

    assert diagnostics["skyluma"]["weather_provider"] is None
    assert diagnostics["connection"]["status"] == "degraded"
    assert diagnostics["connection"]["problems"] == [
        "weather_request_failed",
        "weather_data_missing",
    ]
    assert diagnostics["connection"]["weather"] == {
        "connected": False,
        "last_success": None,
        "using_cached_data": False,
        "retry_at": RECORDED_AT + timedelta(minutes=30),
        "last_error": "cannot_connect",
        "data_status": "missing",
    }
    assert diagnostics["connection"]["air_quality"]["connected"] is True
    assert diagnostics["skyluma"]["weather_received_at"] is None
    assert diagnostics["snapshot"]["outdoor"]["temperature"]["reason"] == "no_data"
    assert diagnostics["snapshot"]["outdoor"]["pm25"]["status"] == "fresh"


async def test_diagnostics_name_the_public_server(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    entry = make_entry()
    await setup_integration(hass, entry)

    with patch("custom_components.skyluma.diagnostics.DEFAULT_URL", URL):
        diagnostics = await async_get_config_entry_diagnostics(hass, entry)

    assert diagnostics["entry"]["url"] == URL
    assert diagnostics["entry"]["latitude"] == REDACTED
