"""Tests that members the rules do not need cannot change what the rules say.

SkyLuma's answers carry far more than the ventilation rules read: forecasts,
sun times, UV, a time zone. Whatever these hold, and whether they are there
at all, the decision, its wording, the feedback, the freshness of the values
and the requests stay the same.
"""

from copy import deepcopy
from datetime import timedelta
import json
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import ATTR_ENTITY_ID, CONF_LATITUDE, CONF_LONGITUDE, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import CONF_INDOOR_PM25, DOMAIN
from custom_components.skyluma.context import (
    OutdoorData,
    Quantity,
    SensorReading,
    build_snapshot,
)
from custom_components.skyluma.decision import (
    PHRASES,
    VentilationThresholds,
    evaluate_ventilation,
    explain,
)
from custom_components.skyluma.health import (
    Endpoint,
    EndpointStatus,
    data_status,
    measurements,
    problems,
    service_status,
    unusable,
)
from custom_components.skyluma.models import EnvironmentData, WeatherData

from .conftest import LATITUDE, LONGITUDE, RECORDED_AT, advance, load_fixture

pytestmark = pytest.mark.usefixtures("recorded_time")

# What the rules and the existing entities read. Everything else is optional.
WEATHER_NEEDED = {"provider", "current", "hourly"}
READING_NEEDED = {
    "time",
    "temperature",
    "humidity",
    "pressure",
    "windSpeed",
    "windGusts",
    "precipitationProbability",
    "precipitationAmount",
}
ENVIRONMENT_NEEDED = {"location", "fetchedAt", "availability", "current", "hourly"}
HOUR_NEEDED = {"time", "pm25", "pm10", "europeanAqi"}

# The entities an entry had before the weather entity, by the end of their
# unique ID.
ROLES = (
    "outdoor_pm25",
    "outdoor_pm10",
    "outdoor_temperature",
    "outdoor_humidity",
    "outdoor_pressure",
    "wind_speed",
    "wind_gusts",
    "ventilation_recommendation",
    "ventilation_reason",
    "min_outdoor_temperature",
    "too_cold_ratings",
    "feedback_status",
    "too_cold",
    "reset_adaptation",
    "weather_connection",
    "air_quality_connection",
    "weather_last_update",
    "air_quality_last_update",
    "service_status",
)

INDOOR = "sensor.living_room_pm25"
PM25_ATTRIBUTES = {"device_class": "pm25", "unit_of_measurement": "μg/m³"}

# Values no member should hold, of every JSON kind.
GARBAGE: tuple[Any, ...] = (
    "not a value",
    "",
    -1e308,
    float("nan"),
    float("inf"),
    True,
    [],
    [None, 7, "x", {}],
    {},
    {"time": "yesterday", "date": 5, "sunrise": []},
    # Values of the right kind and far out of any range.
    "9" * 5000,
    10**400,
    -(10**15),
    "0001-01-01T00:00:00+02:00",
    "9999-12-31T23:59:59-02:00",
    "9999-12-31",
)


def _keep(data: dict[str, Any], needed: set[str]) -> dict[str, Any]:
    return {key: value for key, value in data.items() if key in needed}


