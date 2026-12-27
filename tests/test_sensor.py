"""Tests for the outdoor sensors."""

from datetime import UTC, datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import ENVIRONMENT_INTERVAL, WEATHER_INTERVAL

from .conftest import (
    ENVIRONMENT_URL,
    RECORDED_AT,
    WEATHER_URL,
    advance,
    setup_integration,
)
from .inventory import (
    ACTIVITY_ENTITY_IDS,
    EARLIER_ENTITY_IDS,
    READINGS,
    reading_id,
)

pytestmark = pytest.mark.usefixtures("recorded_time")

PM25 = "sensor.skyluma_home_outdoor_pm2_5"
TEMPERATURE = "sensor.skyluma_home_outdoor_temperature"

EXPECTED_STATES = {
    PM25: ("4.3", "μg/m³"),
    "sensor.skyluma_home_outdoor_pm10": ("6.2", "μg/m³"),
    TEMPERATURE: ("11.3", "°C"),
    "sensor.skyluma_home_outdoor_humidity": ("80.0", "%"),
    "sensor.skyluma_home_outdoor_pressure": ("1016.3", "hPa"),
    # Home Assistant converts wind speed to the unit system's unit.
    "sensor.skyluma_home_wind_speed": ("10.728", "km/h"),
    "sensor.skyluma_home_wind_gusts": ("28.08", "km/h"),
}

WEATHER_SOURCE = "Weather data by Open-Meteo.com (CC BY 4.0), adapted by SkyLuma."
AIR_QUALITY_SOURCE = (
    "Air quality, UV and pollen forecast from CAMS by Open-Meteo.com (CC BY 4.0), "
    "adapted by SkyLuma."
)

# One polling interval, plus the fraction of a second the coordinator adds.
POLL = WEATHER_INTERVAL + timedelta(seconds=2)
AIR_QUALITY_POLL = ENVIRONMENT_INTERVAL + timedelta(seconds=2)


def state(hass: HomeAssistant, entity_id: str) -> str:
    """Return the state of an entity that must exist."""
    found = hass.states.get(entity_id)
    assert found is not None
    return found.state


async def test_sensor_states(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)

    entries = er.async_entries_for_config_entry(
        entity_registry, mock_config_entry.entry_id
    )
    assert {entry.entity_id for entry in entries} == {
        *EARLIER_ENTITY_IDS,
        *ACTIVITY_ENTITY_IDS,
        *(reading_id(key) for key in READINGS),
    }
    assert set(EXPECTED_STATES) < EARLIER_ENTITY_IDS
    for entity_id, (value, unit) in EXPECTED_STATES.items():
        found = hass.states.get(entity_id)
        assert found is not None
        assert (found.state, found.attributes["unit_of_measurement"]) == (value, unit)


