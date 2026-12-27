"""Tests for the further values: what each is at one moment."""

from copy import deepcopy
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from custom_components.skyluma.context import OutdoorData
from custom_components.skyluma.models import EnvironmentData, WeatherData
from custom_components.skyluma.readings import (
    ENVIRONMENT_KEYS,
    ESTIMATE,
    FORECAST,
    KEYS,
    POLLEN_KEYS,
    WEATHER_KEYS,
    Reading,
    Readings,
    ValueStatus,
    build_readings,
)

from .weather_data import (
    HOUR,
    POLLEN,
    environment_answer,
    stamp,
    weather_answer,
    without_pollen,
)

START = datetime(2026, 12, 26, 12, tzinfo=UTC)
# Both answers arrived then.
RECEIVED = START + timedelta(minutes=18, seconds=41)
ATHENS = ZoneInfo("Europe/Athens")
# A level of every type that has levels, each of them the lowest.
NO_POLLEN = dict.fromkeys(("alder", "birch", "grass", "mugwort", "ragweed"), "none")
MINUTE = timedelta(minutes=1)

# Where each value is in the answers: the endpoint, whether it is read from
# the current conditions or from the forecast hour, and its member.
WEATHER_MEMBERS = {
    "apparent_temperature": ("current", "feelsLike"),
    "wind_direction": ("current", "windDirection"),
    "dew_point": ("hourly", "dewPoint"),
    "visibility": ("hourly", "visibility"),
    "precipitation_probability": ("hourly", "precipitationProbability"),
    "precipitation": ("hourly", "precipitationAmount"),
    "solar_radiation": ("hourly", "solarRadiation"),
}
ENVIRONMENT_MEMBERS = {
    "european_aqi": "europeanAqi",
    "us_aqi": "usAqi",
    "nitrogen_dioxide": "nitrogenDioxide",
    "ozone": "ozone",
    "sulphur_dioxide": "sulphurDioxide",
    "carbon_monoxide": "carbonMonoxide",
    "dust": "dust",
    "uv_index": "uvIndex",
    "uv_index_clear_sky": "uvIndexClearSky",
}
# The optional ones among them: a rule reads the others, and an answer in
# which one of those is no number is refused as a whole.
OPTIONAL_WEATHER = ("apparent_temperature", "wind_direction", "dew_point")
OPTIONAL_WEATHER_HOURLY = ("visibility", "solar_radiation")
OPTIONAL_ENVIRONMENT = tuple(
    key for key in ENVIRONMENT_MEMBERS if key != "european_aqi"
)


def answers() -> tuple[dict[str, Any], dict[str, Any]]:
    """Return a weather and an environment answer from 12:00, 48 hours each."""
    environment = environment_answer(START)
    environment["fetchedAt"] = stamp(RECEIVED)
    return weather_answer(START), environment


def read(
    weather: dict[str, Any] | None,
    environment: dict[str, Any] | None,
    now: datetime = RECEIVED,
    *,
    zone: ZoneInfo | None = ATHENS,
    received: datetime = RECEIVED,
) -> Readings:
    """Return the readings at `now` from answers that arrived at `received`."""
    return build_readings(
        now=now,
        outdoor=OutdoorData(
            weather=None if weather is None else WeatherData.from_api(weather),
            weather_received_at=None if weather is None else received,
            environment=(
                None if environment is None else EnvironmentData.from_api(environment)
            ),
            environment_received_at=None if environment is None else received,
        ),
        zone=zone,
    )


def set_weather(weather: dict[str, Any], key: str, value: Any) -> None:
    """Put `value` where the reading `key` is taken from at 12:18."""
    part, member = WEATHER_MEMBERS[key]
    if part == "current":
        weather["current"][member] = value
    weather["hourly"][0][member] = value


def set_environment(environment: dict[str, Any], key: str, value: Any) -> None:
    """Put `value` where the reading `key` is taken from at 12:18."""
    for entry in (environment["current"], environment["hourly"][0]):
        if key in POLLEN_KEYS:
            entry["pollen"][key.removeprefix("pollen_")] = value
        else:
            entry[ENVIRONMENT_MEMBERS[key]] = value


