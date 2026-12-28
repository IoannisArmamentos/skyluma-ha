"""Tests for the further sensors: the other values of SkyLuma's two answers."""

from collections.abc import Awaitable, Callable
from copy import deepcopy
from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import RELOAD_AFTER_UPDATE_DELAY
from homeassistant.const import (
    ATTR_ENTITY_ID,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_URL,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_state_report_event,
)
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import DOMAIN

from .conftest import RECORDED_AT, advance, setup_integration
from .inventory import (
    ACTIVITY_ENTITY_IDS,
    AT_MOST,
    DISABLED_READINGS,
    EARLIER_ENTITY_IDS,
    ENABLED_BY_DEFAULT,
    ENABLED_READINGS,
    READINGS,
    reading_id,
)
from .test_weather import NOW, START, Server
from .weather_data import HOUR, environment_answer, stamp, without_pollen

pytestmark = pytest.mark.usefixtures("recorded_time")

WEATHER_SOURCE = "Weather data by Open-Meteo.com (CC BY 4.0), adapted by SkyLuma."
ENVIRONMENT_SOURCE = (
    "Air quality, UV and pollen forecast from CAMS by Open-Meteo.com (CC BY 4.0), "
    "adapted by SkyLuma."
)
LEVEL_SOURCE = (
    f"{ENVIRONMENT_SOURCE} Pollen levels are SkyLuma's, from the forecast's daily "
    "mean with the MeteoSwiss classes: a model estimate, not a measurement and "
    "not an official warning."
)
SERVICE_STATUS = "sensor.skyluma_home_service_status"
WEATHER_REFRESH = timedelta(minutes=30, seconds=2)
ENVIRONMENT_REFRESH = timedelta(minutes=60, seconds=2)
# After a failed request air quality is asked again sooner.
ENVIRONMENT_RETRY = timedelta(minutes=30, seconds=2)

# What every sensor shows from the recorded answers at 12:18: its state,
# unit, device class and state class.
RECORDED = {
    "apparent_temperature": ("9.2", "°C", "temperature", "measurement"),
    "precipitation_probability": ("93.0", "%", None, "measurement"),
    "european_aqi": ("23.0", None, "aqi", "measurement"),
    "uv_index": ("0.35", "UV index", None, "measurement"),
    "us_aqi": ("54.0", None, "aqi", "measurement"),
    "nitrogen_dioxide": ("12.1", "μg/m³", "nitrogen_dioxide", "measurement"),
    "ozone": ("34.0", "μg/m³", "ozone", "measurement"),
    "sulphur_dioxide": ("2.2", "μg/m³", "sulphur_dioxide", "measurement"),
    "carbon_monoxide": ("224.0", "μg/m³", "carbon_monoxide", "measurement"),
    "dust": ("0.0", "μg/m³", None, "measurement"),
    "uv_index_clear_sky": ("1.2", "UV index", None, "measurement"),
    "dew_point": ("7.7", "°C", "temperature", "measurement"),
    "visibility": ("2740.0", "m", "distance", "measurement"),
    "wind_direction": ("14.0", "°", "wind_direction", "measurement_angle"),
    "solar_radiation": ("41.0", "W/m²", "irradiance", "measurement"),
    # The total of an hour is no measurement of a moment.
    "precipitation": ("1.5", "mm", "precipitation", None),
    "pollen_alder": ("0.0", "grains/m³", None, "measurement"),
    "pollen_birch": ("0.0", "grains/m³", None, "measurement"),
    "pollen_grass": ("0.0", "grains/m³", None, "measurement"),
    "pollen_mugwort": ("0.0", "grains/m³", None, "measurement"),
    "pollen_olive": ("0.0", "grains/m³", None, "measurement"),
    "pollen_ragweed": ("0.0", "grains/m³", None, "measurement"),
    "pollen_level": ("none", None, "enum", None),
}
NAMES = {
    "apparent_temperature": "Apparent temperature",
    "precipitation_probability": "Precipitation probability",
    "european_aqi": "European AQI",
    "uv_index": "UV index",
    "us_aqi": "US AQI",
    "nitrogen_dioxide": "Nitrogen dioxide",
    "ozone": "Ozone",
    "sulphur_dioxide": "Sulphur dioxide",
    "carbon_monoxide": "Carbon monoxide",
    "dust": "Dust",
    "uv_index_clear_sky": "UV index clear sky",
    "dew_point": "Dew point",
    "visibility": "Visibility",
    "wind_direction": "Wind direction",
    "solar_radiation": "Solar radiation",
    "precipitation": "Precipitation",
    "pollen_alder": "Alder pollen",
    "pollen_birch": "Birch pollen",
    "pollen_grass": "Grass pollen",
    "pollen_mugwort": "Mugwort pollen",
    "pollen_olive": "Olive pollen",
    "pollen_ragweed": "Ragweed pollen",
    "pollen_level": "Pollen level",
}
POLLEN = [key for key in READINGS if key.startswith("pollen_")]


