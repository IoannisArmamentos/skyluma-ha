"""The riding sensor in Home Assistant: states, attributes and when it is written."""

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.config.core import async_update_config
from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.diagnostics import async_get_config_entry_diagnostics

from .conftest import advance, setup_integration
from .test_laundry_sensor import LAUNDRY, REFRESH
from .test_source import (
    AIR_QUALITY_URL,
    FORECAST_URL,
    NOW as DIRECT_NOW,
    direct_entry,
    load,
    open_meteo_weather,
)
from .test_weather import NOW, START, Server, state
from .weather_data import HOUR, environment_answer, hour_entry, stamp, weather_answer

RIDING = "sensor.skyluma_home_motorcycle_riding"
RAIN = {"precipitationProbability": 80, "precipitationAmount": 2.4}
WEATHER_CREDIT = "Weather data by Open-Meteo.com (CC BY 4.0), adapted by SkyLuma."
AIR_CREDIT = (
    "Air quality forecast from CAMS by Open-Meteo.com (CC BY 4.0), adapted by SkyLuma."
)

pytestmark = pytest.mark.usefixtures("recorded_time")


@pytest.fixture
def server(aioclient_mock: AiohttpClientMocker) -> Server:
    """Return a server with full answers."""
    return Server(aioclient_mock)


def riding_weather(first: int = -3, **changed: dict[str, Any]) -> dict[str, Any]:
    """Return a forecast that suits riding from 14:00 to sunset at 17:00 in Athens.

    It begins three hours before the present one, or at hour `first`. `h2={...}`
    changes the hour from 16:00.
    """
    weather = weather_answer(START)
    weather["hourly"] = [
        hour_entry(
            START + index * HOUR,
            **{
                "temperature": 18.0,
                "feelsLike": 18.0,
                "icon": "1",
                **changed.get(f"h{index}", {}),
            },
        )
        for index in range(first, 48)
    ]
    return weather


async def serve(server: Server, weather: dict[str, Any]) -> None:
    server.weather = weather
    server.serve()


def watch(hass: HomeAssistant, entity_id: str = RIDING) -> list[str]:
    """Return a list that receives every state the sensor takes from now on."""
    seen: list[str] = []

    @callback
    def note(event: Event[EventStateChangedData]) -> None:
        if (new := event.data["new_state"]) is not None:
            seen.append(new.state)

    async_track_state_change_event(hass, entity_id, note)
    return seen