# --- What the answers say ------------------------------------------------------


def test_every_sensor_has_a_reading() -> None:
    assert set(KEYS) == {*WEATHER_MEMBERS, *ENVIRONMENT_MEMBERS, *POLLEN_KEYS} | {
        "pollen_level"
    }
    assert len(KEYS) == 23
    assert set(read(*answers()).values) == set(KEYS)
    assert set(read(None, None).values) == set(KEYS)


def test_values_of_full_answers() -> None:
    readings = read(*answers())

    assert {key: reading.value for key, reading in readings.values.items()} == {
        # From the current conditions, which are 18 minutes old.
        "apparent_temperature": 9.0,
        "wind_direction": 190.0,
        # Only forecast per hour: those of the hour from 12:00.
        "dew_point": 4.8,
        "visibility": 20000.0,
        "precipitation_probability": 0.0,
        "precipitation": 0.0,
        "solar_radiation": 0.0,
        "european_aqi": 20.0,
        "us_aqi": 40.0,
        "nitrogen_dioxide": 11.0,
        "ozone": 50.0,
        "sulphur_dioxide": 2.0,
        "carbon_monoxide": 210.0,
        "dust": 1.0,
        "uv_index": 1.0,
        "uv_index_clear_sky": 2.0,
        "pollen_alder": 3.5,
        "pollen_birch": 120.0,
        "pollen_grass": 0.0,
        "pollen_mugwort": 0.4,
        "pollen_olive": 7.0,
        "pollen_ragweed": 1.2,
        "pollen_level": "high",
    }
    assert {reading.status for reading in readings.values.values()} == {
        ValueStatus.REPORTED
    }


def test_kinds_and_times_of_full_answers() -> None:
    readings = read(*answers()).values

    # What SkyLuma calls current is its estimate of the present, as of the
    # answer; everything else is the forecast for an hour or a day.
    for key in ("apparent_temperature", "wind_direction"):
        assert (readings[key].kind, readings[key].valid_from) == (ESTIMATE, RECEIVED)
    for key in KEYS:
        if key in ("apparent_temperature", "wind_direction", "pollen_level"):
            continue
        assert (readings[key].kind, readings[key].valid_from) == (FORECAST, START), key
    # The level is the one of the calendar day in Athens.
    assert readings["pollen_level"].kind == FORECAST
    assert readings["pollen_level"].valid_from == datetime(
        2026, 12, 26, tzinfo=ATHENS
    ).astimezone(UTC)


def test_what_belongs_to_a_value() -> None:
    weather, environment = answers()
    set_environment(environment, "european_aqi", 85.0)
    for entry in (environment["current"], environment["hourly"][0]):
        entry["europeanAqiCategory"] = "very-poor"
        entry["europeanAqiMainPollutant"] = "pm2-5"
        entry["usAqiCategory"] = "unhealthy-for-sensitive-groups"
        entry["uvCategory"] = "very-high"

    readings = read(weather, environment).values

    # The codes are SkyLuma's, written the way states are.
    assert dict(readings["european_aqi"].details) == {
        "category": "very_poor",
        "main_pollutant": "pm2_5",
    }
    assert dict(readings["us_aqi"].details) == {
        "category": "unhealthy_for_sensitive_groups"
    }
    assert dict(readings["uv_index"].details) == {"category": "very_high"}
    assert dict(readings["pollen_birch"].details) == {"level": "high"}
    assert dict(readings["pollen_grass"].details) == {"level": "none"}
    # No level is defined for olive, so its sensor has no such attribute.
    assert readings["pollen_olive"].details == ()
    assert dict(readings["pollen_level"].details) == {
        "alder": "low",
        "birch": "high",
        "grass": "none",
        "mugwort": "low",
        "ragweed": "moderate",
    }
    for key in ("nitrogen_dioxide", "dust", "dew_point", "solar_radiation"):
        assert readings[key].details == ()


