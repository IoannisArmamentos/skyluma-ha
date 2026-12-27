"""Tests for parsing SkyLuma API responses."""

from datetime import UTC, date, datetime
from typing import Any

import pytest

from custom_components.skyluma.models import (
    EnvironmentData,
    InvalidResponseError,
    WeatherData,
)


def test_environment_from_recorded_answer(environment_response: dict[str, Any]) -> None:
    data = EnvironmentData.from_api(environment_response)

    assert (data.latitude, data.longitude) == (37.98, 23.73)
    assert data.fetched_at == datetime(2026, 12, 26, 12, 18, 41, tzinfo=UTC)
    assert data.air_quality_status == "available"
    assert data.current is not None
    assert data.current.time == datetime(2026, 12, 26, 12, tzinfo=UTC)
    assert data.current.pm25 == 4.3
    assert data.current.pm10 == 6.2
    assert data.current.european_aqi == 23.0
    assert len(data.hourly) == 3


def test_environment_keeps_unknown_values_as_none(
    environment_response: dict[str, Any],
) -> None:
    environment_response["current"]["pm25"] = None
    environment_response["availability"]["airQuality"]["status"] = "partial"

    data = EnvironmentData.from_api(environment_response)

    assert data.current is not None
    assert data.current.pm25 is None
    assert data.air_quality_status == "partial"


def test_environment_without_current(environment_response: dict[str, Any]) -> None:
    environment_response["current"] = None

    assert EnvironmentData.from_api(environment_response).current is None


NO_AIR_QUALITY_NOW = {
    "time": None,
    "pm25": None,
    "pm10": None,
    "europeanAqi": None,
}


@pytest.mark.parametrize("current", [None, NO_AIR_QUALITY_NOW, {}])
def test_environment_whose_forecast_does_not_cover_now(
    environment_response: dict[str, Any], current: dict[str, Any] | None
) -> None:
    """Outside the forecast, `current` is an object of nulls; the hours remain."""
    environment_response["current"] = current

    data = EnvironmentData.from_api(environment_response)

    assert data.current is None
    assert [hour.pm25 for hour in data.hourly] == [4.3, 4.5, 5.2]


def test_environment_without_a_current_member(
    environment_response: dict[str, Any],
) -> None:
    del environment_response["current"]

    assert EnvironmentData.from_api(environment_response).current is None


def test_weather_from_recorded_answer(weather_response: dict[str, Any]) -> None:
    data = WeatherData.from_api(weather_response)

    assert data.provider == "openmeteo"
    assert data.current.time is None
    assert data.current.temperature == 11.3
    assert data.current.humidity == 80.0
    assert data.current.pressure == 1016.3
    assert data.current.wind_speed == 2.98
    assert data.current.wind_gusts == 7.8
    assert data.hourly[0].time == datetime(2026, 12, 26, 12, tzinfo=UTC)
    assert data.hourly[0].precipitation_probability == 93.0
    assert data.hourly[0].precipitation_amount == 1.5


@pytest.mark.parametrize(
    "change",
    [
        {"location": None},
        {"location": {"latitude": "37.98", "longitude": 23.73}},
        {"location": {"latitude": None, "longitude": 23.73}},
        {"fetchedAt": None},
        {"fetchedAt": "yesterday"},
        {"fetchedAt": "2026-12-26T12:18:41"},
        {"availability": {"airQuality": {}}},
        {"hourly": None},
        {"hourly": [{"time": "2026-12-26T12:00:00Z", "pm25": True}]},
        {"current": []},
        {"current": "none"},
        {"current": {"time": "now", "pm25": 4.3}},
        {"current": {"time": "2026-12-26T12:00:00", "pm25": 4.3}},
        {"current": {"time": "2026-12-26T12:00:00Z", "pm25": "low"}},
    ],
)
def test_environment_rejects_malformed_answers(
    environment_response: dict[str, Any], change: dict[str, Any]
) -> None:
    with pytest.raises(InvalidResponseError):
        EnvironmentData.from_api(environment_response | change)