@pytest.fixture
def server(aioclient_mock: AiohttpClientMocker) -> Server:
    """Return a server with full answers from 12:00."""
    return Server(aioclient_mock)


def state(hass: HomeAssistant, key: str, device: str = "skyluma_home") -> State:
    """Return the state of one of the further sensors, which must have one."""
    found = hass.states.get(reading_id(key, device))
    assert found is not None, key
    return found


# Home Assistant loads an entry anew this long after one of its entities was
# enabled or disabled.
SETTLE = timedelta(seconds=RELOAD_AFTER_UPDATE_DELAY + 1)


@pytest.fixture
def settle(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory
) -> Callable[[], Awaitable[None]]:
    """Return a function that waits until Home Assistant has reloaded."""

    async def settle() -> None:
        await advance(hass, recorded_time, SETTLE)
        await hass.async_block_till_done(wait_background_tasks=True)

    return settle


@pytest.fixture
def enable_all(
    hass: HomeAssistant, settle: Callable[[], Awaitable[None]]
) -> Callable[..., Awaitable[None]]:
    """Return a function that enables every sensor the way a user does."""

    async def enable_all(*entries: MockConfigEntry) -> None:
        registry = er.async_get(hass)
        for entry in entries:
            for item in er.async_entries_for_config_entry(registry, entry.entry_id):
                if item.disabled_by is er.RegistryEntryDisabler.INTEGRATION:
                    registry.async_update_entity(item.entity_id, disabled_by=None)
        await settle()

    return enable_all


def follow_writes(hass: HomeAssistant, entity_ids: list[str]) -> list[str]:
    """Return a list that names an entity each time its state is written.

    Whether the state written was another or the same again.
    """
    written: list[str] = []
    for track in (async_track_state_change_event, async_track_state_report_event):
        track(hass, entity_ids, lambda event: written.append(event.data["entity_id"]))
    return written


def earlier(hass: HomeAssistant, device: str = "skyluma_home") -> dict[str, Any]:
    """Return state and attributes of the twenty entities there were before."""
    found = {}
    for entity_id in sorted(EARLIER_ENTITY_IDS):
        own = entity_id.replace("skyluma_home", device)
        entity = hass.states.get(own)
        assert entity is not None, own
        attributes = dict(entity.attributes)
        attributes.pop("friendly_name")
        found[entity_id] = (entity.state, attributes)
    return found


# --- Which sensors there are -----------------------------------------------------


async def test_new_location_has_26_entities_in_use_and_45_at_most(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)

    entries = er.async_entries_for_config_entry(
        entity_registry, mock_config_entry.entry_id
    )
    assert (ENABLED_BY_DEFAULT, AT_MOST) == (26, 45)
    assert len(entries) == 45
    in_use = {item.entity_id for item in entries if item.disabled_by is None}
    assert len(in_use) == 26
    assert in_use == {
        *EARLIER_ENTITY_IDS,
        *ACTIVITY_ENTITY_IDS,
        "sensor.skyluma_home_apparent_temperature",
        "sensor.skyluma_home_precipitation_probability",
        "sensor.skyluma_home_european_aqi",
        "sensor.skyluma_home_uv_index",
    }
    assert set(hass.states.async_entity_ids()) == in_use
    disabled = {item.entity_id: item for item in entries if item.disabled_by}
    assert len(disabled) == 19
    assert set(disabled) == {reading_id(key) for key in DISABLED_READINGS}
    for item in disabled.values():
        assert item.disabled_by is er.RegistryEntryDisabler.INTEGRATION
        assert hass.states.get(item.entity_id) is None
    # Pollen is for those who ask for it, every sensor of it.
    assert len(POLLEN) == 7
    assert set(POLLEN) <= set(DISABLED_READINGS)


async def test_identity_of_every_sensor(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)

    assert set(READINGS) == set(RECORDED) == set(NAMES)
    assert len(READINGS) == 23
    for key in READINGS:
        item = entity_registry.async_get(reading_id(key))
        assert item is not None, key
        assert item.unique_id == f"{mock_config_entry.entry_id}_{key}"
        assert item.translation_key == key
        assert item.original_name == NAMES[key]
        assert item.has_entity_name
        # A value to look at, not a setting or a diagnosis of the integration.
        assert item.entity_category is None


