"""Tests for the Open-Meteo source.

The expected results are the SkyLuma server's: its own code was given the
same Open-Meteo answers at the same moments, and what it returned is kept in
`fixtures/open_meteo` beside each answer. Nothing expected here was made by
the code under test.
"""

from datetime import UTC, datetime
import gzip
import json
from pathlib import Path
import threading
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import pytest
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma import open_meteo
from custom_components.skyluma.api import (
    USER_AGENT,
    SkyLumaConnectionError,
    SkyLumaResponseError,
)
from custom_components.skyluma.models import (
    EnvironmentData,
    InvalidResponseError,
    WeatherData,
)
from custom_components.skyluma.open_meteo import (
    AIR_QUALITY_HOURLY,
    AIR_QUALITY_URL,
    FORECAST_URL,
    WEATHER_CURRENT,
    WEATHER_DAILY,
    WEATHER_HOURLY,
    OpenMeteoClient,
    environment_answer,
    weather_answer,
)

from .conftest import LATITUDE, LONGITUDE

FIXTURES = Path(__file__).parent / "fixtures" / "open_meteo"
CASES = json.loads((FIXTURES / "cases.json").read_text(encoding="utf-8"))
WEATHER = [pytest.param(case, id=case["name"]) for case in CASES["weather"]]
AIR_QUALITY = [
    pytest.param(case, now, id=f"{case['name']}@{now}")
    for case in CASES["air_quality"]
    for now in case["now"]
]


def load(kind: str, name: str) -> Any:
    """Return a recorded Open-Meteo answer or what the server made of one."""
    with gzip.open(FIXTURES / kind / f"{name}.json.gz", "rt", encoding="utf-8") as file:
        return json.load(file)


def moment(text: str) -> datetime:
    return datetime.fromisoformat(text).astimezone(UTC)


# --- The same as the SkyLuma server -------------------------------------------------


@pytest.mark.parametrize("case", WEATHER)
def test_weather_is_what_the_server_makes_of_the_same_answer(
    case: dict[str, Any],
) -> None:
    answer = load("weather", case["name"])
    expected = load("weather", f"{case['name']}.expected")

    if "rejected" in expected:
        with pytest.raises(InvalidResponseError):
            weather_answer(answer, case["latitude"], case["longitude"])
        return

    found = WeatherData.from_api(
        weather_answer(answer, case["latitude"], case["longitude"])
    )
    assert found == WeatherData.from_api(expected)


@pytest.mark.parametrize(("case", "now"), AIR_QUALITY)
def test_air_quality_is_what_the_server_makes_of_the_same_answer(
    case: dict[str, Any], now: str
) -> None:
    answer = load("air_quality", case["name"])
    stamp = now.replace("-", "").replace(":", "")
    expected = load("air_quality", f"{case['name']}.{stamp}.expected")
    at = moment(now)

    if "rejected" in expected:
        with pytest.raises(InvalidResponseError):
            environment_answer(answer, case["latitude"], case["longitude"], at)
        return

    found = EnvironmentData.from_api(
        environment_answer(answer, case["latitude"], case["longitude"], at)
    )
    # The server was asked at the same moment, so the time it says it
    # obtained the forecast at is that moment too.
    assert found == EnvironmentData.from_api(expected)
    assert found.fetched_at == at


def test_the_cases_cover_what_they_are_meant_to() -> None:
    """Guard the fixtures: a case that says nothing would prove nothing."""
    weather = {
        case["name"]: WeatherData.from_api(load("weather", f"{case['name']}.expected"))
        for case in CASES["weather"]
        if "rejected" not in load("weather", f"{case['name']}.expected")
    }
    assert len(weather) == len(CASES["weather"]) - 3
    assert all(
        day.polar == "polar-night"
        for day in weather["longyearbyen_polar_night"].daylight
    )
    assert all(
        day.polar == "midnight-sun" for day in weather["mcmurdo_midnight_sun"].daylight
    )
    rain = weather["conditions_isolated_rain_athens_20270115T102000Z"]
    assert any(hour.precipitation_amount for hour in rain.hourly)
    assert len(rain.hourly) == 48
    assert len(rain.daily) == 7

    def environment(name: str, now: str) -> EnvironmentData:
        return EnvironmentData.from_api(load("air_quality", f"{name}.{now}.expected"))

    levels = {
        level
        for now in ("20261115T102000Z", "20261117T233000Z")
        for day in environment("variant_pollen", now).pollen_days
        for level in day.levels
    }
    assert levels == {None, "none", "low", "moderate", "high", "very-high"}
    spring = environment("variant_dst_spring", "20270327T102000Z")
    assert [day.levels[0] is not None for day in spring.pollen_days[:3]] == [True] * 3
    assert environment("kiritimati", "20261115T120000Z").pollen_status == "unavailable"
    assert environment("belgium", "20261119T230000Z").current is None
    categories = environment("variant_categories", "20261114T232000Z")
    assert {hour.european_aqi_category for hour in categories.hourly} == {
        None,
        "good",
        "fair",
        "moderate",
        "poor",
        "very-poor",
        "extremely-poor",
    }
    assert {hour.european_aqi_main_pollutant for hour in categories.hourly} == {
        None,
        "pm2-5",
        "pm10",
        "nitrogen-dioxide",
        "ozone",
        "sulphur-dioxide",
    }