@pytest.mark.parametrize(
    ("member", "detail"),
    [
        ("europeanAqiCategory", "category"),
        ("europeanAqiMainPollutant", "main_pollutant"),
    ],
)
@pytest.mark.parametrize("code", [None, "", "GOOD", "purple", 3, True, ["good"], {}])
def test_code_that_is_not_one_of_skylumas_is_not_passed_on(
    member: str, detail: str, code: Any
) -> None:
    weather, environment = answers()
    for entry in (environment["current"], environment["hourly"][0]):
        entry[member] = code

    reading = read(weather, environment).values["european_aqi"]

    # The value itself is untouched by it.
    assert (reading.status, reading.value) == (ValueStatus.REPORTED, 20.0)
    assert dict(reading.details)[detail] is None


# --- Zero, missing, malformed, not supported -----------------------------------


@pytest.mark.parametrize("key", [*WEATHER_MEMBERS, *ENVIRONMENT_MEMBERS, *POLLEN_KEYS])
def test_zero_is_a_value(key: str) -> None:
    weather, environment = answers()
    if key in WEATHER_MEMBERS:
        set_weather(weather, key, 0)
    else:
        set_environment(environment, key, 0.0)

    reading = read(weather, environment).values[key]

    assert reading.status is ValueStatus.REPORTED
    assert reading.value == 0.0
    assert reading.value is not None


@pytest.mark.parametrize("absent", ["null", "left out"])
@pytest.mark.parametrize(
    "key",
    [
        *OPTIONAL_WEATHER,
        *OPTIONAL_WEATHER_HOURLY,
        "precipitation_probability",
        "precipitation",
        *ENVIRONMENT_MEMBERS,
        *POLLEN_KEYS,
    ],
)
def test_value_that_is_not_there_is_not_reported(key: str, absent: str) -> None:
    weather, environment = answers()
    if key in WEATHER_MEMBERS:
        set_weather(weather, key, None)
        if absent == "left out" and key not in (
            "precipitation_probability",
            "precipitation",
        ):
            member = WEATHER_MEMBERS[key][1]
            weather["current"].pop(member, None)
            del weather["hourly"][0][member]
    else:
        set_environment(environment, key, None)
        if absent == "left out" and key in OPTIONAL_ENVIRONMENT:
            for entry in (environment["current"], environment["hourly"][0]):
                del entry[ENVIRONMENT_MEMBERS[key]]
        if absent == "left out" and key in POLLEN_KEYS:
            for entry in (environment["current"], environment["hourly"][0]):
                del entry["pollen"][key.removeprefix("pollen_")]

    readings = read(weather, environment).values

    assert readings[key].status is ValueStatus.NOT_REPORTED
    assert readings[key].value is None
    assert readings[key].usable
    # It is the only one: no other value is affected.
    assert [k for k, r in readings.items() if r.status is not ValueStatus.REPORTED] == [
        key
    ]


MALFORMED = [
    "12",
    "",
    True,
    False,
    [],
    [1.0],
    {},
    {"value": 1.0},
    -0.5,
    -1e300,
    1e300,
    10**400,
]


