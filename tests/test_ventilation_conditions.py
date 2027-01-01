"""The sensor for the outdoor air in Home Assistant, beside the recommendation."""

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.config.core import async_update_config
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import (
    CONF_INDOOR_PM25,
    CONF_MIN_OUTDOOR_TEMPERATURE,
)
from custom_components.skyluma.diagnostics import async_get_config_entry_diagnostics

from .conftest import advance, make_entry, setup_integration
from .test_feedback import FEEDBACK, INDOOR, RATINGS, set_indoor
from .test_laundry_sensor import LAUNDRY, REFRESH
from .test_motorcycle_sensor import (
    AIR_CREDIT,
    RIDING,
    WEATHER_CREDIT,
    riding_weather,
    watch,
)
from .test_weather import NOW, START, Server, state
from .weather_data import HOUR, environment_answer, stamp

CONDITIONS = "sensor.skyluma_home_ventilation_conditions"
ADVICE = "sensor.skyluma_home_ventilation_recommendation"
DASH = "\N{EN DASH}"

pytestmark = pytest.mark.usefixtures("recorded_time")


@pytest.fixture
def server(aioclient_mock: AiohttpClientMocker) -> Server:
    """Return a server with full answers."""
    return Server(aioclient_mock)


async def begin(
    hass: HomeAssistant,
    server: Server,
    options: dict[str, Any] | None = None,
    **changed: dict[str, Any],
) -> MockConfigEntry:
    """Set up a location with mild weather; `h2={...}` changes the hour at 16:00."""
    server.weather = riding_weather(**changed)
    server.weather["current"]["temperature"] = 18.0
    server.serve()
    entry = make_entry(options)
    await setup_integration(hass, entry)
    return entry


def cold(first: int = -3, last: int = 48, degrees: float = 8.0) -> dict[str, Any]:
    return {f"h{at}": {"temperature": degrees} for at in range(first, last)}


async def test_state_and_attributes_without_an_indoor_sensor(
    hass: HomeAssistant, entity_registry: er.EntityRegistry, server: Server
) -> None:
    entry = await begin(hass, server)
    found = state(hass, CONDITIONS)
    assert found.state == "favourable"
    assert dict(found.attributes) == {
        "options": ["favourable", "less_favourable", "unfavourable"],
        "summary": "Good outdoor air · Throughout the forecast",
        "explanation": (
            "Outdoor conditions are favourable for ventilating this hour. Best "
            "outdoor conditions in the forecast: tomorrow 06:00 to 22:00. Favourable "
            "before that: now until 22:00. This is about the outdoor air only, not "
            "about whether your rooms need ventilating."
        ),
        "today_date": "2026-12-26",
        "today_summary": "Favourable until 22:00",
        "tomorrow_summary": f"Favourable 06:00{DASH}22:00",
        "reasons": [],
        "current_conditions": "favourable",
        "current_reasons": [],
        "suitable_until": START + 48 * HOUR,
        "minimum_hours": 1,
        "best_start": START + 16 * HOUR,
        "best_end": START + 32 * HOUR,
        "best_level": "favourable",
        "next_start": START,
        "next_end": START + 8 * HOUR,
        "next_level": "favourable",
        "forecast_until": START + 48 * HOUR,
        "not_checked": [],
        "text_language": "en",
        "device_class": "enum",
        "attribution": f"{WEATHER_CREDIT} {AIR_CREDIT}",
        "friendly_name": "SkyLuma Home Ventilation conditions",
    }
    registered = entity_registry.async_get(CONDITIONS)
    assert registered is not None
    assert registered.unique_id == f"{entry.entry_id}_ventilation_conditions"
    assert registered.disabled_by is None
    # Good air outside is no advice: that still needs a sensor.
    advice = state(hass, ADVICE)
    assert advice.state == "insufficient_data"
    assert advice.attributes["indoor_sensor_problem"] == "not_configured"
    assert state(hass, FEEDBACK).state == "no_recommendation"


