"""Tests for judging SkyLuma's outdoor data."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from custom_components.skyluma.context import (
    FreshnessPolicy,
    Reason,
    Source,
    Status,
)
from custom_components.skyluma.context.outdoor import (
    evaluate_air_quality,
    evaluate_weather,
)
from custom_components.skyluma.models import EnvironmentData, WeatherData

# The recorded answers hold the forecast hours 12:00, 13:00 and 14:00 UTC.
RECEIVED = datetime(2026, 12, 26, 12, 18, 41, tzinfo=UTC)
POLICY = FreshnessPolicy()


def air_quality(
    response: dict[str, Any],
    *,
    now: datetime,
    received_at: datetime | None = RECEIVED,
    fetched_at: datetime = RECEIVED,
):
    response["fetchedAt"] = fetched_at.isoformat()
    return evaluate_air_quality(
        EnvironmentData.from_api(response), received_at, now=now, policy=POLICY
    )


def weather(
    response: dict[str, Any], *, now: datetime, received_at: datetime = RECEIVED
):
    return evaluate_weather(
        WeatherData.from_api(response), received_at, now=now, policy=POLICY
    )


def test_air_quality_of_the_present_hour(environment_response: dict[str, Any]) -> None:
    pm25, pm10 = air_quality(environment_response, now=RECEIVED)

    assert pm25.status is Status.FRESH
    assert (pm25.value, pm25.unit) == (4.3, "μg/m³")
    assert (pm10.value, pm10.unit) == (6.2, "μg/m³")
    assert pm25.source is Source.AIR_QUALITY_FORECAST
    assert pm25.measured_at == datetime(2026, 12, 26, 12, 0, tzinfo=UTC)
    assert pm25.retrieved_at == RECEIVED
    # Another forecast hour applies from 13:00.
    assert pm25.valid_until == datetime(2026, 12, 26, 13, 0, tzinfo=UTC)


def test_air_quality_follows_the_clock_into_the_next_forecast_hour(
    environment_response: dict[str, Any],
) -> None:
    """An answer received at 12:18 gives the 13:00 value at 13:05."""
    pm25, _ = air_quality(
        environment_response, now=datetime(2026, 12, 26, 13, 5, tzinfo=UTC)
    )

    assert pm25.status is Status.FRESH
    assert pm25.value == 4.5
    assert pm25.measured_at == datetime(2026, 12, 26, 13, 0, tzinfo=UTC)
    assert pm25.valid_until == datetime(2026, 12, 26, 14, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("age", "status"),
    [
        (timedelta(0), Status.FRESH),
        (timedelta(hours=1, minutes=59, seconds=59), Status.FRESH),
        (timedelta(hours=2), Status.FRESH),
        (timedelta(hours=2, microseconds=1), Status.STALE),
        (timedelta(hours=2, minutes=1), Status.STALE),
    ],
)
def test_two_hour_boundary(
    environment_response: dict[str, Any], age: timedelta, status: Status
) -> None:
    # 14:40 lies inside a forecast hour of the recorded answer.
    now = datetime(2026, 12, 26, 14, 40, tzinfo=UTC)

    pm25, pm10 = air_quality(
        environment_response, now=now, received_at=now - age, fetched_at=now - age
    )

    assert pm25.status is status
    assert pm10.status is status
    if status is Status.STALE:
        assert pm25.reason is Reason.TOO_OLD
        assert pm25.value is None


def test_air_quality_expires_before_its_forecast_hour_ends(
    environment_response: dict[str, Any],
) -> None:
    now = datetime(2026, 12, 26, 14, 10, tzinfo=UTC)

    pm25, _ = air_quality(
        environment_response,
        now=now,
        received_at=now - timedelta(hours=1, minutes=50),
        fetched_at=now - timedelta(hours=1, minutes=50),
    )

    assert pm25.status is Status.FRESH
    assert pm25.valid_until == now + timedelta(minutes=10)


def test_answer_from_an_old_server_cache_counts_from_when_skyluma_fetched_it(
    environment_response: dict[str, Any],
) -> None:
    now = datetime(2026, 12, 26, 14, 30, tzinfo=UTC)

    pm25, _ = air_quality(
        environment_response,
        now=now,
        received_at=now,
        fetched_at=now - timedelta(hours=2, seconds=1),
    )

    assert (pm25.status, pm25.reason) == (Status.STALE, Reason.TOO_OLD)
    assert pm25.retrieved_at == now - timedelta(hours=2, seconds=1)


def test_server_clock_ahead_does_not_extend_the_answer(
    environment_response: dict[str, Any],
) -> None:
    now = datetime(2026, 12, 26, 14, 30, tzinfo=UTC)

    pm25, _ = air_quality(
        environment_response,
        now=now,
        received_at=now - timedelta(hours=2, seconds=1),
        fetched_at=now + timedelta(hours=1),
    )

    assert pm25.status is Status.STALE


def test_air_quality_received_in_the_future_is_invalid(
    environment_response: dict[str, Any],
) -> None:
    """The local clock jumped back after the answer arrived."""
    pm25, pm10 = air_quality(
        environment_response,
        now=RECEIVED,
        received_at=RECEIVED + timedelta(minutes=5),
        fetched_at=RECEIVED + timedelta(minutes=5),
    )

    assert (pm25.status, pm25.reason) == (Status.INVALID, Reason.FUTURE_TIMESTAMP)
    assert pm10.status is Status.INVALID


def test_no_air_quality_answer() -> None:
    pm25, pm10 = evaluate_air_quality(None, None, now=RECEIVED, policy=POLICY)

    assert (pm25.status, pm25.reason) == (Status.MISSING, Reason.NO_DATA)
    assert (pm10.status, pm10.reason) == (Status.MISSING, Reason.NO_DATA)


def test_forecast_that_does_not_cover_the_present(
    environment_response: dict[str, Any],
) -> None:
    """The recorded answer ends at 15:00; at 15:10 it has nothing for the present."""
    now = datetime(2026, 12, 26, 15, 10, tzinfo=UTC)

    pm25, _ = air_quality(
        environment_response,
        now=now,
        received_at=now - timedelta(minutes=30),
        fetched_at=now - timedelta(minutes=30),
    )

    assert (pm25.status, pm25.reason) == (Status.MISSING, Reason.PERIOD_NOT_COVERED)


def test_current_block_is_used_when_no_hourly_entry_covers_the_present(
    environment_response: dict[str, Any],
) -> None:
    environment_response["hourly"] = []

    pm25, _ = air_quality(environment_response, now=RECEIVED)

    assert (pm25.status, pm25.value) == (Status.FRESH, 4.3)


def test_value_skyluma_does_not_know(environment_response: dict[str, Any]) -> None:
    environment_response["hourly"][0]["pm25"] = None

    pm25, pm10 = air_quality(environment_response, now=RECEIVED)

    assert (pm25.status, pm25.reason) == (Status.MISSING, Reason.VALUE_NOT_REPORTED)
    assert pm25.value is None
    assert pm10.status is Status.FRESH


def test_air_quality_reported_as_unavailable(
    environment_response: dict[str, Any],
) -> None:
    environment_response["availability"]["airQuality"]["status"] = "unavailable"

    pm25, _ = air_quality(environment_response, now=RECEIVED)

    assert (pm25.status, pm25.reason) == (Status.MISSING, Reason.VALUE_NOT_REPORTED)


def test_implausible_air_quality_value(environment_response: dict[str, Any]) -> None:
    environment_response["hourly"][0]["pm25"] = -3.0

    pm25, _ = air_quality(environment_response, now=RECEIVED)

    assert (pm25.status, pm25.reason) == (Status.INVALID, Reason.OUT_OF_RANGE)
    assert pm25.value is None


def test_recent_weather_uses_current_conditions(
    weather_response: dict[str, Any],
) -> None:
    (
        temperature,
        humidity,
        pressure,
        wind_speed,
        wind_gusts,
        precipitation_probability,
        precipitation_amount,
    ) = weather(weather_response, now=RECEIVED + timedelta(minutes=5))

    assert temperature.source is Source.WEATHER_CURRENT
    assert (temperature.value, temperature.unit) == (11.3, "°C")
    assert (humidity.value, humidity.unit) == (80.0, "%")
    assert (pressure.value, pressure.unit) == (1016.3, "hPa")
    assert (wind_speed.value, wind_speed.unit) == (2.98, "m/s")
    assert wind_gusts.value == 7.8
    assert temperature.measured_at == RECEIVED
    assert temperature.valid_until == RECEIVED + timedelta(hours=1)
    # Precipitation is only forecast per hour.
    assert precipitation_probability.source is Source.WEATHER_FORECAST
    assert (precipitation_probability.value, precipitation_probability.unit) == (
        93.0,
        "%",
    )
    assert (precipitation_amount.value, precipitation_amount.unit) == (1.5, "mm")
    assert precipitation_amount.valid_until == datetime(2026, 12, 26, 13, 0, tzinfo=UTC)


def test_weather_without_current_conditions_uses_the_forecast_hour(
    weather_response: dict[str, Any],
) -> None:
    weather_response["current"] = None

    temperature, humidity, *_ = weather(
        weather_response, now=RECEIVED + timedelta(minutes=5)
    )

    assert temperature.status is Status.FRESH
    assert temperature.source is Source.WEATHER_FORECAST
    assert temperature.value == weather_response["hourly"][0]["temperature"]
    assert temperature.measured_at == datetime(2026, 12, 26, 12, 0, tzinfo=UTC)
    assert temperature.valid_until == datetime(2026, 12, 26, 13, 0, tzinfo=UTC)
    assert humidity.source is Source.WEATHER_FORECAST


def test_weather_without_current_conditions_or_a_covering_hour(
    weather_response: dict[str, Any],
) -> None:
    weather_response["current"] = None
    weather_response["hourly"] = []

    temperature, *_ = weather(weather_response, now=RECEIVED + timedelta(minutes=5))

    assert (temperature.status, temperature.reason) == (
        Status.MISSING,
        Reason.PERIOD_NOT_COVERED,
    )


def test_air_quality_without_current_keeps_the_forecast_hours(
    environment_response: dict[str, Any],
) -> None:
    environment_response["current"] = {"time": None, "pm25": None, "pm10": None}

    pm25, pm10 = air_quality(environment_response, now=RECEIVED)

    assert (pm25.status, pm25.value, pm10.value) == (Status.FRESH, 4.3, 6.2)


@pytest.mark.parametrize(
    ("age", "source", "value"),
    [
        (timedelta(hours=1), Source.WEATHER_CURRENT, 11.3),
        (timedelta(hours=1, microseconds=1), Source.WEATHER_FORECAST, 10.9),
    ],
)
def test_weather_switches_to_the_forecast_hour_after_one_hour(
    weather_response: dict[str, Any], age: timedelta, source: Source, value: float
) -> None:
    temperature, *_ = weather(weather_response, now=RECEIVED + age)

    assert temperature.status is Status.FRESH
    assert (temperature.source, temperature.value) == (source, value)


def test_weather_is_not_bound_to_the_air_quality_limit(
    weather_response: dict[str, Any],
) -> None:
    """Two and a half hours after the answer, the 14:00 forecast hour still applies."""
    temperature, *_ = weather(
        weather_response, now=RECEIVED + timedelta(hours=2, minutes=30)
    )

    assert temperature.status is Status.FRESH
    assert temperature.source is Source.WEATHER_FORECAST
    assert temperature.measured_at == datetime(2026, 12, 26, 14, 0, tzinfo=UTC)
    assert temperature.valid_until == datetime(2026, 12, 26, 15, 0, tzinfo=UTC)


def test_weather_forecast_beyond_its_hours_is_missing(
    weather_response: dict[str, Any],
) -> None:
    measurements = weather(weather_response, now=RECEIVED + timedelta(hours=3))

    assert {(m.status, m.reason) for m in measurements} == {
        (Status.MISSING, Reason.PERIOD_NOT_COVERED)
    }


@pytest.mark.parametrize(
    ("age", "status"),
    [
        (timedelta(hours=6), Status.MISSING),  # usable, but its hours have passed
        (timedelta(hours=6, microseconds=1), Status.STALE),
    ],
)
def test_weather_forecast_is_stale_after_six_hours(
    weather_response: dict[str, Any], age: timedelta, status: Status
) -> None:
    measurements = weather(weather_response, now=RECEIVED + age)

    assert {m.status for m in measurements} == {status}


def test_no_weather_answer() -> None:
    measurements = evaluate_weather(None, None, now=RECEIVED, policy=POLICY)

    assert len(measurements) == 7
    assert {(m.status, m.reason) for m in measurements} == {
        (Status.MISSING, Reason.NO_DATA)
    }


def test_weather_received_in_the_future_is_invalid(
    weather_response: dict[str, Any],
) -> None:
    measurements = weather(
        weather_response, now=RECEIVED, received_at=RECEIVED + timedelta(minutes=2)
    )

    assert {(m.status, m.reason) for m in measurements} == {
        (Status.INVALID, Reason.FUTURE_TIMESTAMP)
    }


def test_weather_value_skyluma_does_not_know(weather_response: dict[str, Any]) -> None:
    weather_response["current"]["windGusts"] = None
    weather_response["current"]["pressure"] = 2000.0

    temperature, _, pressure, _, wind_gusts, *_ = weather(
        weather_response, now=RECEIVED
    )

    assert temperature.status is Status.FRESH
    assert (wind_gusts.status, wind_gusts.reason) == (
        Status.MISSING,
        Reason.VALUE_NOT_REPORTED,
    )
    assert (pressure.status, pressure.reason) == (Status.INVALID, Reason.OUT_OF_RANGE)