@pytest.mark.parametrize("value", MALFORMED, ids=repr)
@pytest.mark.parametrize(
    "key",
    [*OPTIONAL_WEATHER, *OPTIONAL_WEATHER_HOURLY, *OPTIONAL_ENVIRONMENT, *POLLEN_KEYS],
)
def test_value_that_cannot_be_one_is_invalid_and_never_a_number(
    key: str, value: Any
) -> None:
    if key in ("apparent_temperature", "dew_point") and value == -0.5:
        # Half a degree below zero is a temperature; this is none.
        value = -300.0
    weather, environment = answers()
    if key in WEATHER_MEMBERS:
        set_weather(weather, key, value)
    else:
        set_environment(environment, key, value)

    readings = read(weather, environment).values

    assert readings[key].status is ValueStatus.INVALID
    assert readings[key].value is None
    assert readings[key].usable
    assert [k for k, r in readings.items() if r.status is not ValueStatus.REPORTED] == [
        key
    ]


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("apparent_temperature", 80.01),
        ("apparent_temperature", -120.01),
        ("wind_direction", 360.01),
        ("dew_point", 60.01),
        ("solar_radiation", 2000.01),
        ("visibility", 1e300),
        ("uv_index", 30.01),
        ("uv_index_clear_sky", 30.01),
        ("us_aqi", 5000.01),
        ("european_aqi", 5000.01),
        ("european_aqi", -1.0),
        ("ozone", 1_000_000.01),
        ("pollen_birch", 1_000_000.01),
        ("precipitation_probability", 100.01),
        ("precipitation_probability", -0.01),
        ("precipitation", 500.01),
        ("precipitation", -0.01),
    ],
)
def test_value_beyond_what_can_be_is_invalid(key: str, value: float) -> None:
    weather, environment = answers()
    if key in WEATHER_MEMBERS:
        set_weather(weather, key, value)
    else:
        set_environment(environment, key, value)

    reading = read(weather, environment).values[key]

    assert (reading.status, reading.value) == (ValueStatus.INVALID, None)


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("apparent_temperature", 80.0),
        ("apparent_temperature", -120.0),
        ("wind_direction", 360.0),
        ("dew_point", 60.0),
        ("solar_radiation", 2000.0),
        ("uv_index", 30.0),
        ("uv_index_clear_sky", 30.0),
        ("us_aqi", 5000.0),
        ("european_aqi", 5000.0),
        ("ozone", 1_000_000.0),
        ("pollen_birch", 1_000_000.0),
        ("precipitation_probability", 100.0),
        ("precipitation", 500.0),
    ],
)
def test_value_at_the_limit_is_a_value(key: str, value: float) -> None:
    weather, environment = answers()
    if key in WEATHER_MEMBERS:
        set_weather(weather, key, value)
    else:
        set_environment(environment, key, value)

    reading = read(weather, environment).values[key]

    assert (reading.status, reading.value) == (ValueStatus.REPORTED, value)


@pytest.mark.parametrize("pollen", ["none", 4, True, [], [1.0, 2.0]], ids=repr)
def test_pollen_that_is_no_object_is_invalid(pollen: Any) -> None:
    weather, environment = answers()
    for entry in (environment["current"], environment["hourly"][0]):
        entry["pollen"] = pollen

    readings = read(weather, environment).values

    for key in POLLEN_KEYS:
        assert (readings[key].status, readings[key].value) == (
            ValueStatus.INVALID,
            None,
        )
    # The levels of the day are another member and are still told.
    assert readings["pollen_level"].value == "high"
    assert dict(readings["pollen_birch"].details) == {"level": "high"}
    assert readings["european_aqi"].status is ValueStatus.REPORTED


@pytest.mark.parametrize("pollen", [None, "left out"])
def test_pollen_that_is_not_there_is_not_reported(pollen: Any) -> None:
    weather, environment = answers()
    for entry in (environment["current"], environment["hourly"][0]):
        entry["pollen"] = pollen
        if pollen == "left out":
            del entry["pollen"]

    readings = read(weather, environment).values

    for key in POLLEN_KEYS:
        assert readings[key].status is ValueStatus.NOT_REPORTED


def test_place_without_pollen_forecast_is_not_supported() -> None:
    weather, environment = answers()

    readings = read(weather, without_pollen(environment)).values

    for key in (*POLLEN_KEYS, "pollen_level"):
        assert readings[key].status is ValueStatus.NOT_SUPPORTED, key
        assert readings[key].value is None
        # Not the same as having no answer.
        assert readings[key].usable
    assert dict(readings["pollen_level"].details) == dict.fromkeys(
        ("alder", "birch", "grass", "mugwort", "ragweed")
    )
    # Nothing else is touched by it.
    assert {readings[key].status for key in KEYS if not key.startswith("pollen_")} == {
        ValueStatus.REPORTED
    }


@pytest.mark.parametrize("status", ["available", "partial", None, "gone", 7])
def test_missing_pollen_where_there_is_a_forecast_is_not_reported(status: Any) -> None:
    weather, environment = answers()
    without_pollen(environment)
    environment["availability"]["pollen"]["status"] = status

    readings = read(weather, environment).values

    for key in (*POLLEN_KEYS, "pollen_level"):
        assert readings[key].status is ValueStatus.NOT_REPORTED, key


