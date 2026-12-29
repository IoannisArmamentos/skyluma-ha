"""Tests for telling one episode of bad air from the next.

A rating can raise the minimum and so end the very recommendation it was about.
Lowering the minimum again brings that one back, but never makes new smoke count
as the old. What reaches the phone is asked of the real blueprint.
"""

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
import pytest

from custom_components.skyluma.const import (
    CONF_INDOOR_HUMIDITY,
    CONF_INDOOR_HUMIDITY_THRESHOLD,
    CONF_INDOOR_PM25,
    CONF_INDOOR_TEMPERATURE,
    CONF_MIN_OUTDOOR_TEMPERATURE,
    DOMAIN,
)
from custom_components.skyluma.coordinator import _OUTDOOR

from .conftest import advance
from .test_blueprint import (  # noqa: F401
    HOME,
    HUMIDITY,
    TEMPERATURE,
    Pushed,
    add_phone,
    announcements,
    automate,
    blueprints,
    button,
    pushed,
    report_climate,
    start_humid,
    tap,
)
from .test_feedback import (
    FEEDBACK,
    INDOOR,
    MINIMUM,
    RATINGS,
    RESET,
    press,
    rate_new_recommendations,
    set_indoor,
    start,
    state,
)

pytestmark = pytest.mark.usefixtures("recorded_time")

HIGH, CLEAN, GONE = "40", "8", "unavailable"


async def reload(hass: HomeAssistant) -> None:
    """Start the integration anew from what it stored, as after a restart."""
    (entry,) = hass.config_entries.async_entries(DOMAIN)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()


async def held_back_by_a_rating(hass: HomeAssistant, serve: Any, sent: Pushed) -> None:
    """Rate three recommendations, so that the third ends by its own rating."""
    serve(temperature=12.5)
    await start(hass, indoor="10")
    await automate(hass, {**HOME, "phone": await add_phone(hass)})
    await rate_new_recommendations(hass, 3)
    assert state(hass).state == "do_not_ventilate"
    assert state(hass, MINIMUM).state == "13.0"
    sent.clear()


@pytest.mark.parametrize("restarted", [False, True])
@pytest.mark.parametrize(
    ("readings", "new"),
    [
        pytest.param([CLEAN, HIGH], True, id="clean, then new smoke"),
        pytest.param([GONE, CLEAN, GONE, HIGH], True, id="clean between dropouts"),
        pytest.param([CLEAN, HIGH, GONE, HIGH], True, id="new smoke, then a dropout"),
        pytest.param([HIGH], False, id="smoke all along"),
        pytest.param(["26", "60", HIGH], False, id="smoke that varies"),
        pytest.param([GONE, HIGH], False, id="only a dropout"),
    ],
)
async def test_reset_tells_new_smoke_from_the_old(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
    readings: list[str],
    new: bool,
    restarted: bool,
) -> None:
    await held_back_by_a_rating(hass, serve, pushed)

    for reading in readings:
        await advance(hass, recorded_time, timedelta(minutes=5))
        await set_indoor(hass, reading)
    if restarted:
        await reload(hass)
    await press(hass, RESET)

    assert state(hass).state == "ventilate"
    assert state(hass, MINIMUM).state == "12.0"
    assert state(hass, RATINGS).state == "0"
    assert len(announcements(pushed)) == new
    assert state(hass, FEEDBACK).state == ("active" if new else "already_rated")
    if new:
        # One rating for the new one, whatever happens to be missing next.
        await tap(hass, button(announcements(pushed)[-1]))
        await set_indoor(hass, GONE)
        await set_indoor(hass, HIGH)
        await tap(hass, button(announcements(pushed)[-1]))
        assert state(hass, RATINGS).state == "1"
        assert len(announcements(pushed)) == 1


async def test_smoke_while_a_reading_is_missing_at_the_reset(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
) -> None:
    await held_back_by_a_rating(hass, serve, pushed)
    await set_indoor(hass, CLEAN)
    await set_indoor(hass, GONE)

    await press(hass, RESET)
    await advance(hass, recorded_time, timedelta(minutes=20))
    await set_indoor(hass, HIGH)

    assert state(hass, FEEDBACK).state == "active"
    assert len(announcements(pushed)) == 1