# --- What is asked, and how failures are told -------------------------------------

RAIN = "conditions_isolated_rain_athens_20270115T102000Z"


@pytest.fixture
def client(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> OpenMeteoClient:
    """Return a client whose session is the mocked one."""
    return OpenMeteoClient(async_get_clientsession(hass))


def test_only_the_variables_the_entities_show_are_asked_for() -> None:
    assert (len(WEATHER_CURRENT), len(WEATHER_HOURLY), len(WEATHER_DAILY)) == (8, 13, 9)
    assert len(AIR_QUALITY_HOURLY) == 17


async def test_weather_request(
    client: OpenMeteoClient, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(FORECAST_URL, json=load("weather", RAIN))

    found = await client.async_get_weather(LATITUDE, LONGITUDE)

    assert found == WeatherData.from_api(
        {
            **load("weather", f"{RAIN}.expected"),
            "location": {"latitude": LATITUDE, "longitude": LONGITUDE},
        }
    )
    assert aioclient_mock.call_count == 1
    method, url, _, headers = aioclient_mock.mock_calls[0]
    assert method == "GET"
    assert str(url.with_query(None)) == "https://api.open-meteo.com/v1/forecast"
    assert dict(url.query) == {
        "latitude": "37.98",
        "longitude": "23.73",
        "current": ",".join(WEATHER_CURRENT),
        "hourly": ",".join(WEATHER_HOURLY),
        "daily": ",".join(WEATHER_DAILY),
        "timezone": "auto",
        "timeformat": "unixtime",
        "forecast_hours": "49",
        "temperature_unit": "celsius",
        "precipitation_unit": "mm",
        "wind_speed_unit": "ms",
    }
    assert headers["User-Agent"] == USER_AGENT
    assert headers["Accept"] == "application/json"


async def test_air_quality_request(
    client: OpenMeteoClient,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    freezer.move_to("2026-11-15T10:20:00Z")
    aioclient_mock.get(AIR_QUALITY_URL, json=load("air_quality", "belgium"))

    found = await client.async_get_environment(LATITUDE, LONGITUDE)

    expected = load("air_quality", "belgium.20261115T102000Z.expected")
    assert found == EnvironmentData.from_api(
        {**expected, "location": {"latitude": LATITUDE, "longitude": LONGITUDE}}
    )
    # The forecast is as old as the answer: nothing kept it in between.
    assert found.fetched_at == moment("2026-11-15T10:20:00Z")
    assert aioclient_mock.call_count == 1
    method, url, _, headers = aioclient_mock.mock_calls[0]
    assert method == "GET"
    assert (
        str(url.with_query(None))
        == "https://air-quality-api.open-meteo.com/v1/air-quality"
    )
    assert dict(url.query) == {
        "latitude": "37.98",
        "longitude": "23.73",
        "hourly": (
            "european_aqi,us_aqi,pm2_5,pm10,nitrogen_dioxide,ozone,sulphur_dioxide,"
            "carbon_monoxide,dust,uv_index,uv_index_clear_sky,alder_pollen,"
            "birch_pollen,grass_pollen,mugwort_pollen,olive_pollen,ragweed_pollen"
        ),
        "timezone": "auto",
        "timeformat": "unixtime",
        "forecast_days": "5",
        "domains": "auto",
        "cell_selection": "nearest",
    }
    assert headers["User-Agent"] == USER_AGENT


async def test_time_zones_are_looked_up_off_the_event_loop(
    client: OpenMeteoClient, aioclient_mock: AiohttpClientMocker
) -> None:
    """Looking a zone up reads a file, which must not hold the loop up."""
    aioclient_mock.get(FORECAST_URL, json=load("weather", RAIN))
    aioclient_mock.get(AIR_QUALITY_URL, json=load("air_quality", "belgium"))
    loop_thread = threading.current_thread()
    seen: list[threading.Thread] = []
    real = open_meteo.ZoneInfo

    def zone(name: str) -> Any:
        seen.append(threading.current_thread())
        return real(name)

    with patch.object(open_meteo, "ZoneInfo", zone):
        await client.async_get_weather(LATITUDE, LONGITUDE)
        await client.async_get_environment(LATITUDE, LONGITUDE)

    assert seen
    assert loop_thread not in seen


@pytest.mark.parametrize("status", [429, 500, 503])
async def test_a_limit_or_an_outage_is_temporary_and_says_how_long(
    client: OpenMeteoClient, aioclient_mock: AiohttpClientMocker, status: int
) -> None:
    aioclient_mock.get(FORECAST_URL, status=status, headers={"Retry-After": "60"})
    aioclient_mock.get(AIR_QUALITY_URL, status=status)

    with pytest.raises(
        SkyLumaConnectionError, match=f"Open-Meteo answered {status}"
    ) as weather:
        await client.async_get_weather(LATITUDE, LONGITUDE)
    with pytest.raises(SkyLumaConnectionError) as air_quality:
        await client.async_get_environment(LATITUDE, LONGITUDE)

    assert weather.value.retry_after == 60
    assert air_quality.value.retry_after is None


async def test_a_request_open_meteo_turns_down_is_not_repeated_as_an_outage(
    client: OpenMeteoClient, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(
        FORECAST_URL, status=400, json={"error": True, "reason": "Invalid variable"}
    )

    with pytest.raises(SkyLumaResponseError, match="Open-Meteo answered 400"):
        await client.async_get_weather(LATITUDE, LONGITUDE)


async def test_no_answer_in_time(
    client: OpenMeteoClient, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(AIR_QUALITY_URL, exc=TimeoutError())

    with pytest.raises(SkyLumaConnectionError, match="Timeout requesting air quality"):
        await client.async_get_environment(LATITUDE, LONGITUDE)


async def test_answers_that_are_no_forecast(
    client: OpenMeteoClient, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(FORECAST_URL, text="<html>maintenance</html>")
    with pytest.raises(SkyLumaResponseError, match="not JSON"):
        await client.async_get_weather(LATITUDE, LONGITUDE)

    aioclient_mock.clear_requests()
    aioclient_mock.get(FORECAST_URL, content=b" " * (2 * 1024 * 1024 + 1))
    with pytest.raises(SkyLumaResponseError, match="too large"):
        await client.async_get_weather(LATITUDE, LONGITUDE)

    aioclient_mock.clear_requests()
    aioclient_mock.get(FORECAST_URL, json={"error": True})
    aioclient_mock.get(AIR_QUALITY_URL, json=[])
    with pytest.raises(SkyLumaResponseError, match="Invalid weather answer"):
        await client.async_get_weather(LATITUDE, LONGITUDE)
    with pytest.raises(SkyLumaResponseError, match="Invalid air-quality answer"):
        await client.async_get_environment(LATITUDE, LONGITUDE)


# --- Answers that are not what they should be ---------------------------------------

EXTREMES = (None, "x", "", True, -1, 0.5, 10**400, float("inf"), float("nan"), [], {})


def spoiled(answer: Any) -> Any:
    """Yield copies of an answer, each with one member replaced by an extreme."""

    def places(node: Any, path: tuple[Any, ...]) -> Any:
        yield path
        if isinstance(node, dict):
            for key, value in node.items():
                yield from places(value, (*path, key))
        elif isinstance(node, list) and node:
            # The first entry, one in the middle and the last stand for all.
            for index in sorted({0, len(node) // 2, len(node) - 1}):
                yield from places(node[index], (*path, index))

    for path in places(answer, ()):
        if not path:
            continue
        for extreme in EXTREMES:
            copy = json.loads(json.dumps(answer))
            node = copy
            for step in path[:-1]:
                node = node[step]
            node[path[-1]] = extreme
            yield copy


def test_no_member_of_a_weather_answer_can_do_more_than_spoil_the_answer() -> None:
    answer = load("weather", "longyearbyen_polar_night")
    tried = 0
    for copy in spoiled(answer):
        tried += 1
        try:
            WeatherData.from_api(weather_answer(copy, LATITUDE, LONGITUDE))
        except InvalidResponseError:
            continue
    assert tried > 1000


def test_no_member_of_an_air_quality_answer_can_do_more_than_spoil_the_answer() -> None:
    answer = load("air_quality", "variant_pollen")
    answer["hourly"] = {key: values[:30] for key, values in answer["hourly"].items()}
    now = moment("2026-11-15T10:20:00Z")
    tried = 0
    for copy in spoiled(answer):
        tried += 1
        try:
            EnvironmentData.from_api(environment_answer(copy, LATITUDE, LONGITUDE, now))
        except InvalidResponseError:
            continue
    assert tried > 1000


@pytest.mark.parametrize("answer", [None, [], "x", 5, {}, {"current": []}])
def test_something_that_is_no_answer_at_all(answer: Any) -> None:
    with pytest.raises(InvalidResponseError):
        weather_answer(answer, LATITUDE, LONGITUDE)
    with pytest.raises(InvalidResponseError):
        environment_answer(answer, LATITUDE, LONGITUDE, moment("2026-11-15T10:20:00Z"))