def test_zero_pollen_out_of_season_is_zero_and_no_level_is_none() -> None:
    weather, environment = answers()
    for entry in (environment["current"], *environment["hourly"]):
        entry["pollen"] = dict.fromkeys(POLLEN, 0.0)
    for day in environment["daily"]:
        day["pollenLevel"] = {
            kind: None if kind == "olive" else "none" for kind in POLLEN
        }

    readings = read(weather, environment).values

    for key in POLLEN_KEYS:
        assert (readings[key].status, readings[key].value) == (
            ValueStatus.REPORTED,
            0.0,
        )
    # "none" is a level, the lowest; it is not the absence of one.
    assert (readings["pollen_level"].status, readings["pollen_level"].value) == (
        ValueStatus.REPORTED,
        "none",
    )


@pytest.mark.parametrize(
    ("supports", "status"),
    [
        (False, ValueStatus.NOT_SUPPORTED),
        (True, ValueStatus.NOT_REPORTED),
        (None, ValueStatus.NOT_REPORTED),
        ("no", ValueStatus.NOT_REPORTED),
    ],
)
def test_solar_radiation_a_provider_does_not_have(
    supports: Any, status: ValueStatus
) -> None:
    weather, environment = answers()
    weather["capabilities"] = {"supportsSolarRadiation": supports}
    for entry in weather["hourly"]:
        entry["solarRadiation"] = None

    readings = read(weather, environment).values

    assert readings["solar_radiation"].status is status
    assert [k for k, r in readings.items() if r.status is not ValueStatus.REPORTED] == [
        "solar_radiation"
    ]


def test_solar_radiation_that_is_there_is_shown_whatever_the_provider_says() -> None:
    weather, environment = answers()
    weather["capabilities"] = {"supportsSolarRadiation": False}
    weather["hourly"][0]["solarRadiation"] = 312.0

    reading = read(weather, environment).values["solar_radiation"]

    assert (reading.status, reading.value) == (ValueStatus.REPORTED, 312.0)


# --- Pollen level ---------------------------------------------------------------


# Which level five levels give, and what fewer or spoiled ones give, is in
# test_pollen_level.py.


def test_pollen_level_changes_at_midnight_at_the_location() -> None:
    weather, environment = answers()
    environment["daily"][0]["pollenLevel"] = {**NO_POLLEN, "birch": "low"}
    environment["daily"][1]["pollenLevel"] = {**NO_POLLEN, "birch": "very-high"}
    # Midnight in Athens is 22:00 UTC. The answer must still be usable then.
    midnight = datetime(2026, 12, 27, tzinfo=ATHENS).astimezone(UTC)
    received = midnight - 30 * MINUTE
    environment["fetchedAt"] = stamp(received)

    def level(now: datetime, zone: ZoneInfo | None = ATHENS) -> Reading:
        return read(weather, environment, now, zone=zone, received=received).values[
            "pollen_level"
        ]

    before = read(weather, environment, midnight - MINUTE, received=received)
    assert before.values["pollen_level"].value == "low"
    assert before.next_change_at is not None
    assert before.next_change_at <= midnight
    assert level(midnight - timedelta(microseconds=1)).value == "low"
    assert level(midnight).value == "very_high"
    assert level(midnight).valid_from == midnight
    # Without the zone, the answer's offset from UTC says which day it is.
    assert level(midnight - MINUTE, None).value == "low"
    assert level(midnight, None).value == "very_high"


def test_pollen_level_without_any_way_to_tell_the_day_is_not_reported() -> None:
    weather, environment = answers()
    del environment["utcOffsetSeconds"]

    readings = read(weather, environment, zone=None).values

    assert readings["pollen_level"].status is ValueStatus.NOT_REPORTED
    assert readings["pollen_level"].valid_from is None
    assert dict(readings["pollen_birch"].details) == {"level": None}
    # The hour's own values need no calendar.
    assert readings["pollen_birch"].value == 120.0


def test_pollen_level_of_a_day_the_answer_does_not_have_is_not_reported() -> None:
    weather, environment = answers()
    environment["daily"] = environment["daily"][1:]

    reading = read(weather, environment).values["pollen_level"]

    assert (reading.status, reading.value) == (ValueStatus.NOT_REPORTED, None)


