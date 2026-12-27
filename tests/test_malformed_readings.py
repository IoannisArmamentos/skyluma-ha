"""Tests that malformed members leave the further sensors without a value.

And leave everything else as it is: the recommendation, the service status,
the weather entity and the feedback.
"""

from copy import deepcopy
from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import CONF_INDOOR_PM25
from custom_components.skyluma.readings import KEYS as READING_KEYS, ValueStatus

from .conftest import advance, make_entry, setup_integration
from .test_malformed_data import (
    INDOOR,
    LAST_MOMENT,
    LONG_NUMBER,
    PM25_ATTRIBUTES,
    RATINGS,
    USABLE,
    RawServer,
    _decided,
    _errors,
    _rate_too_cold,
    _value,
)
from .test_weather import NOW, state
from .weather_data import stamp


@pytest.fixture
def raw_server(aioclient_mock: AiohttpClientMocker) -> RawServer:
    """Return a server with full answers."""
    return RawServer(aioclient_mock)


@pytest.fixture
def entry() -> MockConfigEntry:
    """Return an entry with an indoor sensor, which a recommendation needs."""
    return make_entry({CONF_INDOOR_PM25: INDOOR})


FURTHER_WEATHER = ("feelsLike", "windDirection", "dewPoint", "visibility")
FURTHER_HOURLY = ("solarRadiation",)
FURTHER_ENVIRONMENT = (
    "usAqi",
    "nitrogenDioxide",
    "ozone",
    "sulphurDioxide",
    "carbonMonoxide",
    "dust",
    "uvIndex",
    "uvIndexClearSky",
    "europeanAqiCategory",
    "europeanAqiMainPollutant",
    "usAqiCategory",
    "uvCategory",
)
IN_USE = {
    "apparent temperature": "sensor.skyluma_home_apparent_temperature",
    "precipitation probability": "sensor.skyluma_home_precipitation_probability",
    "european aqi": "sensor.skyluma_home_european_aqi",
    "uv index": "sensor.skyluma_home_uv_index",
}


def _spoil_further(server: RawServer, value: Any, *, pollen_too: bool = True) -> None:
    """Put `value` into every member a further sensor reads and no rule does.

    In the current conditions and the hours the tests look at: with the
    longest value in all 48 the answer would be larger than any is taken.
    """
    for member in FURTHER_WEATHER:
        server.weather["current"][member] = value
    server.weather["capabilities"] = {"supportsSolarRadiation": value}
    for hour in server.weather["hourly"][:3]:
        for member in (*FURTHER_WEATHER, *FURTHER_HOURLY):
            hour[member] = value
    server.environment["availability"]["uv"] = value
    server.environment["availability"]["pollen"] = {"status": value}
    for hour in (server.environment["current"], *server.environment["hourly"][:3]):
        for member in FURTHER_ENVIRONMENT:
            hour[member] = value
        hour["pollen"] = dict.fromkeys(hour["pollen"], value) if pollen_too else value
    for day in server.environment["daily"]:
        day["pollenLevel"] = dict.fromkeys(("alder", "birch", "grass"), value)


def _further(hass: HomeAssistant) -> dict[str, tuple[str, Any]]:
    found = {}
    for name, entity_id in IN_USE.items():
        entity = hass.states.get(entity_id)
        assert entity is not None
        found[name] = (entity.state, entity.attributes.get("value_status"))
    return found


FURTHER_USABLE = {
    "apparent temperature": ("9.0", "reported"),
    "precipitation probability": ("0.0", "reported"),
    "european aqi": ("20.0", "reported"),
    "uv index": ("1.0", "reported"),
}
FURTHER_SPOILED = FURTHER_USABLE | {
    "apparent temperature": ("unknown", "invalid"),
    "uv index": ("unknown", "invalid"),
}
SPOILERS: dict[str, Any] = {
    "10**400": 10**400,
    "-10**400": -(10**400),
    "5000 digits in a string": LONG_NUMBER,
    "not a number": float("nan"),
    "infinite": float("inf"),
    "true": True,
    "a list": [1.0],
    "an object": {"value": 1.0},
    "a time": LAST_MOMENT,
    "empty text": "",
}


@pytest.mark.usefixtures("recorded_time")
@pytest.mark.parametrize("pollen_too", [True, False], ids=["each type", "all pollen"])
@pytest.mark.parametrize("case", SPOILERS)
async def test_setup_succeeds_with_every_further_member_malformed(
    hass: HomeAssistant,
    raw_server: RawServer,
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
    case: str,
    pollen_too: bool,
) -> None:
    hass.states.async_set(INDOOR, "30", PM25_ATTRIBUTES)
    _spoil_further(raw_server, SPOILERS[case], pollen_too=pollen_too)
    raw_server.serve()

    await setup_integration(hass, entry)

    assert entry.state is ConfigEntryState.LOADED
    assert _decided(hass) == USABLE
    assert _further(hass) == FURTHER_SPOILED
    assert _errors(caplog) == []
    # Every sensor has a reading, and none of the spoiled ones a value.
    readings = entry.runtime_data.context.readings.values
    assert set(readings) == set(READING_KEYS)
    for key, reading in readings.items():
        if key in ("precipitation_probability", "precipitation", "european_aqi"):
            assert reading.status is ValueStatus.REPORTED, key
        else:
            assert reading.value is None, key
            assert reading.status in (
                ValueStatus.INVALID,
                ValueStatus.NOT_REPORTED,
            ), key
    # The weather entity and the feedback are as ever.
    assert state(hass).state == "cloudy"
    await _rate_too_cold(hass)
    assert _value(hass, RATINGS) == "1"
    assert _errors(caplog) == []


@pytest.mark.parametrize("case", SPOILERS)
async def test_malformed_further_members_arrive_later_and_a_good_answer_restores(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    raw_server: RawServer,
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
    case: str,
) -> None:
    hass.states.async_set(INDOOR, "30", PM25_ATTRIBUTES)
    await setup_integration(hass, entry)
    assert _decided(hass) == USABLE
    assert _further(hass) == FURTHER_USABLE
    good = deepcopy((raw_server.weather, raw_server.environment))

    _spoil_further(raw_server, SPOILERS[case])
    raw_server.environment["fetchedAt"] = stamp(NOW + timedelta(minutes=60))
    raw_server.serve()
    await advance(hass, recorded_time, timedelta(minutes=60, seconds=2))
    hass.states.async_set(INDOOR, "30", PM25_ATTRIBUTES, force_update=True)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert _decided(hass) == USABLE
    assert _further(hass) == FURTHER_SPOILED
    assert _errors(caplog) == []

    raw_server.weather, raw_server.environment = good
    raw_server.environment["fetchedAt"] = stamp(NOW + timedelta(minutes=120))
    raw_server.serve()
    await advance(hass, recorded_time, timedelta(minutes=60, seconds=2))
    hass.states.async_set(INDOOR, "30", PM25_ATTRIBUTES, force_update=True)
    await hass.async_block_till_done()

    assert _decided(hass) == USABLE
    # 14:18: the forecast hour from 14:00 is the present one.
    assert _further(hass) == FURTHER_USABLE | {"uv index": ("1.2", "reported")}
    assert _errors(caplog) == []
