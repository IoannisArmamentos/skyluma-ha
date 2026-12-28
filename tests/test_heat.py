"""Tests for the heat outside, inside Home Assistant."""

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import CONF_INDOOR_HUMIDITY_THRESHOLD

from .conftest import advance, make_entry, setup_integration
from .test_dashboard import views
from .test_humidity import REASON, SENSORS, TEMPERATURE, UNITS, report, say, state
from .test_polling import LiveServer, live as live_server

pytestmark = pytest.mark.usefixtures("recorded_time")

live = live_server


async def start(
    hass: HomeAssistant, serve, *, outside: float, room: float, pm25: float = 40
) -> MockConfigEntry:
    """Set up a home with smoke in it. The recorded forecast has 80 % outdoors."""
    serve(outdoor_pm25=8, temperature=outside)
    report(hass, pm25=pm25, temperature=room, humidity=50)
    entry = make_entry({**SENSORS, CONF_INDOOR_HUMIDITY_THRESHOLD: 60.0})
    await setup_integration(hass, entry)
    return entry


async def pass_time(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, minutes: int
) -> None:
    """Let time pass in which only the PM2.5 sensor reports."""
    for _ in range(minutes // 5):
        await advance(hass, freezer, timedelta(minutes=5))
        hass.states.async_set(
            "sensor.pm25",
            "40",
            {"device_class": "pm25", "unit_of_measurement": "μg/m³"},
            force_update=True,
        )
        await hass.async_block_till_done()


async def test_smoke_on_a_hot_day(hass: HomeAssistant, serve) -> None:
    await start(hass, serve, outside=42, room=25)

    shown = state(hass)
    assert shown.state == "no_recommendation"
    assert shown.attributes["summary"] == "Indoor PM2.5 40 μg/m³ · Hot outside"
    assert shown.attributes["reasons"] == [
        "indoor_pm25_elevated",
        "outdoor_temperature_too_high",
    ]
    assert "hotter than the room at 25 °C" in shown.attributes["explanation"]
    assert state(hass, REASON).state == "indoor_pm25_elevated"


@pytest.mark.parametrize(("outside", "hot"), [(42, True), (20, False)])
async def test_details_of_the_dashboard_say_what_the_table_leaves_out(
    hass: HomeAssistant, serve, outside: float, hot: bool
) -> None:
    await start(hass, serve, outside=outside, room=25)
    _, details = views()
    cards = [card for part in details["sections"] for card in part["cards"]]
    (table,) = [card for card in cards if "| Outdoor PM2.5 |" in str(card)]

    said = Template(table["content"], hass).async_render()

    assert "| Outdoor °C | " in said
    assert ("It is too hot outside at present" in said) is hot


async def test_heat_alone_changes_nothing(hass: HomeAssistant, serve) -> None:
    await start(hass, serve, outside=42, room=25, pm25=8)

    assert state(hass).state == "no_action_needed"
    assert await say(hass, temperature=20) == "no_action_needed"


async def test_explanation_follows_the_temperature_of_the_room(
    hass: HomeAssistant, serve
) -> None:
    await start(hass, serve, outside=42, room=25)

    await say(hass, temperature=27)

    assert "the room at 27 °C" in state(hass).attributes["explanation"]


@pytest.mark.parametrize("gone", ["unavailable", "unknown", "silent"])
async def test_last_temperature_is_kept_for_six_hours(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    live: LiveServer,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
    gone: str,
) -> None:
    for hour in environment_response["hourly"]:
        hour["pm25"] = 8
    for hour in (weather_response["current"], *weather_response["hourly"]):
        hour["temperature"] = 33
    report(hass, pm25=40, temperature=25, humidity=50)
    await setup_integration(hass, make_entry(SENSORS))
    if gone != "silent":
        assert await say(hass, temperature=gone) == "no_recommendation"

    await pass_time(hass, recorded_time, 20)

    shown = state(hass)
    assert shown.state == "no_recommendation"
    # Named as what it was.
    assert "was at 25 °C at its last report" in shown.attributes["explanation"]

    await pass_time(hass, recorded_time, 105)
    shown = state(hass)
    assert shown.state == "no_recommendation"
    # After two hours nothing is calculated from it either.
    assert "was at 25 °C at its last report" in shown.attributes["explanation"]
    assert shown.attributes["indoor_absolute_humidity"] is None

    await pass_time(hass, recorded_time, 230)
    await advance(hass, recorded_time, timedelta(minutes=4, seconds=59))
    assert state(hass).state == "no_recommendation"
    # Then nothing is known of the room, which is said: advised up to 35 °C.
    await advance(hass, recorded_time, timedelta(seconds=3))
    shown = state(hass)
    assert shown.state == "ventilate"
    assert shown.attributes["summary"] == "Indoors: PM2.5 40 μg/m³ · Temp. unknown"
    assert "could not be checked" in shown.attributes["explanation"]
    assert "25 °C" not in shown.attributes["explanation"]

    assert await say(hass, temperature=25.1) == "no_recommendation"
    assert await say(hass, temperature=32) == "ventilate"
    assert state(hass).attributes["summary"] == "High indoor PM2.5 · 40 μg/m³"


async def test_old_temperature_does_not_allow_advice_in_great_heat(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    await start(hass, serve, outside=36, room=39)
    assert state(hass).state == "ventilate"

    await say(hass, temperature="unavailable")

    assert state(hass).state == "no_recommendation"
    said = state(hass).attributes["explanation"]
    assert "present temperature of the room is not known" in said
    assert "39" not in said
    assert await say(hass, temperature=39) == "ventilate"


async def test_nothing_is_kept_over_a_reload(hass: HomeAssistant, serve) -> None:
    entry = await start(hass, serve, outside=33, room=25)
    await say(hass, temperature="unavailable")

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert state(hass).state == "ventilate"
    assert "Temp. unknown" in state(hass).attributes["summary"]
    assert await say(hass, temperature=25) == "no_recommendation"


async def test_fahrenheit(hass: HomeAssistant, serve) -> None:
    hass.config.units = US_CUSTOMARY_SYSTEM
    serve(outdoor_pm25=8, temperature=30)
    report(hass, pm25=40, humidity=50)
    fahrenheit = {
        "device_class": "temperature",
        "unit_of_measurement": "°F",
    }
    hass.states.async_set(TEMPERATURE, "77", fahrenheit)
    await setup_integration(hass, make_entry(SENSORS))

    # 86 °F outside and 77 °F inside are exactly the limits.
    assert state(hass).state == "no_recommendation"
    assert (
        "at 86 °F, hotter than the room at 77 °F"
        in (state(hass).attributes["explanation"])
    )
    hass.states.async_set(TEMPERATURE, "77.2", fahrenheit)
    await hass.async_block_till_done()
    assert state(hass).state == "ventilate"
    assert UNITS[TEMPERATURE] == "°C"


async def test_no_further_request(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    serve,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    await start(hass, serve, outside=33, room=25)
    before = aioclient_mock.call_count

    for value in (26, "unavailable", 25, 30, 25):
        await say(hass, temperature=value)

    assert aioclient_mock.call_count == before