# --- Time ------------------------------------------------------------------------


def test_values_follow_the_forecast_hour() -> None:
    weather, environment = answers()
    weather["hourly"][1].update(
        feelsLike=4.0,
        windDirection=45,
        dewPoint=1.5,
        visibility=900.0,
        precipitationProbability=80,
        precipitationAmount=2.4,
        solarRadiation=120.0,
    )
    environment["hourly"][1].update(europeanAqi=61.0, europeanAqiCategory="poor")
    next_hour = START + HOUR

    first = read(weather, environment)
    assert first.next_change_at == next_hour
    just_before = read(weather, environment, next_hour - timedelta(microseconds=1))
    assert just_before.values == first.values

    second = read(weather, environment, next_hour)
    values = {key: reading.value for key, reading in second.values.items()}
    # The current conditions stand for the present for an hour after the
    # answer, so these two are still theirs at 13:00.
    assert values["apparent_temperature"] == 9.0
    assert values["wind_direction"] == 190.0
    assert values["dew_point"] == 1.5
    assert values["visibility"] == 900.0
    assert values["precipitation_probability"] == 80.0
    assert values["precipitation"] == 2.4
    assert values["solar_radiation"] == 120.0
    assert values["european_aqi"] == 61.0
    assert values["uv_index"] == 1.1
    assert second.values["dew_point"].valid_from == next_hour
    assert dict(second.values["european_aqi"].details)["category"] == "poor"
    assert second.next_change_at == RECEIVED + HOUR

    # From then on they are the forecast hour's as well.
    third = read(weather, environment, RECEIVED + HOUR + timedelta(microseconds=1))
    assert third.values["apparent_temperature"] == Reading(
        status=ValueStatus.REPORTED, value=4.0, kind=FORECAST, valid_from=next_hour
    )
    assert third.values["wind_direction"].value == 45.0
    assert third.next_change_at == START + 2 * HOUR


def test_without_current_conditions_the_forecast_hour_is_used() -> None:
    weather, environment = answers()
    weather["current"] = None

    readings = read(weather, environment).values

    assert readings["apparent_temperature"] == Reading(
        status=ValueStatus.REPORTED, value=8.5, kind=FORECAST, valid_from=START
    )
    assert readings["wind_direction"].value == 180.0


def test_no_forecast_hour_for_the_present_is_not_reported() -> None:
    weather, environment = answers()
    weather["hourly"] = weather["hourly"][2:]
    environment["hourly"] = environment["hourly"][2:]
    environment["current"] = None

    readings = read(weather, environment)

    assert readings.values["apparent_temperature"].value == 9.0
    for key in KEYS:
        if key in ("apparent_temperature", "wind_direction", "pollen_level"):
            continue
        assert readings.values[key].status is ValueStatus.NOT_REPORTED, key
        assert readings.values[key].valid_from is None
    assert readings.values["pollen_level"].value == "high"
    # The first hour there is begins at 14:00; the current conditions stop
    # standing for the present before that.
    assert readings.next_change_at == RECEIVED + HOUR


def test_dew_point_and_visibility_of_the_current_conditions_come_first() -> None:
    weather, environment = answers()
    weather["current"].update(dewPoint=6.1, visibility=15000.0)

    readings = read(weather, environment).values

    assert readings["dew_point"] == Reading(
        status=ValueStatus.REPORTED, value=6.1, kind=ESTIMATE, valid_from=RECEIVED
    )
    assert readings["visibility"].value == 15000.0


