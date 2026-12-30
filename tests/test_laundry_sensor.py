"""The laundry sensor in Home Assistant: states, attributes and when it is written."""

from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.config.core import async_update_config
from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.diagnostics import async_get_config_entry_diagnostics

from .conftest import advance, setup_integration
from .test_source import (
    AIR_QUALITY_URL,
    FORECAST_URL,
    NOW as DIRECT_NOW,
    direct_entry,
    load,
    open_meteo_weather,
)
from .test_weather import NOW, START, Server, state
from .weather_data import HOUR, hour_entry, sun_entry, weather_answer

LAUNDRY = "sensor.skyluma_home_laundry_drying"
ATHENS = ZoneInfo("Europe/Athens")
REFRESH = timedelta(minutes=30, seconds=2)
RAIN = {"precipitationProbability": 70, "precipitationAmount": 1.2}

pytestmark = pytest.mark.usefixtures("recorded_time")


@pytest.fixture
def server(aioclient_mock: AiohttpClientMocker) -> Server:
    """Return a server with full answers."""
    return Server(aioclient_mock)


def drying_weather(**changed: dict[str, Any]) -> dict[str, Any]:
    """Return a forecast that suits laundry from 14:00 at the location on.

    The first hour starts at 12:00 UTC, 14:00 in Athens, where the sun is
    made to set at 21:00. `h2={...}` changes the third hour.
    """
    weather = weather_answer(START)
    today = START.astimezone(ATHENS).date()
    weather["daylight"] = [
        sun_entry(today + timedelta(days=ahead), ATHENS, (7, 0), (21, 0))
        for ahead in range(7)
    ]
    weather["hourly"] = [
        hour_entry(
            START + index * HOUR,
            **{
                "temperature": 18.0,
                "humidity": 55,
                "dewPoint": 8.9,
                "solarRadiation": 320.0,
                "icon": "1",
                **changed.get(f"h{index}", {}),
            },
        )
        for index in range(48)
    ]
    return weather


def watch(hass: HomeAssistant) -> list[str]:
    """Return a list that receives every state the sensor takes from now on."""
    seen: list[str] = []

    @callback
    def note(event: Event[EventStateChangedData]) -> None:
        if (new := event.data["new_state"]) is not None:
            seen.append(new.state)

    async_track_state_change_event(hass, LAUNDRY, note)
    return seen


