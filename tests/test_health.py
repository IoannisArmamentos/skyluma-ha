"""Tests for the summary of how SkyLuma is being reached."""

from datetime import UTC, datetime

import pytest

from custom_components.skyluma.context import (
    Measurement,
    OutdoorConditions,
    Quantity,
    Reason,
    Source,
    Status,
)
from custom_components.skyluma.health import (
    DataStatus,
    Endpoint,
    EndpointError,
    EndpointStatus,
    ServiceStatus,
    data_status,
    measurements,
    problems,
    service_status,
    unusable,
)

NOW = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)
OK = EndpointStatus(connected=True, last_success=NOW)
FAILED = EndpointStatus(
    connected=False,
    last_success=NOW,
    retry_at=NOW,
    error=EndpointError.CANNOT_CONNECT,
)
NEVER = EndpointStatus(connected=False, error=EndpointError.CANNOT_CONNECT)


def value(quantity: Quantity, status: Status = Status.FRESH) -> Measurement:
    weather = quantity not in (Quantity.PM25, Quantity.PM10)
    return Measurement(
        quantity=quantity,
        value=1.0 if status in (Status.FRESH, Status.STALE) else None,
        status=status,
        reason=None if status is Status.FRESH else Reason.NO_DATA,
        source=Source.WEATHER_CURRENT if weather else Source.AIR_QUALITY_FORECAST,
    )


def outdoor(**statuses: Status) -> OutdoorConditions:
    """Return outdoor conditions that are all current, except as given."""
    quantities = {
        "pm25": Quantity.PM25,
        "pm10": Quantity.PM10,
        "temperature": Quantity.TEMPERATURE,
        "humidity": Quantity.HUMIDITY,
        "pressure": Quantity.PRESSURE,
        "wind_speed": Quantity.WIND_SPEED,
        "wind_gusts": Quantity.WIND_SPEED,
        "precipitation_probability": Quantity.PRECIPITATION_PROBABILITY,
        "precipitation_amount": Quantity.PRECIPITATION_AMOUNT,
    }
    return OutdoorConditions(
        **{
            name: value(quantity, statuses.get(name, Status.FRESH))
            for name, quantity in quantities.items()
        }
    )


def both(weather: EndpointStatus, air_quality: EndpointStatus):
    return {Endpoint.WEATHER: weather, Endpoint.AIR_QUALITY: air_quality}


def test_cached_means_an_earlier_answer_after_a_failure() -> None:
    assert not OK.cached
    assert FAILED.cached
    # A failure with nothing received before has nothing to fall back on.
    assert not NEVER.cached
    assert not EndpointStatus().cached


def test_each_endpoint_has_its_own_values() -> None:
    conditions = outdoor()

    assert list(measurements(Endpoint.AIR_QUALITY, conditions)) == [
        "outdoor_pm25",
        "outdoor_pm10",
    ]
    assert list(measurements(Endpoint.WEATHER, conditions)) == [
        "outdoor_temperature",
        "outdoor_humidity",
        "outdoor_pressure",
        "wind_speed",
        "wind_gusts",
    ]


@pytest.mark.parametrize(
    ("statuses", "expected", "not_usable"),
    [
        ({}, DataStatus.FRESH, []),
        (
            {"wind_gusts": Status.MISSING},
            DataStatus.PARTIAL,
            ["wind_gusts"],
        ),
        (
            dict.fromkeys(
                ("temperature", "humidity", "pressure", "wind_speed", "wind_gusts"),
                Status.STALE,
            ),
            DataStatus.STALE,
            [
                "outdoor_temperature",
                "outdoor_humidity",
                "outdoor_pressure",
                "wind_speed",
                "wind_gusts",
            ],
        ),
        (
            {
                "temperature": Status.MISSING,
                "humidity": Status.INVALID,
                "pressure": Status.MISSING,
                "wind_speed": Status.MISSING,
                "wind_gusts": Status.MISSING,
            },
            DataStatus.MISSING,
            [
                "outdoor_temperature",
                "outdoor_humidity",
                "outdoor_pressure",
                "wind_speed",
                "wind_gusts",
            ],
        ),
    ],
)
def test_data_status_of_the_weather(
    statuses: dict[str, Status], expected: DataStatus, not_usable: list[str]
) -> None:
    values = measurements(Endpoint.WEATHER, outdoor(**statuses))

    assert data_status(values) is expected
    assert unusable(values) == not_usable


@pytest.mark.parametrize(
    ("weather", "air_quality", "statuses", "expected", "found"),
    [
        (OK, OK, {}, ServiceStatus.OPERATIONAL, []),
        # A value nobody decides on is no problem of the service.
        (OK, OK, {"wind_gusts": Status.MISSING}, ServiceStatus.OPERATIONAL, []),
        # A request failed; what was received before is still current.
        (FAILED, OK, {}, ServiceStatus.DEGRADED, ["weather_request_failed"]),
        (OK, FAILED, {}, ServiceStatus.DEGRADED, ["air_quality_request_failed"]),
        (
            FAILED,
            FAILED,
            {},
            ServiceStatus.DEGRADED,
            ["weather_request_failed", "air_quality_request_failed"],
        ),
        # An answer arrived, but it has no value for the present.
        (
            OK,
            OK,
            {"pm25": Status.MISSING},
            ServiceStatus.DEGRADED,
            ["air_quality_data_missing"],
        ),
        (
            OK,
            FAILED,
            {"pm25": Status.STALE},
            ServiceStatus.DEGRADED,
            ["air_quality_request_failed", "air_quality_data_stale"],
        ),
        (
            FAILED,
            FAILED,
            {"pm25": Status.STALE, "temperature": Status.STALE},
            ServiceStatus.NO_DATA,
            [
                "weather_request_failed",
                "weather_data_stale",
                "air_quality_request_failed",
                "air_quality_data_stale",
            ],
        ),
        (
            NEVER,
            NEVER,
            {"pm25": Status.MISSING, "temperature": Status.MISSING},
            ServiceStatus.NO_DATA,
            [
                "weather_request_failed",
                "weather_data_missing",
                "air_quality_request_failed",
                "air_quality_data_missing",
            ],
        ),
    ],
)
def test_service_status(
    weather: EndpointStatus,
    air_quality: EndpointStatus,
    statuses: dict[str, Status],
    expected: ServiceStatus,
    found: list[str],
) -> None:
    endpoints, conditions = both(weather, air_quality), outdoor(**statuses)

    assert service_status(endpoints, conditions) is expected
    assert problems(endpoints, conditions) == found


def test_status_never_collides_with_home_assistant_states() -> None:
    """An enum sensor cannot tell its own "unavailable" from Home Assistant's."""
    assert not {"unavailable", "unknown"} & {status.value for status in ServiceStatus}