@pytest.mark.parametrize(
    ("age", "weather_status", "environment_status"),
    [
        (timedelta(0), ValueStatus.REPORTED, ValueStatus.REPORTED),
        (timedelta(hours=2), ValueStatus.REPORTED, ValueStatus.REPORTED),
        (
            timedelta(hours=2, microseconds=1),
            ValueStatus.REPORTED,
            ValueStatus.STALE,
        ),
        (timedelta(hours=6), ValueStatus.REPORTED, ValueStatus.STALE),
        (timedelta(hours=6, microseconds=1), ValueStatus.STALE, ValueStatus.STALE),
        (timedelta(days=400), ValueStatus.STALE, ValueStatus.STALE),
        # A clock that is a minute behind is tolerated, not more.
        (-timedelta(minutes=1), ValueStatus.REPORTED, ValueStatus.REPORTED),
        (
            -timedelta(minutes=1, microseconds=1),
            ValueStatus.FUTURE_TIMESTAMP,
            ValueStatus.FUTURE_TIMESTAMP,
        ),
    ],
)
def test_answers_are_used_as_long_as_the_snapshot_uses_them(
    age: timedelta, weather_status: ValueStatus, environment_status: ValueStatus
) -> None:
    weather, environment = answers()
    # Forecast hours for every moment asked about.
    environment["hourly"] = [
        {**environment["hourly"][0], "time": stamp(START + n * HOUR)}
        for n in range(-2, 8)
    ]
    weather["hourly"] = [
        {**weather["hourly"][0], "time": stamp(START + n * HOUR)} for n in range(-2, 8)
    ]

    readings = read(weather, environment, RECEIVED + age).values

    assert {readings[key].status for key in WEATHER_KEYS} == {weather_status}
    assert {
        readings[key].status for key in ENVIRONMENT_KEYS if key != "pollen_level"
    } == {environment_status}
    for key in KEYS:
        if not readings[key].usable:
            # Nothing of an answer that may not be used is kept.
            assert readings[key] == Reading(status=readings[key].status)


def test_when_the_answers_stop_being_usable_is_a_change() -> None:
    weather, environment = answers()
    weather["hourly"] = weather["hourly"][:1]
    environment["hourly"] = environment["hourly"][:1]
    environment["current"] = None
    environment["daily"] = []
    del environment["utcOffsetSeconds"]

    after_the_hour = read(weather, environment, START + HOUR, zone=None)
    assert after_the_hour.next_change_at == RECEIVED + HOUR
    after_current = read(weather, environment, RECEIVED + HOUR + MINUTE, zone=None)
    assert after_current.next_change_at == RECEIVED + 2 * HOUR
    air_quality_gone = read(
        weather, environment, RECEIVED + 2 * HOUR + MINUTE, zone=None
    )
    assert air_quality_gone.next_change_at == RECEIVED + 6 * HOUR
    all_gone = read(weather, environment, RECEIVED + 6 * HOUR + MINUTE, zone=None)
    assert all_gone.next_change_at is None


def test_each_answer_is_judged_on_its_own() -> None:
    weather, environment = answers()

    only_weather = read(weather, None).values
    assert {only_weather[key].status for key in WEATHER_KEYS} == {ValueStatus.REPORTED}
    assert {only_weather[key] for key in ENVIRONMENT_KEYS} == {
        Reading(status=ValueStatus.NO_DATA)
    }

    only_environment = read(None, environment).values
    assert {only_environment[key] for key in WEATHER_KEYS} == {
        Reading(status=ValueStatus.NO_DATA)
    }
    assert {only_environment[key].status for key in ENVIRONMENT_KEYS} == {
        ValueStatus.REPORTED
    }

    nothing = read(None, None)
    assert set(nothing.values.values()) == {Reading(status=ValueStatus.NO_DATA)}
    assert nothing.next_change_at is None


def test_environment_answer_dated_before_it_arrived_ages_from_its_date() -> None:
    weather, environment = answers()
    environment["fetchedAt"] = stamp(RECEIVED - 90 * MINUTE)

    assert (
        read(weather, environment, RECEIVED + 30 * MINUTE).values["ozone"].status
        is ValueStatus.REPORTED
    )
    assert (
        read(weather, environment, RECEIVED + 31 * MINUTE).values["ozone"].status
        is ValueStatus.STALE
    )


def test_now_in_another_zone_is_the_same_moment() -> None:
    weather, environment = answers()

    assert read(weather, environment, RECEIVED.astimezone(ATHENS)) == read(
        weather, environment
    )


def test_readings_do_not_change_the_answers() -> None:
    weather, environment = answers()
    before = deepcopy((weather, environment))

    read(weather, environment)

    assert (weather, environment) == before