async def test_state_and_attributes(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    # 14:18 in Athens on an overcast day of 10 °C; the sun sets at 17:00.
    await setup_integration(hass, mock_config_entry)

    found = state(hass, LAUNDRY)
    assert found.state == "unfavourable"
    assert dict(found.attributes) == {
        "options": ["favourable", "less_favourable", "unfavourable"],
        "summary": "Dark at 17:00 · OK tomorrow 07:00",
        "explanation": (
            "Unfavourable for hanging laundry out now: after dark, from 17:00. "
            "This hour alone is less favourable, but laundry needs 4 suitable "
            "hours in a row. Best time in the forecast: tomorrow 07:00 to "
            "17:00, less favourable (air at 10 °C, laundry dries slowly; "
            "humidity 70%; little sunshine (0 W/m²))."
        ),
        "today_date": "2026-12-26",
        "today_summary": None,
        "tomorrow_summary": (
            "Start between 07:00 and 13:00 · Not ideal: humid, cool air"
        ),
        "bring_in_before": None,
        "bring_in_summary": None,
        "reasons": ["dark"],
        "current_conditions": "less_favourable",
        "current_reasons": ["cold_air", "humidity", "low_sun"],
        "suitable_until": START + 3 * HOUR,
        "minimum_hours": 4,
        # 07:00 to 17:00 in Athens tomorrow, as long as it is light.
        "best_start": START + 17 * HOUR,
        "best_end": START + 27 * HOUR,
        "best_level": "less_favourable",
        "next_start": START + 17 * HOUR,
        "next_end": START + 27 * HOUR,
        "next_level": "less_favourable",
        "forecast_until": START + 48 * HOUR,
        "not_checked": [],
        "text_language": "en",
        "device_class": "enum",
        "attribution": (
            "Weather data by Open-Meteo.com (CC BY 4.0), adapted by SkyLuma."
        ),
        "friendly_name": "SkyLuma Home Laundry drying",
    }

    entry = entity_registry.async_get(LAUNDRY)
    assert entry is not None
    assert entry.unique_id == f"{mock_config_entry.entry_id}_laundry_drying"
    assert entry.translation_key == "laundry_drying"
    assert entry.disabled_by is None
    assert entry.entity_category is None


async def test_favourable_now_and_the_best_time(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    server.weather = drying_weather()
    server.serve()
    await setup_integration(hass, mock_config_entry)

    found = state(hass, LAUNDRY)
    assert found.state == "favourable"
    attributes = found.attributes
    assert attributes["summary"] == "Dry for 4 hours · Start by 17:00"
    assert attributes["reasons"] == []
    assert attributes["current_conditions"] == "favourable"
    # Until the sun sets today; tomorrow's time is longer and ranked first.
    assert attributes["suitable_until"] == START + 7 * HOUR
    assert (attributes["next_start"], attributes["next_end"]) == (
        START,
        START + 7 * HOUR,
    )
    assert (attributes["best_start"], attributes["best_end"]) == (
        START + 17 * HOUR,
        START + 31 * HOUR,
    )
    assert attributes["best_level"] == attributes["next_level"] == "favourable"
    assert attributes["explanation"] == (
        "Favourable for hanging laundry out now: the next 4 hours pass every "
        "check. Best time in the forecast: tomorrow 07:00 to 21:00, favourable. "
        "Earlier: now until 21:00 (start by 17:00), favourable."
    )


async def test_favourable_hour_before_rain_is_not_a_favourable_state(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    server.weather = drying_weather(h2=RAIN)
    server.serve()
    await setup_integration(hass, mock_config_entry)

    found = state(hass, LAUNDRY)
    assert found.state == "unfavourable"
    assert found.attributes["reasons"] == ["rain"]
    assert found.attributes["current_conditions"] == "favourable"
    assert found.attributes["current_reasons"] == []
    assert found.attributes["suitable_until"] == START + 2 * HOUR
    assert found.attributes["explanation"].startswith(
        "Unfavourable for hanging laundry out now: too wet (70% chance of "
        "precipitation, up to 1.2 mm per hour), from 16:00. This hour alone is "
        "favourable, but laundry needs 4 suitable hours in a row."
    )


async def test_follows_the_clock_between_answers_without_a_request(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    # Rain from 17:00 UTC: four dry hours are ahead until 13:00 has passed.
    server.weather = drying_weather(h5=RAIN)
    server.serve()
    await setup_integration(hass, mock_config_entry)
    assert state(hass, LAUNDRY).state == "favourable"
    seen = watch(hass)

    # The regular request at 12:48 brings the same forecast and changes nothing.
    await advance(hass, recorded_time, REFRESH)
    assert server.requests == 3
    assert seen == []

    # 13:00 has passed: the fifth hour from now is the wet one.
    await advance(
        hass, recorded_time, START + HOUR + timedelta(seconds=2) - NOW - REFRESH
    )
    assert server.requests == 3
    assert seen == ["unfavourable"]
    found = state(hass, LAUNDRY)
    assert found.attributes["reasons"] == ["rain"]
    assert found.attributes["current_conditions"] == "favourable"


@pytest.mark.parametrize(
    ("name", "midnight"),
    [
        # 18:30 and 18:15 UTC: inside a forecast hour.
        ("Asia/Kolkata", START + timedelta(hours=6, minutes=30)),
        ("Asia/Kathmandu", START + timedelta(hours=6, minutes=15)),
    ],
)
async def test_tomorrow_becomes_today_at_the_locations_midnight(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
    name: str,
    midnight: datetime,
) -> None:
    zone = ZoneInfo(name)
    weather = drying_weather()
    weather["timezone"] = name
    weather["utcOffsetSeconds"] = int(NOW.astimezone(zone).utcoffset().total_seconds())
    today = START.astimezone(zone).date()
    weather["daylight"] = [
        sun_entry(today + timedelta(days=ahead), zone, (7, 0), (21, 0))
        for ahead in range(5)
    ]
    server.weather = weather
    server.serve()
    await setup_integration(hass, mock_config_entry)
    # The regular requests go on until a minute before midnight.
    while (left := midnight - timedelta(minutes=1) - dt_util.utcnow()) > REFRESH:
        await advance(hass, recorded_time, REFRESH)
    await advance(hass, recorded_time, left)
    before = state(hass, LAUNDRY).attributes
    assert " Tomorrow 0" in before["summary"]
    assert "Best time in the forecast: tomorrow" in before["explanation"]
    requests = server.requests

    await advance(hass, recorded_time, timedelta(minutes=1, seconds=2))

    after = state(hass, LAUNDRY).attributes
    assert " from 0" in after["summary"]
    assert "tomorrow" not in after["summary"].lower()
    assert "today" in after["explanation"]
    assert after["next_start"] == before["next_start"]
    assert server.requests == requests


async def test_new_forecast_changes_it_at_once(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    server.weather = drying_weather()
    server.serve()
    await setup_integration(hass, mock_config_entry)
    assert state(hass, LAUNDRY).state == "favourable"

    server.weather = drying_weather(h1={"humidity": 72})
    server.serve()
    await advance(hass, recorded_time, REFRESH)

    found = state(hass, LAUNDRY)
    assert found.state == "less_favourable"
    assert found.attributes["reasons"] == ["humidity"]


async def test_forecast_that_grows_old_is_not_judged_by(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    server.weather = drying_weather()
    server.serve()
    await setup_integration(hass, mock_config_entry)
    assert state(hass, LAUNDRY).state == "favourable"

    # The server stops answering for weather. The last forecast is used for
    # six hours and no longer.
    server.weather = None
    server.serve()
    seen = watch(hass)
    for _ in range(11):
        await advance(hass, recorded_time, REFRESH)
    assert state(hass, LAUNDRY).state != STATE_UNKNOWN
    for _ in range(2):
        await advance(hass, recorded_time, REFRESH)

    found = state(hass, LAUNDRY)
    assert found.state == STATE_UNKNOWN
    assert "unavailable" not in seen
    assert found.attributes["reasons"] == ["no_forecast"]
    assert found.attributes["current_conditions"] == "unknown"
    assert found.attributes["best_start"] is None
    assert found.attributes["explanation"] == (
        "No weather forecast is in use, so drying laundry outside cannot be judged."
    )


async def test_missing_data_is_unknown_with_the_reason(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    server.weather = drying_weather(h0={"humidity": None}, h1={"humidity": None})
    server.serve()
    await setup_integration(hass, mock_config_entry)

    found = state(hass, LAUNDRY)
    assert found.state == STATE_UNKNOWN
    assert found.attributes["reasons"] == ["missing_humidity"]
    assert found.attributes["current_conditions"] == "unknown"
    assert found.attributes["current_reasons"] == ["missing_humidity"]
    # The hours that can be judged are still suggested.
    assert found.attributes["next_start"] == START + 2 * HOUR


async def test_provider_without_solar_radiation(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    weather = drying_weather()
    weather["provider"] = "openweather"
    weather["capabilities"] = {"supportsSolarRadiation": False}
    for hour in weather["hourly"]:
        hour.update(icon="01d", conditionId=800, solarRadiation=None)
    server.weather = weather
    server.serve()
    await setup_integration(hass, mock_config_entry)

    found = state(hass, LAUNDRY)
    assert found.state == "favourable"
    assert found.attributes["not_checked"] == ["solar_radiation"]
    assert found.attributes["explanation"].endswith("Not checked: sunshine.")
    assert found.attributes["attribution"] == (
        "Weather data by OpenWeather, provided through SkyLuma."
    )


async def test_location_that_asks_open_meteo_itself(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    # Open-Meteo's own recorded answers, at the moment they hold.
    recorded_time.move_to(DIRECT_NOW)
    aioclient_mock.get(AIR_QUALITY_URL, json=load("air_quality", "belgium"))
    aioclient_mock.get(FORECAST_URL, json=open_meteo_weather())
    entry = direct_entry()
    await setup_integration(hass, entry)

    found = state(hass, LAUNDRY)
    # Every member the rules read is in Open-Meteo's own answer.
    assert found.attributes["not_checked"] == []
    assert not any(
        reason.startswith(("missing_", "forecast_", "no_"))
        for reason in found.attributes["reasons"]
    )
    assert found.state in ("favourable", "less_favourable", "unfavourable")
    assert found.attributes["forecast_until"] is not None
    assert found.attributes["attribution"] == (
        "Weather data by Open-Meteo.com (CC BY 4.0)."
    )
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["laundry"]["level"] == found.state


async def test_sentence_follows_the_unit_system_at_once(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)
    assert "air at 10 °C" in state(hass, LAUNDRY).attributes["explanation"]

    await async_update_config(
        hass, {"unit_system": "us_customary", "update_units": False}
    )
    await hass.async_block_till_done()

    assert "air at 50 °F" in state(hass, LAUNDRY).attributes["explanation"]


async def test_diagnostics_hold_the_summary(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    server.weather = drying_weather(h2=RAIN)
    server.serve()
    await setup_integration(hass, mock_config_entry)

    diagnostics = await async_get_config_entry_diagnostics(hass, mock_config_entry)

    assert diagnostics["laundry"] == {
        "level": "unfavourable",
        "reasons": ["rain"],
        "current_conditions": "favourable",
        "current_reasons": [],
        "suitable_until": START + 2 * HOUR,
        "minimum_hours": 4,
        "best_start": START + 17 * HOUR,
        "best_end": START + 31 * HOUR,
        "best_level": "favourable",
        "next_start": START + 3 * HOUR,
        "next_end": START + 7 * HOUR,
        "next_level": "favourable",
        "forecast_until": START + 48 * HOUR,
        "not_checked": [],
        "next_change_at": START + HOUR,
    }


async def test_explanation_is_not_recorded(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)
    entity = hass.data["sensor"].get_entity(LAUNDRY)
    assert entity is not None
    assert {"summary", "explanation"} <= entity._unrecorded_attributes


async def test_set_up_exactly_on_the_hour_does_not_stay_favourable(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    # 13:00:00.000000 UTC: favourable until 17:00, rain after. At this very
    # moment four hours are ahead; a moment later the wet hour counts.
    recorded_time.move_to(START + HOUR)
    server.weather = drying_weather(h5=RAIN)
    server.serve()
    await setup_integration(hass, mock_config_entry)
    assert state(hass, LAUNDRY).state == "favourable"
    asked = server.requests
    seen = watch(hass)

    await advance(hass, recorded_time, timedelta(seconds=2))
    assert seen == ["unfavourable"]
    assert state(hass, LAUNDRY).attributes["reasons"] == ["rain"]

    # And then nothing until the next hour begins: no loop, no request.
    await advance(hass, recorded_time, timedelta(minutes=20))
    assert seen == ["unfavourable"]
    assert server.requests == asked


async def test_on_the_hour_nothing_is_written_when_nothing_changes(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    recorded_time.move_to(START + HOUR)
    server.weather = drying_weather()
    server.serve()
    await setup_integration(hass, mock_config_entry)
    asked = server.requests
    seen = watch(hass)

    await advance(hass, recorded_time, timedelta(minutes=20))
    assert seen == []
    assert server.requests == asked


async def test_earliest_time_today_is_named_beside_three_better_ones(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    # Humid until the sun sets at 21:00; the next two days hold three
    # favourable times.
    wet = {"precipitationAmount": 1.0}
    server.weather = drying_weather(
        **{f"h{index}": {"humidity": 70} for index in range(8)}, h23=wet
    )
    server.serve()
    await setup_integration(hass, mock_config_entry)

    found = state(hass, LAUNDRY)
    assert found.state == "less_favourable"
    assert found.attributes["next_start"] == START
    assert found.attributes["next_end"] == START + 7 * HOUR
    assert found.attributes["next_level"] == "less_favourable"
    assert found.attributes["best_level"] == "favourable"
    assert found.attributes["best_start"] > START + 7 * HOUR
    assert (
        "Earlier: now until 21:00 (start by 17:00), less favourable."
        in (found.attributes["explanation"])
    )