def without_optional(
    weather: dict[str, Any], environment: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return the answers with nothing but what the rules read."""
    weather = _keep(weather, WEATHER_NEEDED)
    weather["current"] = _keep(weather["current"], READING_NEEDED)
    weather["hourly"] = [_keep(hour, READING_NEEDED) for hour in weather["hourly"]]
    environment = _keep(environment, ENVIRONMENT_NEEDED)
    environment["availability"] = _keep(environment["availability"], {"airQuality"})
    environment["current"] = _keep(environment["current"], HOUR_NEEDED)
    environment["hourly"] = [_keep(hour, HOUR_NEEDED) for hour in environment["hourly"]]
    return weather, environment


def _spoil(data: dict[str, Any], needed: set[str], value: Any) -> None:
    for key in data:
        if key not in needed:
            data[key] = deepcopy(value)


def with_garbage(
    weather: dict[str, Any], environment: dict[str, Any], value: Any
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return the answers with `value` in every member the rules do not read."""
    weather, environment = deepcopy(weather), deepcopy(environment)
    _spoil(weather, WEATHER_NEEDED, value)
    _spoil(weather["current"], READING_NEEDED, value)
    for hour in weather["hourly"]:
        _spoil(hour, READING_NEEDED, value)
    _spoil(environment, ENVIRONMENT_NEEDED, value)
    _spoil(environment["availability"], {"airQuality"}, value)
    _spoil(environment["current"], HOUR_NEEDED, value)
    for hour in environment["hourly"]:
        _spoil(hour, HOUR_NEEDED, value)
    return weather, environment


def with_other_values(
    weather: dict[str, Any], environment: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return the answers with a different, valid forecast around the present."""
    weather, environment = deepcopy(weather), deepcopy(environment)
    weather["timezone"], weather["utcOffsetSeconds"] = "Pacific/Kiritimati", 50400
    weather["current"].update(
        feelsLike=-40.0,
        icon="99",
        windDirection=359,
        sunrise="2026-12-26T12:18:00Z",
        sunset="2026-12-26T12:19:00Z",
    )
    for hour in weather["hourly"]:
        hour.update(
            feelsLike=55.0, icon="0", visibility=0.0, dewPoint=-60.0, windDirection=0
        )
    weather["daily"] = [
        {**weather["daily"][0], "date": f"2026-12-{day}", "maxTemperature": 59.0}
        for day in range(20, 31)
    ]
    weather["daylight"] = [
        {"date": "2026-12-26", "sunrise": None, "sunset": None, "polar": "polar-night"}
    ]
    for hour in (environment["current"], *environment["hourly"]):
        hour["uvIndex"] = 14.0
    environment["daily"] = [{"date": "2026-12-26", "uvIndexMax": 15.0}]
    return weather, environment


def variants() -> dict[str, tuple[dict[str, Any], dict[str, Any]]]:
    """Return the recorded answers with their optional members changed."""
    weather, environment = (
        load_fixture("weather.json"),
        load_fixture("environment.json"),
    )
    return {
        "without optional members": without_optional(weather, environment),
        "another forecast": with_other_values(weather, environment),
        **{
            f"garbage {index}": with_garbage(weather, environment, value)
            for index, value in enumerate(GARBAGE)
        },
    }


VARIANTS = variants()


def judged(weather: dict[str, Any], environment: dict[str, Any]) -> tuple[Any, ...]:
    """Return everything the rules and the health model make of two answers."""
    snapshot = build_snapshot(
        now=RECORDED_AT,
        indoor={
            Quantity.PM25: SensorReading(
                state="40",
                unit="μg/m³",
                reported_at=RECORDED_AT,
                changed_at=RECORDED_AT,
            )
        },
        outdoor=OutdoorData(
            environment=EnvironmentData.from_api(environment),
            environment_received_at=RECORDED_AT,
            weather=WeatherData.from_api(weather),
            weather_received_at=RECORDED_AT,
        ),
    )
    decision = evaluate_ventilation(snapshot, VentilationThresholds())
    endpoints = {
        endpoint: EndpointStatus(connected=True, last_success=RECORDED_AT)
        for endpoint in Endpoint
    }
    return (
        snapshot,
        decision,
        explain(decision, phrases=PHRASES["en"], temperature_unit="°C"),
        service_status(endpoints, snapshot.outdoor),
        problems(endpoints, snapshot.outdoor),
        [
            (
                data_status(measurements(endpoint, snapshot.outdoor)),
                unusable(measurements(endpoint, snapshot.outdoor)),
            )
            for endpoint in Endpoint
        ],
    )


@pytest.mark.parametrize("name", VARIANTS)
def test_the_rules_see_the_same_whatever_the_optional_members_hold(name: str) -> None:
    recorded = judged(load_fixture("weather.json"), load_fixture("environment.json"))

    assert judged(*VARIANTS[name]) == recorded
    # The recorded answers are worth comparing with: all is fresh and decided.
    snapshot, decision = recorded[0], recorded[1]
    assert snapshot.outdoor.temperature.value == 11.3
    assert snapshot.outdoor.pm25.value == 4.3
    assert decision.verdict == "do_not_ventilate"
    assert recorded[3] == "operational"


def _entry(url: str, title: str) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title=title,
        data={CONF_URL: url, CONF_LATITUDE: LATITUDE, CONF_LONGITUDE: LONGITUDE},
        options={CONF_INDOOR_PM25: INDOOR},
    )


def shown(hass: HomeAssistant, entry: MockConfigEntry) -> dict[str, Any]:
    """Return the state and attributes of an entry's entities, by their role."""
    registry = er.async_get(hass)
    found: dict[str, Any] = {}
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        role = entity.unique_id.removeprefix(f"{entry.entry_id}_")
        if role not in ROLES:
            continue
        state = hass.states.get(entity.entity_id)
        assert state is not None
        attributes = dict(state.attributes)
        attributes.pop("friendly_name")
        found[role] = (state.state, attributes)
    assert sorted(found) == sorted(ROLES)
    return found


SERVERS = ("https://recorded.test", "https://other.test")
type Answers = dict[str, tuple[dict[str, Any], dict[str, Any]]]


def answers_of(name: str) -> Answers:
    """Return what the two servers answer: the recorded data, and a variant."""
    answers: Answers = {}
    for url, variant in zip(SERVERS, (None, name), strict=True):
        weather, environment = (
            (load_fixture("weather.json"), load_fixture("environment.json"))
            if variant is None
            else deepcopy(VARIANTS[variant])
        )
        # Mild and clean outside, so that ventilating is recommended.
        weather["current"]["temperature"] = 12.5
        for hour in weather["hourly"]:
            hour["temperature"] = 12.5
        for hour in (environment["current"], *environment["hourly"]):
            hour["pm25"] = 8.0
        answers[url] = (weather, environment)
    return answers


def serve(
    mock: AiohttpClientMocker,
    answers: Answers,
    *,
    status: int = 200,
    headers: dict[str, str] | None = None,
) -> None:
    """Make both servers answer, or fail with `status`."""
    mock.clear_requests()
    for url, (weather, environment) in answers.items():
        if status == 200:
            # As text, the way a server sends it: also numbers and values
            # that a test helper would not encode.
            mock.get(f"{url}/api/weather", text=json.dumps(weather))
            mock.get(f"{url}/api/environment", text=json.dumps(environment))
        else:
            for path in ("weather", "environment"):
                mock.get(f"{url}/api/{path}", status=status, headers=headers)


def asked(mock: AiohttpClientMocker) -> list[list[str]]:
    """Return what each server was asked for, in order."""
    return [
        [call[1].path for call in mock.mock_calls if str(call[1]).startswith(url)]
        for url in SERVERS
    ]


async def rate(hass: HomeAssistant, entries: list[MockConfigEntry]) -> None:
    """Bring about a new recommendation and rate it as too cold, everywhere."""
    hass.states.async_set(INDOOR, "10", PM25_ATTRIBUTES)
    await hass.async_block_till_done()
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    await hass.async_block_till_done()
    for entry in entries:
        button = er.async_get(hass).async_get_entity_id(
            "button", DOMAIN, f"{entry.entry_id}_too_cold"
        )
        await hass.services.async_call(
            "button", "press", {ATTR_ENTITY_ID: button}, blocking=True
        )
    await hass.async_block_till_done()


@pytest.mark.parametrize("name", VARIANTS)
async def test_two_servers_that_differ_only_in_optional_members_look_the_same(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    recorded_time: FrozenDateTimeFactory,
    name: str,
) -> None:
    """One location asked from two servers, through a day in the life.

    The first serves the recorded answers, the second the same with other
    optional members. The entities of the two are compared after setup,
    after feedback changed the minimum, during an outage and after it.
    """
    answers = answers_of(name)

    def same() -> dict[str, Any]:
        recorded, other = (shown(hass, entry) for entry in entries)
        assert other == recorded
        to_recorded, to_other = asked(aioclient_mock)
        assert to_other == to_recorded
        return recorded

    async def pass_time(periods: int) -> None:
        for _ in range(periods):
            await advance(hass, recorded_time, timedelta(minutes=10, seconds=2))
            hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES, force_update=True)
            await hass.async_block_till_done()
            same()

    serve(aioclient_mock, answers)
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    entries = [_entry(url, f"Place {index}") for index, url in enumerate(SERVERS)]
    for entry in entries:
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    first = same()
    assert first["ventilation_recommendation"][0] == "ventilate"
    assert first["service_status"][0] == "operational"
    assert first["weather_connection"][1]["data_status"] == "fresh"
    assert first["weather_connection"][1]["unusable_measurements"] == []

    # Three ratings on three recommendations raise the minimum by 1 °C.
    for _ in range(3):
        await rate(hass, entries)
    rated = same()
    assert rated["min_outdoor_temperature"][0] == "13.0"
    assert rated["ventilation_recommendation"][0] == "do_not_ventilate"

    # Both servers fail and ask for an hour's rest.
    serve(aioclient_mock, answers, status=503, headers={"Retry-After": "3600"})
    await pass_time(13)
    outage = same()
    assert outage["air_quality_connection"][0] == "off"
    assert outage["outdoor_pm25"][0] == "unavailable"
    assert outage["ventilation_recommendation"][0] == "insufficient_data"
    assert len(asked(aioclient_mock)[0]) > 0

    serve(aioclient_mock, answers)
    await pass_time(7)
    assert same()["air_quality_connection"][0] == "on"