async def test_cold_is_less_favourable_beside_do_not_ventilate(
    hass: HomeAssistant, server: Server
) -> None:
    await set_indoor(hass, "80")
    options = {CONF_INDOOR_PM25: INDOOR, CONF_MIN_OUTDOOR_TEMPERATURE: 14.0}
    entry = make_entry(options)
    weather = riding_weather(**cold())
    weather["current"]["temperature"] = 8.0
    server.weather = weather
    server.serve()
    await setup_integration(hass, entry)

    assert state(hass, ADVICE).state == "do_not_ventilate"
    found = state(hass, CONDITIONS)
    assert found.state == "less_favourable"
    assert found.attributes["summary"] == "8 °C, below 14 °C minimum"
    assert (
        "8 °C outside, below your minimum of 14 °C" in found.attributes["explanation"]
    )
    for key in ("best_start", "next_start", "suitable_until"):
        assert found.attributes[key] is None
    for key in ("today_summary", "tomorrow_summary"):
        assert found.attributes[key].startswith("Less favourable ")
        assert found.attributes[key].endswith(" · 8 °C, below 14 °C minimum")


async def test_it_follows_the_measurements_of_the_recommendation(
    hass: HomeAssistant, server: Server
) -> None:
    """The present temperature counts, not that of the forecast hour."""
    weather = riding_weather()
    weather["current"]["temperature"] = 11.0
    server.weather = weather
    server.serve()
    await set_indoor(hass, "80")
    await setup_integration(hass, make_entry({CONF_INDOOR_PM25: INDOOR}))
    assert state(hass, ADVICE).state == "do_not_ventilate"
    assert state(hass, CONDITIONS).state == "less_favourable"
    assert state(hass, CONDITIONS).attributes["summary"] == (
        "11 °C, below 12 °C minimum · Better from 15:00"
    )


@pytest.mark.parametrize(
    "bad", [{"icon": "95"}, {"windGusts": 19.0}, {"europeanAqiCategory": "very-poor"}]
)
async def test_the_advice_does_not_know_what_else_is_bad_outdoors(
    hass: HomeAssistant, server: Server, bad: dict[str, Any]
) -> None:
    """Both states are told apart, and the card shows them together."""
    index = "europeanAqiCategory" in bad
    if index:
        for reading in (server.environment["current"], *server.environment["hourly"]):
            reading.update(bad)
    await set_indoor(hass, "80")
    changed = {} if index else {f"h{at}": bad for at in range(-3, 48)}
    await begin(hass, server, {CONF_INDOOR_PM25: INDOOR}, **changed)
    assert state(hass, ADVICE).state == "ventilate"
    assert state(hass, CONDITIONS).state == "unfavourable"
    assert state(hass, CONDITIONS).attributes["summary"]
    assert state(hass, CONDITIONS).attributes["today_summary"] is None


@pytest.mark.parametrize("silent", [STATE_UNAVAILABLE, STATE_UNKNOWN, "broken"])
async def test_a_silent_sensor_changes_the_advice_alone(
    hass: HomeAssistant, server: Server, silent: str
) -> None:
    await set_indoor(hass, "80")
    await begin(hass, server, {CONF_INDOOR_PM25: INDOOR})
    assert state(hass, ADVICE).state == "ventilate"
    before = state(hass, CONDITIONS)
    seen = watch(hass, CONDITIONS)

    await set_indoor(hass, silent)
    await hass.async_block_till_done()
    advice = state(hass, ADVICE)
    assert advice.state == "insufficient_data"
    assert advice.attributes["indoor_sensor_problem"] not in (None, "not_configured")
    assert state(hass, CONDITIONS) == before
    assert seen == []


async def test_indoor_readings_and_the_new_sensor_do_not_meet(
    hass: HomeAssistant, server: Server, entity_registry: er.EntityRegistry
) -> None:
    """The advice and its feedback are the same with the new sensor disabled."""
    await set_indoor(hass, "80")
    entry = await begin(hass, server, {CONF_INDOOR_PM25: INDOOR})
    names = (ADVICE, FEEDBACK, RATINGS, LAUNDRY, RIDING)

    def shown() -> list[Any]:
        return [
            (state(hass, name).state, state(hass, name).attributes) for name in names
        ]

    before = shown()
    entity_registry.async_update_entity(
        CONDITIONS, disabled_by=er.RegistryEntryDisabler.USER
    )
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get(CONDITIONS) is None
    assert shown() == before