async def test_states_of_the_four_in_use(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)

    apparent = state(hass, "apparent_temperature")
    assert apparent.state == "9.2"
    assert dict(apparent.attributes) == {
        "state_class": "measurement",
        "data_kind": "estimate",
        "valid_from": RECORDED_AT,
        "value_status": "reported",
        "unit_of_measurement": "°C",
        "attribution": WEATHER_SOURCE,
        "device_class": "temperature",
        "friendly_name": "SkyLuma Home Apparent temperature",
    }
    probability = state(hass, "precipitation_probability")
    assert probability.state == "93.0"
    assert dict(probability.attributes) == {
        "state_class": "measurement",
        "data_kind": "forecast",
        "valid_from": START,
        "value_status": "reported",
        "unit_of_measurement": "%",
        "attribution": WEATHER_SOURCE,
        "friendly_name": "SkyLuma Home Precipitation probability",
    }
    aqi = state(hass, "european_aqi")
    assert aqi.state == "23.0"
    assert dict(aqi.attributes) == {
        "state_class": "measurement",
        "data_kind": "forecast",
        "valid_from": START,
        "value_status": "reported",
        "category": "fair",
        "main_pollutant": "nitrogen_dioxide",
        "attribution": ENVIRONMENT_SOURCE,
        "device_class": "aqi",
        "friendly_name": "SkyLuma Home European AQI",
    }
    uv_index = state(hass, "uv_index")
    assert uv_index.state == "0.35"
    assert dict(uv_index.attributes) == {
        "state_class": "measurement",
        "data_kind": "forecast",
        "valid_from": START,
        "value_status": "reported",
        "category": "low",
        "unit_of_measurement": "UV index",
        "attribution": ENVIRONMENT_SOURCE,
        "friendly_name": "SkyLuma Home UV index",
    }