@pytest.mark.parametrize(
    ("clean_between", "feedback"), [(True, "active"), (False, "already_rated")]
)
async def test_lower_configured_minimum_tells_new_smoke_from_the_old(
    hass: HomeAssistant,
    pushed: Pushed,  # noqa: F811
    serve,
    clean_between: bool,
    feedback: str,
) -> None:
    await held_back_by_a_rating(hass, serve, pushed)
    if clean_between:
        await set_indoor(hass, CLEAN)
        await set_indoor(hass, HIGH)

    (entry,) = hass.config_entries.async_entries(DOMAIN)
    hass.config_entries.async_update_entry(
        entry, options={CONF_INDOOR_PM25: INDOOR, CONF_MIN_OUTDOOR_TEMPERATURE: 11.0}
    )
    await reload(hass)

    assert state(hass).state == "ventilate"
    assert state(hass, FEEDBACK).state == feedback


async def test_smoke_after_rated_advice_against_humidity_is_new(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
) -> None:
    """High PM2.5 is a reason of its own, also when the minimum is lowered."""
    await start_humid(hass, serve)
    for _ in range(3):
        await report_climate(hass, 50)
        await report_climate(hass, 80)
        await press(hass)
    assert state(hass, MINIMUM).state == "13.0"
    # Colder than what was learned, at the next request for the weather.
    serve(temperature=12.5)
    await advance(hass, recorded_time, timedelta(minutes=30, seconds=2))
    await report_climate(hass, 80)
    assert state(hass).state == "do_not_ventilate"
    pushed.clear()

    await set_indoor(hass, HIGH)
    await press(hass, RESET)

    assert state(hass).state == "ventilate"
    assert state(hass, FEEDBACK).state == "active"
    (sent,) = announcements(pushed)
    assert sent["message"] == "High indoor PM2.5 · 40 μg/m³"


async def restart(hass: HomeAssistant) -> None:
    """Start the integration anew, without the answers it had in memory."""
    (entry,) = hass.config_entries.async_entries(DOMAIN)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    hass.data.pop(_OUTDOOR)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.parametrize("silent", [False, True])
@pytest.mark.parametrize("missing", [{"outdoor_pm25": None}, {"temperature": None}, {}])
async def test_room_that_is_humid_over_a_restart_is_announced_once(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
    missing: dict[str, None],
    silent: bool,
) -> None:
    """Clean PM2.5 says nothing about the humidity the advice was about."""
    await start_humid(hass, serve)
    await report_climate(hass, 70)
    await tap(hass, button(announcements(pushed)[0]))
    began = state(hass, FEEDBACK).attributes["recommended_at"]

    serve(**{"temperature": 14, **missing})
    if silent:
        await report_climate(hass, GONE)
    await restart(hass)
    serve(temperature=14)
    for _ in range(4):
        await advance(hass, recorded_time, timedelta(minutes=8))
        await report_climate(hass, 70)

    assert state(hass).state == "ventilate"
    assert len(announcements(pushed)) == 1
    assert state(hass, FEEDBACK).attributes["recommended_at"] == began
    assert state(hass, FEEDBACK).state == "already_rated"


@pytest.mark.parametrize(
    ("humidity", "restarted", "new"),
    [
        (70, True, False),
        # Between the limits at which advice begins and ends it has not recovered.
        (58, False, False),
        (58, True, False),
        (55, True, False),
        (GONE, True, False),
        (54.9, False, True),
        (54.9, True, True),
    ],
)
async def test_reset_brings_back_rated_advice_against_humidity(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
    humidity: float | str,
    restarted: bool,
    new: bool,
) -> None:
    await start_humid(hass, serve)
    for _ in range(3):
        await report_climate(hass, 50)
        await report_climate(hass, 80)
        await press(hass)
    serve(temperature=12.5)
    await advance(hass, recorded_time, timedelta(minutes=30, seconds=2))
    await report_climate(hass, 80)
    assert state(hass).state == "do_not_ventilate"
    pushed.clear()

    await report_climate(hass, humidity)
    if restarted:
        await restart(hass)
    await press(hass, RESET)
    # Rated advice goes on down to 55 %, as it would have without the rating.
    goes_on = humidity in (55, 58, 70)
    assert (state(hass).state == "ventilate") is goes_on
    await report_climate(hass, 70)

    assert state(hass).state == "ventilate"
    assert state(hass, FEEDBACK).state == ("active" if new else "already_rated")
    assert len(announcements(pushed)) == new


async def report(hass: HomeAssistant, entity_id: str, value: float | str) -> None:
    """Let one of the room's climate sensors report."""
    unit = "%" if entity_id == HUMIDITY else "°C"
    hass.states.async_set(
        entity_id, str(value), {"unit_of_measurement": unit}, force_update=True
    )
    await hass.async_block_till_done()