async def test_zero_measurements_are_shown_and_judged(
    hass: HomeAssistant, server: Server
) -> None:
    assert server.environment is not None
    for hour in (server.environment["current"], *server.environment["hourly"]):
        hour["pm25"] = 0.0
    await set_indoor(hass, "0")
    await begin(hass, server, {CONF_INDOOR_PM25: INDOOR})

    advice = state(hass, ADVICE)
    assert advice.state == "no_action_needed"
    for side in ("indoor_pm25", "outdoor_pm25"):
        assert advice.attributes[side] == 0.0
        assert advice.attributes[f"{side}_status"] == "fresh"
    assert state(hass, "sensor.skyluma_home_outdoor_pm2_5").state == "0.0"
    assert state(hass, CONDITIONS).state == "favourable"


@pytest.mark.parametrize("entity_id", [CONDITIONS, LAUNDRY, RIDING])
async def test_without_a_forecast_there_is_no_day_to_tell_of(
    hass: HomeAssistant, server: Server, entity_id: str
) -> None:
    server.weather = None
    server.serve()
    await setup_integration(hass, make_entry())

    found = state(hass, entity_id)
    assert found.state == STATE_UNKNOWN
    assert found.attributes["reasons"] == ["no_forecast"]
    for name in ("today_date", "today_summary", "tomorrow_summary"):
        assert found.attributes[name] is None


async def test_follows_the_clock_without_a_request(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, server: Server
) -> None:
    await begin(hass, server, h1={"windGusts": 19.0})
    assert state(hass, CONDITIONS).attributes["summary"] == (
        "Good outdoor air · Until 15:00"
    )
    seen = watch(hass, CONDITIONS)
    await advance(hass, recorded_time, REFRESH)
    requests = server.requests
    assert seen == []
    await advance(
        hass, recorded_time, START + HOUR + timedelta(seconds=2) - NOW - REFRESH
    )
    assert server.requests == requests
    assert seen == ["unfavourable"]
    assert state(hass, CONDITIONS).attributes["summary"] == (
        "Strong gusts · Good from 16:00"
    )


async def test_air_quality_that_fails(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, server: Server
) -> None:
    await begin(hass, server)
    server.environment = None
    server.serve()
    for _ in range(4):
        await advance(hass, recorded_time, REFRESH)
    await advance(hass, recorded_time, timedelta(minutes=1))
    found = state(hass, CONDITIONS)
    assert found.state == STATE_UNKNOWN
    assert found.attributes["reasons"] == ["missing_pm25"]
    assert found.attributes["today_summary"] is None
    assert found.attributes["attribution"] == WEATHER_CREDIT

    environment = environment_answer(START)
    environment["fetchedAt"] = stamp(NOW + timedelta(hours=3))
    server.environment = environment
    server.serve()
    for _ in range(2):
        await advance(hass, recorded_time, REFRESH)
    assert state(hass, CONDITIONS).state == "favourable"


async def test_weather_that_fails(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, server: Server
) -> None:
    await begin(hass, server)
    server.weather = None
    server.serve()
    seen = watch(hass, CONDITIONS)
    for _ in range(13):
        await advance(hass, recorded_time, REFRESH)
    found = state(hass, CONDITIONS)
    assert found.state == STATE_UNKNOWN
    assert found.attributes["summary"] == "No current forecast"
    assert STATE_UNAVAILABLE not in seen


async def test_units_change_at_once(hass: HomeAssistant, server: Server) -> None:
    weather = riding_weather(**cold())
    weather["current"]["temperature"] = 8.0
    server.weather = weather
    server.serve()
    await setup_integration(hass, make_entry())
    await async_update_config(hass, {"unit_system": "us_customary"})
    await hass.async_block_till_done()
    assert state(hass, CONDITIONS).attributes["summary"] == "46 °F, below 54 °F minimum"


async def test_diagnostics(hass: HomeAssistant, server: Server) -> None:
    entry = await begin(hass, server)
    found = (await async_get_config_entry_diagnostics(hass, entry))[
        "ventilation_conditions"
    ]
    assert found["level"] == "favourable"
    assert found["uses_air_quality"] is True
    assert found["next_change_at"] == START + HOUR