@pytest.mark.parametrize(
    "change",
    [
        {"provider": None},
        {"current": []},
        {"current": "none"},
        {"current": {"temperature": "warm"}},
        {"current": {"temperature": None, "humidity": True}},
        {"hourly": [{"temperature": 11.4}]},
    ],
)
def test_weather_rejects_malformed_answers(
    weather_response: dict[str, Any], change: dict[str, Any]
) -> None:
    with pytest.raises(InvalidResponseError):
        WeatherData.from_api(weather_response | change)


def test_weather_with_partly_unknown_current_conditions(
    weather_response: dict[str, Any],
) -> None:
    weather_response["current"] |= {"pressure": None, "windGusts": None}

    current = WeatherData.from_api(weather_response).current

    assert current is not None
    assert (current.temperature, current.pressure, current.wind_gusts) == (
        11.3,
        None,
        None,
    )


@pytest.mark.parametrize(
    "current",
    [
        None,
        {},
        {
            "temperature": None,
            "humidity": None,
            "pressure": None,
            "windSpeed": None,
            "windGusts": None,
            "description": "unknown",
        },
    ],
)
def test_weather_without_current_conditions(
    weather_response: dict[str, Any], current: dict[str, Any] | None
) -> None:
    """The forecast hours are kept when nothing is known about the present."""
    weather_response["current"] = current

    data = WeatherData.from_api(weather_response)

    assert data.current is None
    assert data.hourly[0].temperature is not None


def test_weather_without_a_current_member(weather_response: dict[str, Any]) -> None:
    del weather_response["current"]

    assert WeatherData.from_api(weather_response).current is None


def test_answer_must_be_an_object() -> None:
    with pytest.raises(InvalidResponseError):
        EnvironmentData.from_api([])


# --- Optional members, for the weather entity ----------------------------------


def test_optional_weather_members_of_the_recorded_answer(
    weather_response: dict[str, Any],
) -> None:
    data = WeatherData.from_api(weather_response)

    assert (data.timezone, data.utc_offset_seconds) == ("Europe/Athens", 7200)
    assert data.sunrise == datetime(2026, 12, 26, 5, 39, 26, tzinfo=UTC)
    assert data.sunset == datetime(2026, 12, 26, 15, 11, 53, tzinfo=UTC)
    assert data.current is not None
    assert (
        data.current.icon,
        data.current.condition_id,
        data.current.apparent_temperature,
        data.current.wind_bearing,
    ) == ("61", None, 9.2, 14.0)
    hour = data.hourly[0]
    assert (hour.icon, hour.dew_point, hour.visibility) == ("61", 7.7, 2740.0)
    (day,) = data.daily
    assert (day.date, day.temperature_min, day.temperature_max) == (
        date(2026, 12, 26),
        7.9,
        12.7,
    )
    assert (day.precipitation, day.precipitation_probability) == (6.2, 93.0)
    assert (day.wind_speed, day.wind_gusts, day.icon, day.polar) == (
        5.83,
        13.8,
        "61",
        None,
    )
    (sun,) = data.daylight
    assert (sun.date, sun.sunrise, sun.sunset, sun.polar) == (
        date(2026, 12, 26),
        data.sunrise,
        data.sunset,
        None,
    )


def test_optional_environment_members_of_the_recorded_answer(
    environment_response: dict[str, Any],
) -> None:
    data = EnvironmentData.from_api(environment_response)

    assert (data.timezone, data.utc_offset_seconds) == ("Europe/Athens", 7200)
    assert data.current is not None
    assert data.current.uv_index == 0.35
    (day,) = data.uv_days
    assert (day.date, day.uv_index_max) == (date(2026, 12, 26), 0.75)


MALFORMED: tuple[Any, ...] = (
    None,
    "",
    "text",
    "12.5",
    True,
    False,
    [],
    [12.5],
    {},
    {"value": 12.5},
    float("nan"),
    float("inf"),
    float("-inf"),
    # Too large for a float.
    10**400,
    -(10**400),
)