async def test_states_of_all_once_enabled(
    hass: HomeAssistant,
    enable_all: Callable[..., Awaitable[None]],
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    before = earlier(hass)
    requests = len(mock_skyluma.mock_calls)

    await enable_all(mock_config_entry)

    assert len(hass.states.async_entity_ids()) == 45
    for key, (value, unit, device_class, state_class) in RECORDED.items():
        found = state(hass, key)
        assert (
            found.state,
            found.attributes.get("unit_of_measurement"),
            found.attributes.get("device_class"),
            found.attributes.get("state_class"),
        ) == (value, unit, device_class, state_class), key
        assert found.attributes["value_status"] == "reported", key
        assert found.name == f"SkyLuma Home {NAMES[key]}"
    # Enabling them asked SkyLuma for nothing and changed no other entity.
    assert len(mock_skyluma.mock_calls) == requests
    assert earlier(hass) == before

    assert state(hass, "us_aqi").attributes["category"] == "moderate"
    assert state(hass, "wind_direction").attributes["data_kind"] == "estimate"
    level = state(hass, "pollen_level")
    assert level.attributes["options"] == [
        "none",
        "low",
        "moderate",
        "high",
        "very_high",
    ]
    assert {
        kind: level.attributes[kind]
        for kind in ("alder", "birch", "grass", "mugwort", "ragweed")
    } == dict.fromkeys(("alder", "birch", "grass", "mugwort", "ragweed"), "none")
    assert "olive" not in level.attributes
    assert "species" not in level.attributes
    assert state(hass, "pollen_birch").attributes["level"] == "none"
    assert "level" not in state(hass, "pollen_olive").attributes
    # No attribute of any of them holds a list, but the options of the one
    # enumeration, which Home Assistant adds.
    for key in READINGS:
        for name, value in state(hass, key).attributes.items():
            if name != "options":
                assert not isinstance(value, (list, tuple, dict, set)), (key, name)


async def test_whose_data_each_sensor_names(
    hass: HomeAssistant,
    enable_all: Callable[..., Awaitable[None]],
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    await enable_all(mock_config_entry)

    weather = (
        "apparent_temperature",
        "precipitation_probability",
        "dew_point",
        "visibility",
        "wind_direction",
        "solar_radiation",
        "precipitation",
    )
    levelled = (
        "pollen_alder",
        "pollen_birch",
        "pollen_grass",
        "pollen_mugwort",
        "pollen_ragweed",
        "pollen_level",
    )
    for key in READINGS:
        expected = ENVIRONMENT_SOURCE
        if key in weather:
            expected = WEATHER_SOURCE
        elif key in levelled:
            expected = LEVEL_SOURCE
        assert state(hass, key).attributes["attribution"] == expected, key


@pytest.mark.parametrize(
    ("provider", "source"),
    [
        ("openweather", "Weather data by OpenWeather, provided through SkyLuma."),
        ("another", "Weather data provided through SkyLuma."),
    ],
)
async def test_weather_of_another_provider_is_named_as_such(
    hass: HomeAssistant,
    server: Server,
    mock_config_entry: MockConfigEntry,
    provider: str,
    source: str,
) -> None:
    assert server.weather is not None
    server.weather["provider"] = provider
    server.serve()
    await setup_integration(hass, mock_config_entry)

    assert state(hass, "apparent_temperature").attributes["attribution"] == source
    # The air quality is from the same source whoever forecasts the weather.
    assert state(hass, "european_aqi").attributes["attribution"] == ENVIRONMENT_SOURCE
    # The sensors a location had from the start say the same.
    temperature = hass.states.get("sensor.skyluma_home_outdoor_temperature")
    particles = hass.states.get("sensor.skyluma_home_outdoor_pm2_5")
    assert temperature is not None
    assert particles is not None
    assert temperature.attributes["attribution"] == source
    assert particles.attributes["attribution"] == ENVIRONMENT_SOURCE


async def test_imperial_units_are_home_assistants_doing(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    hass.config.units = US_CUSTOMARY_SYSTEM
    await setup_integration(hass, mock_config_entry)

    apparent = state(hass, "apparent_temperature")
    assert apparent.attributes["unit_of_measurement"] == "°F"
    assert float(apparent.state) == pytest.approx(48.2)
    # An index has no unit to convert.
    assert state(hass, "european_aqi").state == "20.0"


# --- Zero, missing, malformed, not supported, no answer ---------------------------


async def test_the_five_cases_do_not_look_alike(
    hass: HomeAssistant,
    enable_all: Callable[..., Awaitable[None]],
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    assert server.environment is not None
    for entry in (server.environment["current"], *server.environment["hourly"]):
        entry["dust"] = 0.0
        entry["ozone"] = None
        entry["usAqi"] = "forty"
    without_pollen(server.environment)
    server.serve()
    await setup_integration(hass, mock_config_entry)
    await enable_all(mock_config_entry)

    def shown(key: str) -> tuple[str, Any]:
        found = state(hass, key)
        return found.state, found.attributes.get("value_status")

    assert shown("dust") == ("0.0", "reported")
    assert shown("ozone") == (STATE_UNKNOWN, "not_reported")
    assert shown("us_aqi") == (STATE_UNKNOWN, "invalid")
    assert shown("pollen_birch") == (STATE_UNKNOWN, "not_supported")
    assert shown("pollen_level") == (STATE_UNKNOWN, "not_supported")
    # Whatever is not a value, it is not a number.
    for key in ("ozone", "us_aqi", "pollen_birch"):
        assert state(hass, key).state != "0.0"
        assert state(hass, key).attributes[
            "category" if key == "us_aqi" else "data_kind"
        ] in (
            None,
            "forecast",
        )

    # No answer that may be used any more: nothing to say at all.
    server.weather = server.environment = None
    server.serve()
    await advance(hass, recorded_time, 2 * HOUR + timedelta(seconds=2))
    await hass.async_block_till_done(wait_background_tasks=True)
    for key in ("dust", "ozone", "us_aqi", "pollen_birch", "pollen_level"):
        assert shown(key) == (STATE_UNAVAILABLE, None), key
    # The weather is used for six hours.
    assert shown("dew_point") == ("4.8", "reported")


async def test_place_without_pollen_forecast_is_working(
    hass: HomeAssistant,
    enable_all: Callable[..., Awaitable[None]],
    aioclient_mock: AiohttpClientMocker,
    entity_registry: er.EntityRegistry,
) -> None:
    """Pollen that cannot be had is no fault of the service."""
    europe = Server(aioclient_mock, "https://one.test")
    elsewhere = Server(aioclient_mock, "https://two.test")
    assert elsewhere.environment is not None
    without_pollen(elsewhere.environment)
    aioclient_mock.clear_requests()
    entries = {}
    for title, url, server in (
        ("Home", "https://one.test", europe),
        ("Cabin", "https://two.test", elsewhere),
    ):
        aioclient_mock.get(f"{url}/api/weather", json=deepcopy(server.weather))
        aioclient_mock.get(f"{url}/api/environment", json=deepcopy(server.environment))
        entries[title] = MockConfigEntry(
            domain=DOMAIN,
            title=title,
            data={CONF_URL: url, CONF_LATITUDE: 37.98, CONF_LONGITUDE: 23.73},
        )
        await setup_integration(hass, entries[title])
    await enable_all(*entries.values())

    for key in POLLEN:
        found = state(hass, key, "skyluma_cabin")
        assert found.state == STATE_UNKNOWN, key
        assert found.state != STATE_UNAVAILABLE
        assert found.attributes["value_status"] == "not_supported"
    assert state(hass, "pollen_birch").state == "120.0"
    assert state(hass, "pollen_grass").state == "0.0"
    assert state(hass, "pollen_level").state == "high"

    status = hass.states.get("sensor.skyluma_cabin_service_status")
    assert status is not None
    assert status.state == "operational"
    # Every entity there was before is the same in both places.
    assert earlier(hass, "skyluma_cabin") == earlier(hass)
    assert ir.async_get(hass).issues == {}
    # And everything else of that answer is shown as ever.
    assert state(hass, "european_aqi", "skyluma_cabin").state == "20.0"
    assert state(hass, "ozone", "skyluma_cabin").state == "50.0"


async def test_answers_without_the_further_members_leave_the_rest_as_it_was(
    hass: HomeAssistant,
    enable_all: Callable[..., Awaitable[None]],
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """An older server knows none of the further values."""
    full = Server(aioclient_mock, "https://one.test")
    bare = Server(aioclient_mock, "https://two.test")
    assert bare.weather is not None
    assert bare.environment is not None
    for entry in bare.weather["hourly"]:
        del entry["solarRadiation"]
    del bare.environment["availability"]["pollen"]
    for entry in (bare.environment["current"], *bare.environment["hourly"]):
        for member in list(entry):
            if member not in ("time", "pm25", "pm10", "europeanAqi", "uvIndex"):
                del entry[member]
    for day in bare.environment["daily"]:
        del day["pollenLevel"]
    aioclient_mock.clear_requests()
    entries = {}
    for title, url, server in (
        ("Home", "https://one.test", full),
        ("Cabin", "https://two.test", bare),
    ):
        aioclient_mock.get(f"{url}/api/weather", json=deepcopy(server.weather))
        aioclient_mock.get(f"{url}/api/environment", json=deepcopy(server.environment))
        entries[title] = MockConfigEntry(
            domain=DOMAIN,
            title=title,
            data={CONF_URL: url, CONF_LATITUDE: 37.98, CONF_LONGITUDE: 23.73},
        )
        await setup_integration(hass, entries[title])
    await enable_all(entries["Cabin"])

    assert earlier(hass, "skyluma_cabin") == earlier(hass)
    for key in (
        "us_aqi",
        "nitrogen_dioxide",
        "ozone",
        "sulphur_dioxide",
        "carbon_monoxide",
        "dust",
        "uv_index_clear_sky",
        "solar_radiation",
        *POLLEN,
    ):
        found = state(hass, key, "skyluma_cabin")
        assert found.state == STATE_UNKNOWN, key
        assert found.attributes["value_status"] == "not_reported", key
    assert state(hass, "european_aqi", "skyluma_cabin").state == "20.0"
    assert state(hass, "european_aqi", "skyluma_cabin").attributes["category"] is None
    assert state(hass, "uv_index", "skyluma_cabin").state == "1.0"


# --- Time, outage and recovery ---------------------------------------------------


async def test_values_follow_the_hour_without_asking(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    assert server.weather is not None
    assert server.environment is not None
    server.weather["hourly"][1].update(precipitationProbability=80, feelsLike=4.0)
    server.environment["hourly"][1].update(
        europeanAqi=61.0, europeanAqiCategory="poor", uvIndex=2.5
    )
    server.serve()
    await setup_integration(hass, mock_config_entry)
    assert state(hass, "precipitation_probability").state == "0.0"
    assert state(hass, "european_aqi").state == "20.0"
    # Nothing answers from here on.
    server.weather = server.environment = None
    server.serve()

    # 12:59:59, a second before the hour.
    await advance(hass, recorded_time, START + HOUR - NOW - timedelta(seconds=1))
    assert state(hass, "precipitation_probability").state == "0.0"
    assert state(hass, "european_aqi").state == "20.0"

    # The integration looks again a second after a change is due.
    await advance(hass, recorded_time, timedelta(seconds=2))
    probability = state(hass, "precipitation_probability")
    assert probability.state == "80.0"
    assert probability.attributes["valid_from"] == START + HOUR
    aqi = state(hass, "european_aqi")
    assert (aqi.state, aqi.attributes["category"]) == ("61.0", "poor")
    assert state(hass, "uv_index").state == "2.5"
    # The current conditions stand for the present until 13:18:41.
    apparent = state(hass, "apparent_temperature")
    assert (apparent.state, apparent.attributes["data_kind"]) == ("9.0", "estimate")

    await advance(hass, recorded_time, timedelta(minutes=18, seconds=42))
    apparent = state(hass, "apparent_temperature")
    assert (apparent.state, apparent.attributes["data_kind"]) == ("4.0", "forecast")
    assert apparent.attributes["valid_from"] == START + HOUR


async def test_outage_and_recovery(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    weather, environment = server.weather, server.environment
    server.weather = server.environment = None
    server.serve()

    # Two hours on, what came with the air quality has gone with it.
    await advance(hass, recorded_time, 2 * HOUR - timedelta(seconds=1))
    assert state(hass, "european_aqi").state == "20.0"
    # 14:18:40, in the forecast hour from 14:00.
    assert state(hass, "uv_index").state == "1.2"
    await advance(hass, recorded_time, timedelta(seconds=3))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert state(hass, "european_aqi").state == STATE_UNAVAILABLE
    assert state(hass, "uv_index").state == STATE_UNAVAILABLE
    assert state(hass, "apparent_temperature").state == "8.5"
    assert state(hass, "precipitation_probability").state == "0.0"

    # Six hours on, the weather too.
    await advance(hass, recorded_time, 4 * HOUR)
    assert state(hass, "apparent_temperature").state == STATE_UNAVAILABLE
    assert state(hass, "precipitation_probability").state == STATE_UNAVAILABLE

    # Both answer again, with what is forecast from 18:00.
    now = NOW + 6 * HOUR + timedelta(seconds=2)
    assert weather is not None
    assert environment is not None
    for answer in (weather, environment):
        for n, entry in enumerate(answer["hourly"]):
            entry["time"] = stamp(START + (6 + n) * HOUR)
    environment["current"]["time"] = stamp(START + 6 * HOUR)
    environment["fetchedAt"] = stamp(now)
    weather["current"]["feelsLike"] = 2.5
    server.weather, server.environment = weather, environment
    server.serve()
    await advance(hass, recorded_time, ENVIRONMENT_RETRY)

    assert state(hass, "apparent_temperature").state == "2.5"
    assert state(hass, "precipitation_probability").state == "0.0"
    assert state(hass, "european_aqi").state == "20.0"
    assert state(hass, "european_aqi").attributes["value_status"] == "reported"
    assert state(hass, "uv_index").state == "1.0"


async def test_no_answer_at_all_and_then_one(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    environment = server.environment
    server.environment = None
    server.serve()
    await setup_integration(hass, mock_config_entry)

    assert state(hass, "apparent_temperature").state == "9.0"
    assert state(hass, "european_aqi").state == STATE_UNAVAILABLE
    assert state(hass, "uv_index").state == STATE_UNAVAILABLE

    assert environment is not None
    environment["fetchedAt"] = stamp(NOW + ENVIRONMENT_RETRY)
    server.environment = environment
    server.serve()
    await advance(hass, recorded_time, ENVIRONMENT_RETRY)

    assert state(hass, "european_aqi").state == "20.0"
    assert state(hass, "uv_index").state == "1.0"


async def test_pollen_level_follows_the_day_at_the_location(
    hass: HomeAssistant,
    enable_all: Callable[..., Awaitable[None]],
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    # 21:40 UTC, twenty minutes before midnight in Athens.
    start = START + 9 * HOUR
    recorded_time.move_to(start + timedelta(minutes=40))
    server.weather["hourly"] = [  # type: ignore[index]
        {**entry, "time": stamp(start + n * HOUR)}
        for n, entry in enumerate(server.weather["hourly"])  # type: ignore[index]
    ]
    environment = environment_answer(start)
    environment["fetchedAt"] = stamp(start + timedelta(minutes=40))
    # Every type has a level on both days: one alone would not tell the day's.
    none = dict.fromkeys(("alder", "grass", "mugwort", "ragweed"), "none")
    environment["daily"][0]["pollenLevel"] = {**none, "birch": "low"}
    environment["daily"][1]["pollenLevel"] = {
        **none,
        "birch": "very-high",
        "grass": "low",
    }
    server.environment = environment
    server.serve()
    await setup_integration(hass, mock_config_entry)
    await enable_all(mock_config_entry)
    assert state(hass, "pollen_level").state == "low"
    assert state(hass, "pollen_birch").attributes["level"] == "low"
    requests = server.requests
    midnight = start + HOUR

    # 21:59:59.
    await advance(
        hass, recorded_time, midnight - dt_util.utcnow() - timedelta(seconds=1)
    )
    assert state(hass, "pollen_level").state == "low"

    # The integration looks again a second after a change is due.
    await advance(hass, recorded_time, timedelta(seconds=2))
    level = state(hass, "pollen_level")
    assert level.state == "very_high"
    assert (level.attributes["birch"], level.attributes["grass"]) == (
        "very_high",
        "low",
    )
    assert level.attributes["valid_from"] == midnight
    assert state(hass, "pollen_birch").attributes["level"] == "very_high"
    # No request was made in those twenty minutes.
    assert server.requests == requests


# --- What is written, and asked ---------------------------------------------------


async def test_only_the_sensor_whose_value_changed_is_written(
    hass: HomeAssistant,
    enable_all: Callable[..., Awaitable[None]],
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    await enable_all(mock_config_entry)
    written = follow_writes(hass, [reading_id(key) for key in READINGS])
    requests = server.requests

    # The same weather again. What is an estimate of the present is as of
    # the new answer; a forecast for the hour is what it was.
    await advance(hass, recorded_time, WEATHER_REFRESH)
    assert server.requests == requests + 1
    assert sorted(written) == [
        reading_id("apparent_temperature"),
        reading_id("wind_direction"),
    ]
    written.clear()

    # One value is another in the next answer.
    assert server.environment is not None
    for entry in (server.environment["current"], *server.environment["hourly"]):
        entry["ozone"] = 77.0
    server.serve()
    # 13:00 comes first, and with it the next forecast hour for every sensor
    # that shows one. What follows is about the answer alone.
    await advance(hass, recorded_time, timedelta(minutes=12))
    written.clear()
    await advance(
        hass,
        recorded_time,
        ENVIRONMENT_REFRESH
        - WEATHER_REFRESH
        - timedelta(minutes=12)
        + timedelta(seconds=2),
    )

    assert state(hass, "ozone").state == "77.0"
    assert written.count(reading_id("ozone")) == 1
    # Of the other twenty-two only the two estimates were written again.
    assert set(written) == {
        reading_id("ozone"),
        reading_id("apparent_temperature"),
        reading_id("wind_direction"),
    }


async def test_sensors_cause_no_requests(
    hass: HomeAssistant,
    enable_all: Callable[..., Awaitable[None]],
    settle: Callable[[], Awaitable[None]],
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    """With every sensor enabled SkyLuma is asked exactly as often as with none."""
    counts = {}
    for title, url, everything in (
        ("Home", "https://one.test", False),
        ("Cabin", "https://two.test", True),
    ):
        server = Server(aioclient_mock, url)
        entry = MockConfigEntry(
            domain=DOMAIN,
            title=title,
            data={CONF_URL: url, CONF_LATITUDE: 37.98, CONF_LONGITUDE: 23.73},
        )
        await setup_integration(hass, entry)
        if everything:
            await enable_all(entry)
        else:
            registry = er.async_get(hass)
            for key in ENABLED_READINGS:
                registry.async_update_entity(
                    reading_id(key), disabled_by=er.RegistryEntryDisabler.USER
                )
            await settle()
            assert len(hass.states.async_entity_ids()) == 22
        # Three hours of hour changes and regular requests.
        for _ in range(18):
            await advance(hass, recorded_time, WEATHER_REFRESH)
        counts[title] = sorted(
            (str(call[1]).split("?")[0]) for call in aioclient_mock.mock_calls
        )
        assert server.requests == len(counts[title])
        await hass.config_entries.async_unload(entry.entry_id)
        recorded_time.move_to(NOW)

    assert len(counts["Home"]) > 20
    assert [url.replace("two.test", "one.test") for url in counts["Cabin"]] == counts[
        "Home"
    ]


async def test_update_entity_on_every_sensor_is_one_fetch(
    hass: HomeAssistant,
    enable_all: Callable[..., Awaitable[None]],
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    await enable_all(mock_config_entry)
    assert await async_setup_component(hass, "homeassistant", {})
    # Past the time in which a repeated request is refused.
    await advance(hass, recorded_time, timedelta(minutes=5))
    server.serve()

    await hass.services.async_call(
        "homeassistant",
        "update_entity",
        {ATTR_ENTITY_ID: [reading_id(key) for key in READINGS]},
        blocking=True,
    )
    await hass.async_block_till_done(wait_background_tasks=True)

    # One request for the weather; the air quality was asked five minutes
    # ago and is not asked again within thirty.
    assert server.requests == 1


async def test_disabled_sensor_is_not_there_and_comes_and_goes(
    hass: HomeAssistant,
    settle: Callable[[], Awaitable[None]],
    entity_registry: er.EntityRegistry,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    ozone = reading_id("ozone")
    context = mock_config_entry.runtime_data.context
    assert hass.states.get(ozone) is None
    # Its value is known all the same; it only is not shown.
    assert context.readings.values["ozone"].value == 50.0
    requests = server.requests

    entity_registry.async_update_entity(ozone, disabled_by=None)
    await settle()
    assert state(hass, "ozone").state == "50.0"
    assert len(hass.states.async_entity_ids()) == 27

    # Disabled by the user, it is gone and stays so.
    entity_registry.async_update_entity(
        ozone, disabled_by=er.RegistryEntryDisabler.USER
    )
    await hass.async_block_till_done()
    assert hass.states.get(ozone) is None
    await settle()
    assert hass.states.get(ozone) is None
    item = entity_registry.async_get(ozone)
    assert item is not None
    assert item.disabled_by is er.RegistryEntryDisabler.USER
    assert len(hass.states.async_entity_ids()) == 26
    assert server.requests == requests

    # One of the four can be disabled like any other, and the rest stays.
    entity_registry.async_update_entity(
        reading_id("uv_index"), disabled_by=er.RegistryEntryDisabler.USER
    )
    await hass.async_block_till_done()
    assert hass.states.get(reading_id("uv_index")) is None
    assert state(hass, "european_aqi").state == "20.0"
    weather = hass.states.get("weather.skyluma_home")
    assert weather is not None
    assert weather.attributes["uv_index"] == 1.0


async def test_what_the_user_made_of_a_sensor_is_kept(
    hass: HomeAssistant,
    settle: Callable[[], Awaitable[None]],
    entity_registry: er.EntityRegistry,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    entity_registry.async_update_entity(
        reading_id("european_aqi"),
        new_entity_id="sensor.air_outside",
        name="Air outside",
        icon="mdi:leaf",
    )
    await hass.async_block_till_done()

    await settle()

    found = hass.states.get("sensor.air_outside")
    assert found is not None
    assert found.state == "20.0"
    assert found.name == "SkyLuma Home Air outside"
    assert found.attributes["icon"] == "mdi:leaf"
    assert hass.states.get(reading_id("european_aqi")) is None
    item = entity_registry.async_get("sensor.air_outside")
    assert item is not None
    assert item.unique_id == f"{mock_config_entry.entry_id}_european_aqi"


# --- Two locations ----------------------------------------------------------------


async def test_two_locations_have_their_own_values(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
) -> None:
    servers = {
        "https://one.test": Server(aioclient_mock, "https://one.test"),
        "https://two.test": Server(aioclient_mock, "https://two.test"),
    }
    cabin = servers["https://two.test"]
    assert cabin.weather is not None
    assert cabin.environment is not None
    cabin.weather["current"]["feelsLike"] = -25.0
    for entry in (cabin.environment["current"], *cabin.environment["hourly"]):
        entry.update(europeanAqi=90.0, europeanAqiCategory="very-poor", uvIndex=None)

    def serve() -> None:
        aioclient_mock.clear_requests()
        for url, server in servers.items():
            aioclient_mock.get(f"{url}/api/weather", json=deepcopy(server.weather))
            aioclient_mock.get(
                f"{url}/api/environment", json=deepcopy(server.environment)
            )

    serve()
    entries = []
    for title, url in (("Home", "https://one.test"), ("Cabin", "https://two.test")):
        entry = MockConfigEntry(
            domain=DOMAIN,
            title=title,
            data={CONF_URL: url, CONF_LATITUDE: 37.98, CONF_LONGITUDE: 23.73},
        )
        await setup_integration(hass, entry)
        entries.append(entry)

    assert state(hass, "apparent_temperature").state == "9.0"
    assert state(hass, "apparent_temperature", "skyluma_cabin").state == "-25.0"
    assert state(hass, "european_aqi").state == "20.0"
    aqi = state(hass, "european_aqi", "skyluma_cabin")
    assert (aqi.state, aqi.attributes["category"]) == ("90.0", "very_poor")
    assert state(hass, "uv_index").state == "1.0"
    assert state(hass, "uv_index", "skyluma_cabin").state == STATE_UNKNOWN
    assert len(hass.states.async_entity_ids()) == 52

    # 13:00 comes first, and with it the next forecast hour.
    await advance(hass, recorded_time, timedelta(minutes=42))
    home_aqi = state(hass, "european_aqi").state

    # One changes; the other is neither changed nor written.
    written = follow_writes(hass, [reading_id(key) for key in ENABLED_READINGS])
    for entry in (cabin.environment["current"], *cabin.environment["hourly"]):
        entry.update(europeanAqi=35.0, europeanAqiCategory="fair")
    cabin.weather = None
    aioclient_mock.clear_requests()
    aioclient_mock.get("https://two.test/api/weather", status=503)
    aioclient_mock.get(
        "https://two.test/api/environment", json=deepcopy(cabin.environment)
    )
    aioclient_mock.get("https://one.test/api/weather", status=503)
    aioclient_mock.get("https://one.test/api/environment", status=503)
    await advance(hass, recorded_time, ENVIRONMENT_REFRESH - timedelta(minutes=42))

    assert state(hass, "european_aqi", "skyluma_cabin").state == "35.0"
    assert state(hass, "european_aqi").state == home_aqi
    assert written == []

    # Removing one leaves the other's sensors and values.
    await hass.config_entries.async_remove(entries[1].entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(reading_id("european_aqi", "skyluma_cabin")) is None
    assert state(hass, "european_aqi").state == "20.0"
    assert len(hass.states.async_entity_ids()) == 26
