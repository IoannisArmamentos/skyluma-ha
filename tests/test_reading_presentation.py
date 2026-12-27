"""Tests for what a further sensor shows besides its value: unit and source.

Both can change while the value stays what it was: the unit when the unit
system of the instance is changed, the source when the SkyLuma server takes
its weather from another provider. Neither may wait for the next value.
"""

from collections.abc import Awaitable, Callable
from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.config.core import async_update_config
from homeassistant.config_entries import RELOAD_AFTER_UPDATE_DELAY
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_state_report_event,
)
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from .conftest import advance, setup_integration
from .inventory import EARLIER_ENTITY_IDS, READINGS, reading_id
from .test_weather import Server

pytestmark = pytest.mark.usefixtures("recorded_time")

WEATHER_REFRESH = timedelta(minutes=30, seconds=2)
SETTLE = timedelta(seconds=RELOAD_AFTER_UPDATE_DELAY + 1)
SOURCES = {
    "openmeteo": "Weather data by Open-Meteo.com (CC BY 4.0), adapted by SkyLuma.",
    "openweather": "Weather data by OpenWeather, provided through SkyLuma.",
}
# The sensors whose values are from the weather answer.
WEATHER = (
    "apparent_temperature",
    "wind_direction",
    "dew_point",
    "visibility",
    "precipitation_probability",
    "precipitation",
    "solar_radiation",
)
TEMPERATURES = ("apparent_temperature", "dew_point")
# With units Home Assistant converts.
CONVERTED = (*TEMPERATURES, "visibility", "precipitation")


@pytest.fixture
def server(aioclient_mock: AiohttpClientMocker) -> Server:
    """Return a server with full answers from 12:00."""
    return Server(aioclient_mock)


@pytest.fixture
def started(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    mock_config_entry: MockConfigEntry,
) -> Callable[[], Awaitable[None]]:
    """Return a function that sets the location up with every sensor in use."""

    async def started() -> None:
        await setup_integration(hass, mock_config_entry)
        registry = er.async_get(hass)
        for item in er.async_entries_for_config_entry(
            registry, mock_config_entry.entry_id
        ):
            if item.disabled_by is er.RegistryEntryDisabler.INTEGRATION:
                registry.async_update_entity(item.entity_id, disabled_by=None)
        # Home Assistant loads the entry anew by itself, this long after.
        await advance(hass, recorded_time, SETTLE)
        await hass.async_block_till_done(wait_background_tasks=True)

    return started


def state(hass: HomeAssistant, key: str) -> State:
    found = hass.states.get(reading_id(key))
    assert found is not None, key
    return found


def shown(hass: HomeAssistant, keys: tuple[str, ...] = CONVERTED) -> dict[str, Any]:
    """Return value and unit of sensors, as the state machine has them."""
    return {
        key: (
            pytest.approx(float(state(hass, key).state)),
            state(hass, key).attributes["unit_of_measurement"],
        )
        for key in keys
    }


def everything(hass: HomeAssistant) -> dict[str, Any]:
    """Return state and attributes of all 43 entities."""
    ids = [*EARLIER_ENTITY_IDS, *(reading_id(key) for key in READINGS)]
    found = {}
    for entity_id in ids:
        entity = hass.states.get(entity_id)
        assert entity is not None, entity_id
        found[entity_id] = (entity.state, dict(entity.attributes))
    return found


def follow_writes(hass: HomeAssistant, keys: tuple[str, ...]) -> list[str]:
    """Return a list that names a sensor each time its state is written.

    Whether the state written was another or the same again.
    """
    written: list[str] = []
    ids = {reading_id(key): key for key in keys}
    for track in (async_track_state_change_event, async_track_state_report_event):
        track(
            hass, list(ids), lambda event: written.append(ids[event.data["entity_id"]])
        )
    return written


async def set_units(hass: HomeAssistant, system: str, *, update_units: bool) -> None:
    """Change the unit system the way the settings page does."""
    await async_update_config(
        hass, {"unit_system": system, "update_units": update_units}
    )
    await hass.async_block_till_done()


# --- The unit system -------------------------------------------------------------


async def test_temperatures_follow_the_unit_system_at_once(
    hass: HomeAssistant, server: Server, started: Callable[[], Awaitable[None]]
) -> None:
    await started()
    metric = everything(hass)
    assert shown(hass) == {
        "apparent_temperature": (9.0, "°C"),
        "dew_point": (4.8, "°C"),
        "visibility": (20000.0, "m"),
        "precipitation": (0.0, "mm"),
    }
    requests = server.requests
    written = follow_writes(hass, tuple(READINGS))

    await set_units(hass, "us_customary", update_units=False)

    # At once: no answer came, and none was asked for.
    assert server.requests == requests
    assert shown(hass, TEMPERATURES) == {
        "apparent_temperature": (48.2, "°F"),
        "dew_point": (40.64, "°F"),
    }
    # Home Assistant keeps the unit a sensor was registered with unless it
    # is told to change the units of what is there.
    assert shown(hass, ("visibility", "precipitation")) == {
        "visibility": (20000.0, "m"),
        "precipitation": (0.0, "mm"),
    }
    # Nothing else of the further sensors has anything to show anew.
    assert sorted(written) == sorted(TEMPERATURES)
    written.clear()

    await set_units(hass, "metric", update_units=False)

    assert server.requests == requests
    assert sorted(written) == sorted(TEMPERATURES)
    assert everything(hass) == metric