@pytest.mark.parametrize("value", MALFORMED)
def test_malformed_optional_weather_values_are_unknown(
    weather_response: dict[str, Any], value: Any
) -> None:
    for reading in (weather_response["current"], *weather_response["hourly"]):
        for member in ("feelsLike", "windDirection", "dewPoint", "visibility"):
            reading[member] = value
    for member in ("sunrise", "sunset"):
        weather_response["current"][member] = value
    for member in (
        "minTemperature",
        "maxTemperature",
        "precipitationSum",
        "precipitationProbability",
        "windSpeedMax",
        "windGustsMax",
        "polar",
    ):
        weather_response["daily"][0][member] = value
    for member in ("sunrise", "sunset", "polar"):
        weather_response["daylight"][0][member] = value

    data = WeatherData.from_api(weather_response)

    assert data.current is not None
    for reading in (data.current, *data.hourly):
        assert (
            reading.apparent_temperature,
            reading.wind_bearing,
            reading.dew_point,
            reading.visibility,
        ) == (None, None, None, None)
    assert (data.sunrise, data.sunset) == (None, None)
    (day,) = data.daily
    assert (
        day.temperature_min,
        day.temperature_max,
        day.precipitation,
        day.precipitation_probability,
        day.wind_speed,
        day.wind_gusts,
        day.polar,
    ) == (None,) * 7
    (sun,) = data.daylight
    assert (sun.sunrise, sun.sunset, sun.polar) == (None, None, None)
    # What the rules read is as it was.
    assert data.current.temperature == 11.3
    assert data.hourly[0].precipitation_amount == 1.5


@pytest.mark.parametrize(
    "value", [*MALFORMED, 61, 61.0, "2026-12-26", ["Europe/Athens"], 7200.5]
)
def test_malformed_codes_dates_and_zones_are_unknown(
    weather_response: dict[str, Any], value: Any
) -> None:
    if not isinstance(value, str) or not value:
        weather_response["timezone"] = value
        weather_response["current"]["icon"] = value
    if not isinstance(value, int) or isinstance(value, bool):
        weather_response["utcOffsetSeconds"] = value
        weather_response["current"]["conditionId"] = value
    if value != "2026-12-26":
        weather_response["daily"][0]["date"] = value
        weather_response["daylight"][0]["date"] = value

    data = WeatherData.from_api(weather_response)

    assert data.current is not None
    if not isinstance(value, str) or not value:
        assert (data.timezone, data.current.icon) == (None, None)
    if not isinstance(value, int) or isinstance(value, bool):
        assert (data.utc_offset_seconds, data.current.condition_id) == (None, None)
    if value != "2026-12-26":
        # A day that does not say which day it is, is no forecast.
        assert (data.daily, data.daylight) == ((), ())


@pytest.mark.parametrize(
    "moment",
    [
        "2026-12-26",
        "2026-12-26T05:39:26",
        "2026-13-01T00:00:00Z",
        "2026-12-26T25:00:00Z",
        "05:39",
        1798263566,
        "1798263566",
    ],
)
def test_sun_times_that_are_no_instants_are_unknown(
    weather_response: dict[str, Any], moment: Any
) -> None:
    weather_response["current"]["sunrise"] = moment
    weather_response["daylight"][0]["sunset"] = moment

    data = WeatherData.from_api(weather_response)

    assert data.sunrise is None
    assert data.sunset is not None
    assert data.daylight[0].sunset is None
    assert data.daylight[0].sunrise is not None


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        ("2026-02-28", date(2026, 2, 28)),
        ("2028-02-29", date(2028, 2, 29)),
        ("2026-02-29", None),
        ("2026-12-32", None),
        ("26/12/2026", None),
        ("2026-12-26T00:00:00Z", None),
    ],
)
def test_dates_of_daily_entries(
    weather_response: dict[str, Any], day: str, expected: date | None
) -> None:
    weather_response["daily"][0]["date"] = day

    data = WeatherData.from_api(weather_response)

    assert [entry.date for entry in data.daily] == (
        [] if expected is None else [expected]
    )