@pytest.mark.parametrize("recovers", [True, False])
@pytest.mark.parametrize("missing", ["outdoor humidity", "indoor temperature"])
async def test_smoke_after_a_reset_in_a_dry_room_with_data_missing(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
    weather_response: dict[str, Any],
    missing: str,
    recovers: bool,
) -> None:
    """A room below its humidity limit is dry, whatever the outdoor air holds."""
    if missing == "outdoor humidity":
        for hour in (weather_response["current"], *weather_response["hourly"]):
            hour["humidity"] = None
    await start_humid(hass, serve)
    serve(temperature=12.5)
    await advance(hass, recorded_time, timedelta(minutes=30, seconds=2))
    await report_climate(hass, 50)
    if missing == "indoor temperature":
        await report(hass, TEMPERATURE, GONE)
    await rate_new_recommendations(hass, 3)
    assert state(hass).state == "do_not_ventilate"
    pushed.clear()

    await advance(hass, recorded_time, timedelta(minutes=5))
    if recovers:
        await set_indoor(hass, CLEAN)
    await set_indoor(hass, HIGH)
    await press(hass, RESET)

    assert state(hass).state == "ventilate"
    assert state(hass, FEEDBACK).state == ("active" if recovers else "already_rated")
    assert len(announcements(pushed)) == recovers


@pytest.mark.parametrize("recovers", [True, False])
@pytest.mark.parametrize("reason", ["pm25", "humidity"])
async def test_air_that_recovers_after_a_restart_without_weather(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
    reason: str,
    recovers: bool,
) -> None:
    async def call_for_ventilation(calls: bool) -> None:
        if reason == "pm25":
            await set_indoor(hass, HIGH if calls else CLEAN)
        else:
            await report_climate(hass, 70 if calls else 50)

    await start_humid(hass, serve)
    await call_for_ventilation(True)
    await tap(hass, button(announcements(pushed)[0]))
    pushed.clear()

    serve(temperature=None)
    await restart(hass)
    if recovers:
        await call_for_ventilation(False)
    await call_for_ventilation(True)
    assert state(hass).state == "insufficient_data"
    serve(temperature=14)
    await advance(hass, recorded_time, timedelta(minutes=30, seconds=2))
    await call_for_ventilation(True)

    assert state(hass).state == "ventilate"
    assert state(hass, FEEDBACK).state == ("active" if recovers else "already_rated")
    assert len(announcements(pushed)) == recovers


@pytest.mark.parametrize("pm25", [True, False])
@pytest.mark.parametrize(("humidity", "new"), [(50, True), (55, False), (68, False)])
async def test_room_that_dries_while_the_thermometer_is_silent(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
    pm25: bool,
    humidity: float,
    new: bool,
) -> None:
    await start_humid(hass, serve, pm25=pm25)
    await report_climate(hass, 70)
    await tap(hass, button(announcements(pushed)[0]))
    pushed.clear()

    await report(hass, TEMPERATURE, GONE)
    await report(hass, HUMIDITY, humidity)
    await advance(hass, recorded_time, timedelta(minutes=20))
    # Humid again before the thermometer is back.
    await report(hass, HUMIDITY, 70)
    await report(hass, TEMPERATURE, 22)

    assert state(hass).state == "ventilate"
    assert state(hass, FEEDBACK).state == ("active" if new else "already_rated")
    assert len(announcements(pushed)) == new


@pytest.mark.parametrize(
    ("chosen", "new"),
    [
        ({CONF_INDOOR_TEMPERATURE: TEMPERATURE}, True),
        ({CONF_INDOOR_HUMIDITY: HUMIDITY}, True),
        # Chosen, but it gives nothing: that is no recovery.
        ({CONF_INDOOR_TEMPERATURE: TEMPERATURE, CONF_INDOOR_HUMIDITY: HUMIDITY}, False),
    ],
)
async def test_humidity_limit_without_the_sensors_it_needs(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
    chosen: dict[str, str],
    new: bool,
) -> None:
    serve(temperature=12.5)
    await report(hass, TEMPERATURE, 22)
    await report(hass, HUMIDITY, 70 if new else GONE)
    await start(hass, indoor="10", **{CONF_INDOOR_HUMIDITY_THRESHOLD: 60.0}, **chosen)
    await automate(hass, {**HOME, "phone": await add_phone(hass)})
    await rate_new_recommendations(hass, 3)
    pushed.clear()

    await advance(hass, recorded_time, timedelta(minutes=5))
    await set_indoor(hass, CLEAN)
    await set_indoor(hass, HIGH)
    await press(hass, RESET)

    assert state(hass).state == "ventilate"
    assert state(hass, FEEDBACK).state == ("active" if new else "already_rated")
    assert len(announcements(pushed)) == new