async def test_sensors_say_that_their_values_are_model_output(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    """No outdoor value is presented as a measurement."""
    await setup_integration(hass, mock_config_entry)

    def described(entity_id: str) -> tuple[str, datetime]:
        found = hass.states.get(entity_id)
        assert found is not None
        return found.attributes["data_kind"], found.attributes["valid_from"]

    # Air quality is the forecast hour that contains the present.
    assert described(PM25) == ("forecast", datetime(2026, 12, 26, 12, 0, tzinfo=UTC))
    # Weather is the provider's estimate for the moment the answer arrived.
    assert described(TEMPERATURE) == ("estimate", RECORDED_AT)

    aioclient_mock.clear_requests()
    aioclient_mock.get(ENVIRONMENT_URL, exc=TimeoutError())
    aioclient_mock.get(WEATHER_URL, exc=TimeoutError())
    await advance(hass, recorded_time, timedelta(hours=1, minutes=2))  # 13:20:41

    # Without a newer answer, the 13:00 forecast hour stands in.
    assert described(TEMPERATURE) == (
        "forecast",
        datetime(2026, 12, 26, 13, 0, tzinfo=UTC),
    )


async def test_value_skyluma_does_not_know(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
    mock_config_entry: MockConfigEntry,
) -> None:
    environment_response["hourly"][0]["pm25"] = None
    aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
    aioclient_mock.get(WEATHER_URL, json=weather_response)

    await setup_integration(hass, mock_config_entry)

    assert state(hass, PM25) == STATE_UNAVAILABLE
    assert state(hass, "sensor.skyluma_home_outdoor_pm10") == "6.2"


async def test_values_update_on_refresh(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    assert state(hass, PM25) == "4.3"

    # The next request is an hour later, in the second forecast hour.
    environment_response["hourly"][1]["pm25"] = 55.0
    aioclient_mock.clear_requests()
    aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
    aioclient_mock.get(WEATHER_URL, json=weather_response)
    await advance(hass, recorded_time, AIR_QUALITY_POLL)

    assert state(hass, PM25) == "55.0"


async def test_sensors_follow_the_forecast_hour_without_a_refresh(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    """At 13:00 the 13:00 forecast hour applies, even while SkyLuma is down."""
    await setup_integration(hass, mock_config_entry)
    aioclient_mock.clear_requests()
    aioclient_mock.get(ENVIRONMENT_URL, exc=TimeoutError())
    aioclient_mock.get(WEATHER_URL, exc=TimeoutError())

    await advance(hass, recorded_time, timedelta(minutes=41, seconds=30))  # 13:00:11

    assert state(hass, PM25) == "4.5"
    # The current weather block still stands for the present.
    assert state(hass, TEMPERATURE) == "11.3"

    await advance(hass, recorded_time, timedelta(minutes=20))  # 13:20:11

    # More than an hour after the answer, the forecast hour takes over.
    assert state(hass, TEMPERATURE) == "10.9"


async def test_air_quality_goes_stale_two_hours_after_the_last_refresh(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    weather_response: dict[str, Any],
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    await setup_integration(hass, mock_config_entry)
    aioclient_mock.clear_requests()
    aioclient_mock.get(ENVIRONMENT_URL, status=502)
    aioclient_mock.get(WEATHER_URL, json=weather_response)

    # 14:18:40, one second before the two hours are over.
    await advance(hass, recorded_time, timedelta(hours=1, minutes=59, seconds=59))
    assert state(hass, PM25) == "5.2"

    # No poll happens in these seconds: the expiry itself is scheduled.
    await advance(hass, recorded_time, timedelta(seconds=3))
    assert state(hass, PM25) == STATE_UNAVAILABLE
    # Weather kept refreshing and is not affected.
    assert state(hass, TEMPERATURE) == "11.3"
    assert caplog.text.count("air quality forecast is unavailable") == 1


async def test_sensors_recover(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    await setup_integration(hass, mock_config_entry)
    aioclient_mock.clear_requests()
    aioclient_mock.get(ENVIRONMENT_URL, exc=TimeoutError())
    aioclient_mock.get(WEATHER_URL, exc=TimeoutError())
    # 15:00:11: air quality is stale and the forecast has no hour for the present.
    for _ in range(4):
        await advance(hass, recorded_time, timedelta(minutes=40, seconds=22))
    assert state(hass, PM25) == STATE_UNAVAILABLE
    assert state(hass, TEMPERATURE) == STATE_UNAVAILABLE

    for response in (environment_response, weather_response):
        for hour, entry in zip((15, 16, 17), response["hourly"], strict=True):
            entry["time"] = f"2026-12-26T{hour}:00:00Z"
    environment_response["fetchedAt"] = "2026-12-26T15:00:30Z"
    aioclient_mock.clear_requests()
    aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
    aioclient_mock.get(WEATHER_URL, json=weather_response)
    # After a failure both are asked again within half an hour.
    await advance(hass, recorded_time, POLL)

    assert state(hass, PM25) == "4.3"
    assert state(hass, TEMPERATURE) == "11.3"
    assert "air quality forecast is available again" in caplog.text
    assert "weather forecast is available again" in caplog.text


async def test_answer_served_from_an_old_server_cache_is_stale(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
    mock_config_entry: MockConfigEntry,
) -> None:
    environment_response["fetchedAt"] = "2026-12-26T10:18:40Z"
    aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
    aioclient_mock.get(WEATHER_URL, json=weather_response)

    await setup_integration(hass, mock_config_entry)

    assert state(hass, PM25) == STATE_UNAVAILABLE
    assert state(hass, TEMPERATURE) == "11.3"


async def test_every_outdoor_sensor_names_its_source(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)

    sources = {}
    for entity_id in EXPECTED_STATES:
        found = hass.states.get(entity_id)
        assert found is not None
        sources[entity_id] = found.attributes["attribution"]
    assert sources == {
        entity_id: AIR_QUALITY_SOURCE if "_pm" in entity_id else WEATHER_SOURCE
        for entity_id in EXPECTED_STATES
    }


async def test_without_a_weather_answer_no_weather_source_is_named(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    mock_config_entry: MockConfigEntry,
) -> None:
    aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
    aioclient_mock.get(WEATHER_URL, status=503)
    await setup_integration(hass, mock_config_entry)

    temperature = hass.states.get(TEMPERATURE)
    particles = hass.states.get(PM25)
    assert temperature is not None
    assert particles is not None
    assert temperature.state == STATE_UNAVAILABLE
    assert "attribution" not in temperature.attributes
    assert particles.attributes["attribution"] == AIR_QUALITY_SOURCE