@pytest.mark.parametrize(
    "entries", [None, "none", 7, {}, {"0": {"date": "2026-12-26"}}, [None, 7, "x", []]]
)
def test_optional_lists_that_are_no_lists_are_empty(
    weather_response: dict[str, Any],
    environment_response: dict[str, Any],
    entries: Any,
) -> None:
    weather_response["daily"] = weather_response["daylight"] = entries
    environment_response["daily"] = entries

    weather = WeatherData.from_api(weather_response)
    environment = EnvironmentData.from_api(environment_response)

    assert (weather.daily, weather.daylight, environment.uv_days) == ((), (), ())
    assert len(weather.hourly) == 3
    assert len(environment.hourly) == 3


def test_good_entries_are_kept_among_malformed_ones(
    weather_response: dict[str, Any], environment_response: dict[str, Any]
) -> None:
    day = weather_response["daily"][0]
    weather_response["daily"] = [None, {"date": 5}, day, "x", {**day, "date": "?"}]
    sun = weather_response["daylight"][0]
    weather_response["daylight"] = [[], sun, {"sunrise": sun["sunrise"]}]
    uv = environment_response["daily"][0]
    environment_response["daily"] = [
        {"date": "2026-12-25"},
        {"date": "2026-12-27", "uvIndexMax": "high"},
        {"uvIndexMax": 4.0},
        uv,
        {"date": "2026-12-28", "uvIndexMax": 0},
    ]

    weather = WeatherData.from_api(weather_response)
    environment = EnvironmentData.from_api(environment_response)

    assert [entry.date for entry in weather.daily] == [date(2026, 12, 26)]
    assert [entry.date for entry in weather.daylight] == [date(2026, 12, 26)]
    # Zero is a value: a day without any UV to speak of.
    assert [(entry.date.day, entry.uv_index_max) for entry in environment.uv_days] == [
        (26, 0.75),
        (28, 0.0),
    ]


@pytest.mark.parametrize(
    ("member", "value", "expected"),
    [
        ("feelsLike", 0, 0.0),
        ("feelsLike", -120, -120.0),
        ("feelsLike", -120.1, None),
        ("feelsLike", 80.1, None),
        ("windDirection", 0, 0.0),
        ("windDirection", 360, 360.0),
        ("windDirection", 360.5, None),
        ("windDirection", -1, None),
        ("dewPoint", 0, 0.0),
        ("dewPoint", 61, None),
        ("visibility", 0, 0.0),
        ("visibility", -1, None),
        ("visibility", 24140.0, 24140.0),
    ],
)
def test_bounds_of_optional_weather_values(
    weather_response: dict[str, Any], member: str, value: float, expected: float | None
) -> None:
    weather_response["hourly"][0][member] = value

    hour = WeatherData.from_api(weather_response).hourly[0]

    assert {
        "feelsLike": hour.apparent_temperature,
        "windDirection": hour.wind_bearing,
        "dewPoint": hour.dew_point,
        "visibility": hour.visibility,
    }[member] == expected


@pytest.mark.parametrize("value", MALFORMED)
def test_malformed_uv_index_is_unknown_and_the_air_quality_stays(
    environment_response: dict[str, Any], value: Any
) -> None:
    environment_response["current"]["uvIndex"] = value
    if not isinstance(value, str) or not value:
        environment_response["timezone"] = value
    else:
        environment_response["timezone"] = None
    if not isinstance(value, int) or isinstance(value, bool):
        environment_response["utcOffsetSeconds"] = value

    data = EnvironmentData.from_api(environment_response)

    assert data.current is not None
    assert data.current.uv_index is None
    assert data.current.pm25 == 4.3
    assert data.timezone is None


def test_a_member_the_rules_read_is_still_checked_strictly(
    weather_response: dict[str, Any],
) -> None:
    """Being lenient with the new members changes nothing for the old ones."""
    weather_response["hourly"][1]["temperature"] = "12.5"

    with pytest.raises(InvalidResponseError, match=r"hourly\[1\].temperature"):
        WeatherData.from_api(weather_response)