async def test_units_of_what_is_there_follow_when_home_assistant_is_told_to(
    hass: HomeAssistant, server: Server, started: Callable[[], Awaitable[None]]
) -> None:
    await started()
    metric = everything(hass)
    requests = server.requests

    await set_units(hass, "us_customary", update_units=True)

    assert server.requests == requests
    assert shown(hass) == {
        "apparent_temperature": (48.2, "°F"),
        "dew_point": (40.64, "°F"),
        "visibility": (65616.797900, "ft"),
        "precipitation": (0.0, "in"),
    }
    # What has no unit to convert is what it was.
    assert state(hass, "european_aqi").state == "20.0"
    assert state(hass, "wind_direction").attributes["unit_of_measurement"] == "°"
    assert state(hass, "solar_radiation").attributes["unit_of_measurement"] == "W/m²"

    await set_units(hass, "metric", update_units=True)

    assert server.requests == requests
    assert everything(hass) == metric


async def test_amount_of_precipitation_is_converted(
    hass: HomeAssistant, server: Server, started: Callable[[], Awaitable[None]]
) -> None:
    assert server.weather is not None
    for hour in server.weather["hourly"]:
        hour["precipitationAmount"] = 12.7
    server.serve()
    await started()
    assert shown(hass, ("precipitation",)) == {"precipitation": (12.7, "mm")}

    await set_units(hass, "us_customary", update_units=True)
    assert shown(hass, ("precipitation",)) == {"precipitation": (0.5, "in")}

    await set_units(hass, "metric", update_units=True)
    assert shown(hass, ("precipitation",)) == {"precipitation": (12.7, "mm")}


@pytest.mark.parametrize("update_units", [False, True])
async def test_unit_the_user_chose_is_kept_through_a_change_of_the_system(
    hass: HomeAssistant,
    server: Server,
    started: Callable[[], Awaitable[None]],
    update_units: bool,
) -> None:
    await started()
    registry = er.async_get(hass)
    for key, unit in (
        ("apparent_temperature", "K"),
        ("visibility", "km"),
        ("precipitation", "cm"),
    ):
        registry.async_update_entity_options(
            reading_id(key), "sensor", {"unit_of_measurement": unit}
        )
    await hass.async_block_till_done()
    chosen = {
        "apparent_temperature": (282.15, "K"),
        "visibility": (20.0, "km"),
        "precipitation": (0.0, "cm"),
    }
    assert shown(hass, tuple(chosen)) == chosen
    requests = server.requests

    await set_units(hass, "us_customary", update_units=update_units)

    assert shown(hass, tuple(chosen)) == chosen
    # The one that was left to Home Assistant follows the system.
    assert shown(hass, ("dew_point",)) == {"dew_point": (40.64, "°F")}

    await set_units(hass, "metric", update_units=update_units)

    assert shown(hass, tuple(chosen)) == chosen
    assert shown(hass, ("dew_point",)) == {"dew_point": (4.8, "°C")}
    assert server.requests == requests
    for key, (_, unit) in chosen.items():
        entry = registry.async_get(reading_id(key))
        assert entry is not None
        assert entry.options["sensor"]["unit_of_measurement"] == unit


async def test_unit_system_changed_while_there_is_no_answer(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    started: Callable[[], Awaitable[None]],
) -> None:
    await started()
    server.weather = None
    server.serve()
    # Past the six hours a weather answer may be used.
    await advance(hass, recorded_time, timedelta(hours=6, minutes=1))
    assert state(hass, "apparent_temperature").state == "unavailable"

    await set_units(hass, "us_customary", update_units=False)

    assert state(hass, "apparent_temperature").state == "unavailable"
    assert state(hass, "dew_point").state == "unavailable"


# --- The provider of the weather -------------------------------------------------


@pytest.mark.parametrize(
    ("first", "then"),
    [("openmeteo", "openweather"), ("openweather", "openmeteo")],
)
async def test_source_follows_the_provider_at_once(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    started: Callable[[], Awaitable[None]],
    first: str,
    then: str,
) -> None:
    assert server.weather is not None
    server.weather["provider"] = first
    server.serve()
    await started()
    before = {key: state(hass, key) for key in READINGS}
    assert {before[key].attributes["attribution"] for key in WEATHER} == {
        SOURCES[first]
    }
    written = follow_writes(hass, tuple(READINGS))

    # The same weather, to the last number, from the other provider.
    server.weather["provider"] = then
    server.serve()
    await advance(hass, recorded_time, WEATHER_REFRESH)

    # The one request that was due, counted from the new answers on.
    assert server.requests == 1
    after = {key: state(hass, key) for key in READINGS}
    for key in WEATHER:
        assert after[key].attributes["attribution"] == SOURCES[then], key
        assert after[key].state == before[key].state, key
    # Each of the seven once, and no sensor of the other answer.
    assert sorted(written) == sorted(WEATHER)
    for key in READINGS:
        if key not in WEATHER:
            assert after[key] is before[key], key


async def test_source_follows_a_provider_that_has_no_name_here(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    started: Callable[[], Awaitable[None]],
) -> None:
    await started()
    written = follow_writes(hass, tuple(READINGS))

    assert server.weather is not None
    server.weather["provider"] = "another"
    server.serve()
    await advance(hass, recorded_time, WEATHER_REFRESH)

    for key in WEATHER:
        assert (
            state(hass, key).attributes["attribution"]
            == "Weather data provided through SkyLuma."
        ), key
    assert sorted(written) == sorted(WEATHER)


async def test_same_provider_again_writes_only_what_is_new(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    started: Callable[[], Awaitable[None]],
) -> None:
    await started()
    written = follow_writes(hass, tuple(READINGS))

    await advance(hass, recorded_time, WEATHER_REFRESH)

    # An estimate of the present is as of the new answer; a forecast for
    # the hour is what it was.
    assert sorted(written) == ["apparent_temperature", "wind_direction"]