async def test_state_and_attributes(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    await serve(server, riding_weather())
    await setup_integration(hass, mock_config_entry)

    found = state(hass, RIDING)
    assert found.state == "favourable"
    assert dict(found.attributes) == {
        "options": ["favourable", "less_favourable", "unfavourable"],
        "summary": "Dry · Gusts 22 km/h · Start by 16:00",
        "explanation": (
            "Favourable weather for riding now: the next hour passes every "
            "check. Forecast wind up to 11 km/h, gusts up to 22 km/h. Best time in "
            "the forecast: tomorrow 07:00 to 17:00, favourable. Earlier: now "
            "until 17:00 (start by 16:00), favourable."
        ),
        "today_date": "2026-12-26",
        "today_summary": "Until 17:00 · Gusts up to 22 km/h",
        "tomorrow_summary": "07:00–17:00 · Gusts up to 22 km/h",  # noqa: RUF001
        "reasons": [],
        "current_conditions": "favourable",
        "current_reasons": [],
        # Dark from 17:00, which is less favourable, and no obstacle at night.
        "suitable_until": START + 48 * HOUR,
        "minimum_hours": 1,
        "best_start": START + 17 * HOUR,
        "best_end": START + 27 * HOUR,
        "best_level": "favourable",
        "next_start": START,
        "next_end": START + 3 * HOUR,
        "next_level": "favourable",
        "forecast_until": START + 48 * HOUR,
        "not_checked": [],
        "text_language": "en",
        "device_class": "enum",
        "attribution": f"{WEATHER_CREDIT} {AIR_CREDIT}",
        "friendly_name": "SkyLuma Home Motorcycle riding",
    }

    entry = entity_registry.async_get(RIDING)
    assert entry is not None
    assert entry.unique_id == f"{mock_config_entry.entry_id}_motorcycle_riding"
    assert entry.translation_key == "motorcycle_riding"
    assert entry.disabled_by is None
    assert entry.entity_category is None


@pytest.mark.parametrize(
    ("changed", "expected", "reasons", "summary"),
    [
        (
            {"h0": {"temperature": 7.0}},
            "less_favourable",
            ["cold_air"],
            "Cold · 7 °C · Better from 15:00",
        ),
        (
            {"h1": RAIN},
            "unfavourable",
            ["rain"],
            "Rain at 15:00 · Improves from 16:00",
        ),
        (
            {"h0": {"windGusts": 19.0}},
            "unfavourable",
            ["gusts"],
            "Strong gusts · 68 km/h · Good from 15:00",
        ),
        (
            {"h0": {"windSpeed": 16.0, "windGusts": None}},
            "less_favourable",
            ["wind"],
            "Strong wind · 58 km/h · Better from 15:00",
        ),
        (
            {"h0": {"windSpeed": None}},
            STATE_UNKNOWN,
            ["missing_wind"],
            "Wind data missing · Good from 15:00",
        ),
    ],
)
async def test_other_states(
    hass: HomeAssistant,
    server: Server,
    mock_config_entry: MockConfigEntry,
    changed: dict[str, Any],
    expected: str,
    reasons: list[str],
    summary: str,
) -> None:
    await serve(server, riding_weather(**changed))
    await setup_integration(hass, mock_config_entry)

    found = state(hass, RIDING)
    assert found.state == expected
    assert found.attributes["reasons"] == reasons
    assert found.attributes["summary"] == summary


async def test_follows_the_clock_without_a_request(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    await serve(server, riding_weather(h2=RAIN))
    await setup_integration(hass, mock_config_entry)
    assert state(hass, RIDING).state == "favourable"
    seen = watch(hass)

    # The regular request at 12:48 brings the same forecast and changes nothing.
    await advance(hass, recorded_time, REFRESH)
    assert server.requests == 3
    assert seen == []

    # 13:00 has passed: a ride now reaches into the wet hour.
    await advance(
        hass, recorded_time, START + HOUR + timedelta(seconds=2) - NOW - REFRESH
    )
    assert server.requests == 3
    assert seen == ["unfavourable"]
    assert state(hass, RIDING).attributes["current_conditions"] == "favourable"


async def test_rain_of_hours_a_new_answer_no_longer_has(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    # The answer begins with the present, wet hour. What was before is unknown.
    await serve(server, riding_weather(0, h0={"precipitationAmount": 0.5}))
    await setup_integration(hass, mock_config_entry)
    assert state(hass, RIDING).attributes["reasons"] == ["rain", "recent_rain"]

    # The next one begins with the hour after it.
    await serve(server, riding_weather(1))
    await advance(hass, recorded_time, START + HOUR + timedelta(seconds=2) - NOW)
    found = state(hass, RIDING)
    assert found.state == "less_favourable"
    assert found.attributes["reasons"] == ["recent_rain"]
    # Three hours after the rain it is dark, so the next day is the first.
    assert found.attributes["summary"] == "Recent rain · Better tomorrow 07:00"

    # It is kept in memory only: after a reload it is said not to be known.
    await hass.config_entries.async_reload(mock_config_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    found = state(hass, RIDING)
    assert found.state == "favourable"
    assert found.attributes["summary"] == (
        "Dry, recent rain unchecked · Start by 16:00"
    )
    assert "recent_rain" in found.attributes["not_checked"]


async def test_outage_and_recovery(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    await serve(server, riding_weather())
    await setup_integration(hass, mock_config_entry)
    server.weather = None
    server.serve()
    seen = watch(hass)
    for _ in range(13):
        await advance(hass, recorded_time, REFRESH)

    found = state(hass, RIDING)
    assert found.state == STATE_UNKNOWN
    assert "unavailable" not in seen
    assert found.attributes["reasons"] == ["no_forecast"]
    assert found.attributes["summary"] == "No current forecast"
    assert found.attributes["next_start"] is None
    assert "attribution" not in found.attributes

    await serve(server, riding_weather())
    await advance(hass, recorded_time, REFRESH)
    # Dark by now.
    assert state(hass, RIDING).state == "less_favourable"
    assert state(hass, RIDING).attributes["reasons"] == ["dark"]


async def test_air_quality_that_fails_leaves_the_weather_judged(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    environment = environment_answer(START)
    environment["fetchedAt"] = stamp(NOW)
    environment["hourly"][0]["usAqiCategory"] = "hazardous"
    server.environment = environment
    await serve(server, riding_weather())
    await setup_integration(hass, mock_config_entry)
    assert state(hass, RIDING).state == "unfavourable"
    assert state(hass, RIDING).attributes["reasons"] == ["air_quality"]

    server.environment = None
    server.serve()
    for _ in range(4):
        await advance(hass, recorded_time, REFRESH)
    # 14:18: the last answer is two hours old.
    await advance(hass, recorded_time, timedelta(minutes=1))
    found = state(hass, RIDING)
    # 16:18 in Athens: a ride now ends after sunset, which is all that is left.
    assert found.state == "less_favourable"
    assert found.attributes["reasons"] == ["dark"]
    assert found.attributes["not_checked"] == ["air_quality"]
    assert found.attributes["attribution"] == WEATHER_CREDIT


async def test_only_what_concerns_it_writes_it(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    await serve(server, riding_weather())
    await setup_integration(hass, mock_config_entry)
    riding, laundry = watch(hass), watch(hass, LAUNDRY)

    # Humidity concerns laundry, visibility riding.
    await serve(server, riding_weather(h1={"humidity": 90}))
    await advance(hass, recorded_time, REFRESH)
    assert riding == []
    assert len(laundry) == 1

    # 13:00 has passed in between, which both follow.
    await serve(server, riding_weather(h1={"humidity": 90}, h5={"visibility": 500}))
    laundry.clear()
    await advance(hass, recorded_time, timedelta(minutes=12))
    before = len(laundry)
    await advance(hass, recorded_time, timedelta(minutes=19))
    assert riding
    assert len(laundry) == before


async def test_units_change_at_once(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    await serve(server, riding_weather(h0={"visibility": 900.0, "temperature": 5.0}))
    await setup_integration(hass, mock_config_entry)
    said = state(hass, RIDING).attributes["explanation"]
    assert "air at 5 °C" in said
    assert "visibility 900 m" in said

    await async_update_config(
        hass, {"unit_system": "us_customary", "update_units": False}
    )
    await hass.async_block_till_done()

    said = state(hass, RIDING).attributes["explanation"]
    assert "air at 41 °F" in said
    assert "visibility 2950 ft" in said
    assert "gusts up to 13 mph" in said


@pytest.mark.parametrize(
    ("system", "unit"), [("metric", "km/h"), ("us_customary", "mph")]
)
async def test_wind_is_worded_in_the_unit_of_the_wind_sensors(
    hass: HomeAssistant,
    server: Server,
    mock_config_entry: MockConfigEntry,
    system: str,
    unit: str,
) -> None:
    await async_update_config(hass, {"unit_system": system, "update_units": False})
    weather = riding_weather()
    for hour in weather["hourly"]:
        hour["windGusts"] = 20.0
    weather["current"]["windGusts"] = 20.0
    await serve(server, weather)
    await setup_integration(hass, mock_config_entry)

    sensor = state(hass, "sensor.skyluma_home_wind_gusts")
    assert sensor.attributes["unit_of_measurement"] == unit
    said = f"{float(sensor.state):.0f} {unit}"
    # The same for riding and for laundry.
    assert said in state(hass, RIDING).attributes["summary"]
    for entity_id in (RIDING, LAUNDRY):
        assert f"gusts {said}" in state(hass, entity_id).attributes["explanation"]


async def test_openweather_without_gusts(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    weather = riding_weather()
    weather["provider"] = "openweather"
    for hour in weather["hourly"]:
        hour.update(icon="01d", conditionId=800, windSpeed=12.0, windGusts=None)
    await serve(server, weather)
    await setup_integration(hass, mock_config_entry)

    found = state(hass, RIDING)
    assert found.state == "less_favourable"
    assert found.attributes["reasons"] == ["wind_gusts_unknown"]
    assert found.attributes["not_checked"] == ["gusts"]
    assert found.attributes["summary"] == "Gusts unknown · Wind 43 km/h"
    assert found.attributes["attribution"] == (
        f"Weather data by OpenWeather, provided through SkyLuma. {AIR_CREDIT}"
    )


async def test_location_that_asks_open_meteo_itself(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    recorded_time.move_to(DIRECT_NOW)
    aioclient_mock.get(AIR_QUALITY_URL, json=load("air_quality", "belgium"))
    aioclient_mock.get(FORECAST_URL, json=open_meteo_weather())
    entry = direct_entry()
    await setup_integration(hass, entry)

    # One request for each forecast, as without this sensor.
    assert len(aioclient_mock.mock_calls) == 2
    found = state(hass, RIDING)
    assert found.state in ("favourable", "less_favourable", "unfavourable")
    # Everything else the rules read is in Open-Meteo's own answers.
    assert set(found.attributes["not_checked"]) <= {"recent_rain", "air_quality"}
    assert found.attributes["attribution"] == (
        "Weather data by Open-Meteo.com (CC BY 4.0). "
        "Air quality forecast from CAMS by Open-Meteo.com (CC BY 4.0)."
    )
    diagnostics = await async_get_config_entry_diagnostics(hass, entry)
    assert diagnostics["motorcycle"]["level"] == found.state


async def test_diagnostics_hold_the_summary(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    await serve(server, riding_weather(h1=RAIN))
    await setup_integration(hass, mock_config_entry)

    diagnostics = await async_get_config_entry_diagnostics(hass, mock_config_entry)

    attributes = state(hass, RIDING).attributes
    held = dict(diagnostics["motorcycle"])
    assert held.pop("level") == "unfavourable"
    assert held.pop("uses_air_quality") is True
    assert held.pop("next_change_at") == START + HOUR
    assert held == {name: attributes[name] for name in held}
    assert "summary" not in held


async def test_texts_are_not_recorded(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)
    entity = hass.data["sensor"].get_entity(RIDING)
    assert entity is not None
    assert {"summary", "explanation"} <= entity._unrecorded_attributes


async def test_set_up_exactly_on_the_hour_does_not_stay_favourable(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    recorded_time.move_to(START + HOUR)
    await serve(server, riding_weather(h2=RAIN))
    await setup_integration(hass, mock_config_entry)
    assert state(hass, RIDING).state == "favourable"
    asked = server.requests
    seen = watch(hass)

    await advance(hass, recorded_time, timedelta(seconds=2))
    assert seen == ["unfavourable"]
    # And then nothing until the next hour begins: no loop, no request.
    await advance(hass, recorded_time, timedelta(minutes=20))
    assert seen == ["unfavourable"]
    assert server.requests == asked
