"""Tests for the entities that say how SkyLuma is being reached."""

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import (
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    EntityCategory,
)
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)

from custom_components.skyluma.api import SkyLumaConnectionError
from custom_components.skyluma.coordinator import (
    async_check_source,
    async_source_retry_at,
)
from custom_components.skyluma.sensor import VentilationRecommendationSensor

from .conftest import RECORDED_AT, URL, advance, setup_integration
from .test_polling import HALF_HOUR, INDOOR, PM25_ATTRIBUTES, STEP, Server

pytest_plugins = ["tests.test_polling"]
pytestmark = pytest.mark.usefixtures("recorded_time")

WEATHER = "binary_sensor.skyluma_home_weather_connection"
AIR_QUALITY = "binary_sensor.skyluma_home_air_quality_connection"
WEATHER_AT = "sensor.skyluma_home_weather_last_update"
AIR_QUALITY_AT = "sensor.skyluma_home_air_quality_last_update"
SERVICE = "sensor.skyluma_home_service_status"
TEMPERATURE = "sensor.skyluma_home_outdoor_temperature"
PM25 = "sensor.skyluma_home_outdoor_pm2_5"
RECOMMENDATION = "sensor.skyluma_home_ventilation_recommendation"


def get(hass: HomeAssistant, entity_id: str) -> State:
    """Return the state of an entity that must exist."""
    state = hass.states.get(entity_id)
    assert state is not None, entity_id
    return state


def shown(hass: HomeAssistant, entity_id: str) -> dict[str, Any]:
    """Return what a connection sensor says, with times as text."""
    state = get(hass, entity_id)
    retry_at = state.attributes["retry_at"]
    return {
        "state": state.state,
        **state.attributes,
        "retry_at": None if retry_at is None else retry_at.isoformat(),
    }


CONNECTED = {
    "state": STATE_ON,
    "device_class": "connectivity",
    "using_cached_data": False,
    "data_status": "fresh",
    "unusable_measurements": [],
    "retry_at": None,
    "last_error": None,
}


async def start(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    await setup_integration(hass, entry)


async def test_everything_working(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await start(hass, entry)

    for entity_id in (WEATHER, AIR_QUALITY):
        assert shown(hass, entity_id) == {
            **CONNECTED,
            "friendly_name": get(hass, entity_id).name,
        }
    assert get(hass, WEATHER).name == "SkyLuma Home Weather connection"
    assert get(hass, AIR_QUALITY).name == "SkyLuma Home Air quality connection"
    for entity_id in (WEATHER_AT, AIR_QUALITY_AT):
        state = get(hass, entity_id)
        assert dt_util.parse_datetime(state.state) == RECORDED_AT
        assert state.attributes["device_class"] == "timestamp"
    assert get(hass, SERVICE).state == "operational"
    assert get(hass, SERVICE).attributes["problems"] == []
    assert get(hass, SERVICE).attributes["options"] == [
        "operational",
        "degraded",
        "no_data",
    ]
    for entity_id in (WEATHER, AIR_QUALITY, WEATHER_AT, AIR_QUALITY_AT, SERVICE):
        registered = entity_registry.async_get(entity_id)
        assert registered is not None
        assert registered.entity_category is EntityCategory.DIAGNOSTIC
        assert registered.disabled_by is None
        assert registered.translation_key is not None


async def test_weather_outage_leaves_air_quality_alone(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await start(hass, entry)
    server.fail("weather")

    await advance(hass, recorded_time, STEP)
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES, force_update=True)
    await hass.async_block_till_done()

    failed_at = server.times("weather")[-1]
    assert shown(hass, WEATHER) == {
        **CONNECTED,
        "state": STATE_OFF,
        "friendly_name": "SkyLuma Home Weather connection",
        # What arrived before the failure is used, and it is still current.
        "using_cached_data": True,
        "data_status": "fresh",
        "retry_at": (failed_at + timedelta(minutes=30)).isoformat(),
        "last_error": "cannot_connect",
    }
    assert get(hass, AIR_QUALITY).state == STATE_ON
    assert get(hass, AIR_QUALITY).attributes["using_cached_data"] is False
    # The time of the last answer does not move with a failed request.
    assert dt_util.parse_datetime(get(hass, WEATHER_AT).state) == RECORDED_AT
    assert get(hass, TEMPERATURE).state == "11.3"
    assert get(hass, SERVICE).state == "degraded"
    assert get(hass, SERVICE).attributes["problems"] == ["weather_request_failed"]
    assert get(hass, RECOMMENDATION).state == "do_not_ventilate"

    server.answer("weather")
    await advance(hass, recorded_time, STEP)

    assert get(hass, WEATHER).state == STATE_ON
    assert get(hass, WEATHER).attributes["using_cached_data"] is False
    assert get(hass, WEATHER).attributes["retry_at"] is None
    assert get(hass, WEATHER).attributes["last_error"] is None
    assert (
        dt_util.parse_datetime(get(hass, WEATHER_AT).state)
        == server.times("weather")[-1]
    )
    assert get(hass, SERVICE).state == "operational"


async def test_air_quality_outage_leaves_the_weather_alone(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await start(hass, entry)
    server.fail("environment", retry_after=3600)

    # Until air quality is asked again, nothing says it is unreachable: an
    # endpoint that waits for its next request is not offline.
    await advance(hass, recorded_time, STEP)
    assert get(hass, AIR_QUALITY).state == STATE_ON
    assert server.requests == (1, 2)

    await advance(hass, recorded_time, HALF_HOUR)

    failed_at = server.times("environment")[-1]
    air_quality = shown(hass, AIR_QUALITY)
    assert air_quality["state"] == STATE_OFF
    assert air_quality["using_cached_data"] is True
    # SkyLuma asked for an hour; that is when the next request is made.
    assert air_quality["retry_at"] == (failed_at + timedelta(hours=1)).isoformat()
    assert get(hass, WEATHER).state == STATE_ON
    assert dt_util.parse_datetime(get(hass, AIR_QUALITY_AT).state) == RECORDED_AT
    assert get(hass, SERVICE).attributes["problems"] == ["air_quality_request_failed"]


async def test_a_request_that_was_not_made_changes_nothing(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await start(hass, entry)

    await advance(hass, recorded_time, STEP)

    # The weather was asked again, air quality was not due.
    assert server.requests == (1, 2)
    assert dt_util.parse_datetime(get(hass, AIR_QUALITY_AT).state) == RECORDED_AT
    assert dt_util.parse_datetime(get(hass, WEATHER_AT).state) > RECORDED_AT


async def test_complete_outage_until_the_data_is_too_old_and_recovery(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await start(hass, entry)
    server.fail("environment")
    server.fail("weather")

    # An hour later both have been asked again.
    await advance(hass, recorded_time, 2 * STEP)
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES, force_update=True)
    await hass.async_block_till_done()

    # Both requests failed; both answers from before are in use and current.
    assert get(hass, WEATHER).state == STATE_OFF
    assert get(hass, AIR_QUALITY).state == STATE_OFF
    assert get(hass, AIR_QUALITY).attributes["using_cached_data"] is True
    assert get(hass, AIR_QUALITY).attributes["data_status"] == "fresh"
    assert get(hass, SERVICE).state == "degraded"
    assert get(hass, RECOMMENDATION).state == "do_not_ventilate"

    for _ in range(6):
        hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES, force_update=True)
        await advance(hass, recorded_time, timedelta(minutes=10, seconds=1))

    # Two hours without an answer: the air quality is too old to use. The
    # weather, which holds for longer, still is not.
    air_quality = get(hass, AIR_QUALITY)
    assert air_quality.state == STATE_OFF
    assert air_quality.attributes["using_cached_data"] is True
    assert air_quality.attributes["data_status"] == "stale"
    assert air_quality.attributes["unusable_measurements"] == [
        "outdoor_pm25",
        "outdoor_pm10",
    ]
    assert get(hass, WEATHER).attributes["data_status"] == "fresh"
    assert get(hass, SERVICE).state == "degraded"
    assert get(hass, SERVICE).attributes["problems"] == [
        "weather_request_failed",
        "air_quality_request_failed",
        "air_quality_data_stale",
    ]
    assert get(hass, RECOMMENDATION).state == "insufficient_data"
    assert get(hass, PM25).state == STATE_UNAVAILABLE
    assert dt_util.parse_datetime(get(hass, AIR_QUALITY_AT).state) == RECORDED_AT

    for _ in range(9):
        await advance(hass, recorded_time, STEP)

    # Nothing that could be decided on is left.
    assert get(hass, WEATHER).attributes["data_status"] in ("stale", "missing")
    assert get(hass, TEMPERATURE).state == STATE_UNAVAILABLE
    assert get(hass, SERVICE).state == "no_data"
    assert dt_util.parse_datetime(get(hass, WEATHER_AT).state) == RECORDED_AT


async def test_recovery_after_an_outage(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await start(hass, entry)
    server.fail("environment")
    server.fail("weather")
    await advance(hass, recorded_time, 2 * STEP)
    assert get(hass, SERVICE).state == "degraded"
    assert get(hass, SERVICE).attributes["problems"] == [
        "weather_request_failed",
        "air_quality_request_failed",
    ]

    server.answer("environment")
    server.answer("weather")
    await advance(hass, recorded_time, STEP)

    # Both are back with the next request, half an hour after the failure.
    assert get(hass, WEATHER).state == STATE_ON
    assert get(hass, AIR_QUALITY).state == STATE_ON
    assert get(hass, SERVICE).state == "operational"
    assert (
        dt_util.parse_datetime(get(hass, AIR_QUALITY_AT).state)
        == server.times("environment")[-1]
    )


async def test_answer_that_is_not_from_skyluma(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await start(hass, entry)
    server.answer("weather", text="<html>maintenance</html>")

    await advance(hass, recorded_time, STEP)

    assert get(hass, WEATHER).state == STATE_OFF
    assert get(hass, WEATHER).attributes["last_error"] == "invalid_response"


async def test_answer_without_the_value_is_connected_but_not_usable(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
    entry: MockConfigEntry,
) -> None:
    """Reaching SkyLuma and having data to use are two different things."""
    for hour in environment_response["hourly"]:
        hour["pm25"] = None
    Server(aioclient_mock, environment_response, weather_response)

    await start(hass, entry)

    air_quality = get(hass, AIR_QUALITY)
    assert air_quality.state == STATE_ON
    assert air_quality.attributes["using_cached_data"] is False
    assert air_quality.attributes["data_status"] == "partial"
    assert air_quality.attributes["unusable_measurements"] == ["outdoor_pm25"]
    assert get(hass, SERVICE).state == "degraded"
    assert get(hass, SERVICE).attributes["problems"] == ["air_quality_data_missing"]
    assert get(hass, WEATHER).attributes["data_status"] == "fresh"


async def test_setup_while_one_endpoint_is_down(
    hass: HomeAssistant,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    server.fail("environment")

    await start(hass, entry)

    air_quality = get(hass, AIR_QUALITY)
    assert air_quality.state == STATE_OFF
    # Nothing was ever received, so there is nothing to fall back on.
    assert air_quality.attributes["using_cached_data"] is False
    assert air_quality.attributes["data_status"] == "missing"
    assert get(hass, AIR_QUALITY_AT).state == STATE_UNKNOWN
    assert get(hass, WEATHER).state == STATE_ON
    assert get(hass, SERVICE).state == "degraded"
    assert get(hass, SERVICE).attributes["problems"] == [
        "air_quality_request_failed",
        "air_quality_data_missing",
    ]


async def test_reload_keeps_what_is_known_and_asks_nothing(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await start(hass, entry)
    server.fail("weather")
    await advance(hass, recorded_time, STEP)
    before = (shown(hass, WEATHER), get(hass, WEATHER_AT).state, server.requests)

    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert (
        shown(hass, WEATHER),
        get(hass, WEATHER_AT).state,
        server.requests,
    ) == before


async def test_request_under_way_does_not_look_like_a_failure(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
    entry: MockConfigEntry,
) -> None:
    """The indoor sensor may report while SkyLuma is being asked."""
    seen: list[str] = []

    async def respond(method: str, url: Any, _data: Any) -> AiohttpClientMockResponse:
        if hass.states.get(WEATHER) is not None:
            hass.states.async_set(INDOOR, "41", PM25_ATTRIBUTES)
            await hass.async_block_till_done()
            seen.append(get(hass, WEATHER).state)
        body = (
            weather_response if url.path.endswith("weather") else environment_response
        )
        return AiohttpClientMockResponse(method, url, json=body)

    for endpoint in ("environment", "weather"):
        aioclient_mock.get(f"{URL}/api/{endpoint}", side_effect=respond)
    await start(hass, entry)

    await advance(hass, recorded_time, STEP)

    assert seen == [STATE_ON]
    assert get(hass, RECOMMENDATION).attributes["indoor_pm25"] == 41.0


def test_texts_are_not_kept_in_the_history() -> None:
    """They repeat the other attributes in words and change all the time."""
    assert VentilationRecommendationSensor._unrecorded_attributes == {
        "summary",
        "explanation",
    }


async def test_change_of_the_unit_system_shows_at_once(
    hass: HomeAssistant, server: Server, entry: MockConfigEntry
) -> None:
    await start(hass, entry)
    assert get(hass, RECOMMENDATION).attributes["temperature_unit"] == "°C"

    await hass.config.async_update(unit_system="us_customary")
    await hass.async_block_till_done()

    attributes = get(hass, RECOMMENDATION).attributes
    assert attributes["temperature_unit"] == "°F"
    assert attributes["min_outdoor_temperature"] == 53.6
    assert "52.3 °F (below 53.6)" in attributes["explanation"]


async def test_checking_a_server_tells_when_it_can_be_checked_again(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, server: Server
) -> None:
    source = (URL, 37.98, 23.73)
    assert async_source_retry_at(hass, *source) is None
    server.fail("environment", retry_after=7200)

    with pytest.raises(SkyLumaConnectionError):
        await async_check_source(hass, *source)

    assert async_source_retry_at(hass, *source) == RECORDED_AT + timedelta(hours=2)
    assert async_source_retry_at(hass, URL, 1.0, 2.0) is None
