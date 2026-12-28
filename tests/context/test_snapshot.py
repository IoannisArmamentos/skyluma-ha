"""Tests for building the context snapshot."""

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from custom_components.skyluma.context import (
    FreshnessPolicy,
    OutdoorData,
    Quantity,
    Reason,
    SensorReading,
    Status,
    build_snapshot,
)
from custom_components.skyluma.models import EnvironmentData, WeatherData

NOW = datetime(2026, 12, 26, 12, 30, tzinfo=UTC)
RECEIVED = datetime(2026, 12, 26, 12, 18, 41, tzinfo=UTC)


def sensor(state: str, unit: str, minutes_ago: float) -> SensorReading:
    reported_at = NOW - timedelta(minutes=minutes_ago)
    return SensorReading(
        state=state, unit=unit, reported_at=reported_at, changed_at=reported_at
    )


@pytest.fixture
def outdoor(
    environment_response: dict[str, Any], weather_response: dict[str, Any]
) -> OutdoorData:
    return OutdoorData(
        environment=EnvironmentData.from_api(environment_response),
        environment_received_at=RECEIVED,
        weather=WeatherData.from_api(weather_response),
        weather_received_at=RECEIVED,
    )


def test_snapshot_combines_indoor_and_outdoor(outdoor: OutdoorData) -> None:
    snapshot = build_snapshot(
        now=NOW,
        indoor={
            Quantity.PM25: sensor("40", "μg/m³", 2),
            Quantity.TEMPERATURE: sensor("21.5", "°C", 4),
            Quantity.HUMIDITY: sensor("48", "%", 4),
            Quantity.PRESSURE: sensor("1009", "hPa", 114),
        },
        outdoor=outdoor,
    )

    assert snapshot.created_at == NOW
    assert snapshot.indoor.pm25.value == 40.0
    assert snapshot.indoor.temperature.value == 21.5
    assert snapshot.indoor.humidity.value == 48.0
    assert snapshot.indoor.pressure.value == 1009.0
    assert snapshot.outdoor.pm25.value == 4.3
    assert snapshot.outdoor.temperature.value == 11.3
    assert snapshot.outdoor.precipitation_probability.value == 93.0
    assert len(snapshot.measurements()) == 13
    assert all(m.status is Status.FRESH for m in snapshot.measurements())
    # The pressure sensor's reading is the first thing to expire.
    assert snapshot.next_change_at == NOW + timedelta(minutes=6)


def test_each_measurement_is_judged_on_its_own(outdoor: OutdoorData) -> None:
    snapshot = build_snapshot(
        now=NOW,
        indoor={
            Quantity.PM25: sensor("40", "μg/m³", 130),
            Quantity.TEMPERATURE: sensor("unavailable", "°C", 1),
            Quantity.HUMIDITY: None,
        },
        outdoor=OutdoorData(
            weather=outdoor.weather, weather_received_at=outdoor.weather_received_at
        ),
    )

    indoor = snapshot.indoor
    assert (indoor.pm25.status, indoor.pm25.reason) == (Status.STALE, Reason.TOO_OLD)
    assert (indoor.temperature.status, indoor.temperature.reason) == (
        Status.MISSING,
        Reason.UNAVAILABLE,
    )
    assert (indoor.humidity.status, indoor.humidity.reason) == (
        Status.MISSING,
        Reason.ENTITY_NOT_FOUND,
    )
    assert (indoor.pressure.status, indoor.pressure.reason) == (
        Status.MISSING,
        Reason.NOT_CONFIGURED,
    )
    assert (snapshot.outdoor.pm25.status, snapshot.outdoor.pm25.reason) == (
        Status.MISSING,
        Reason.NO_DATA,
    )
    assert snapshot.outdoor.temperature.status is Status.FRESH


def test_next_change_is_the_earliest_expiry(outdoor: OutdoorData) -> None:
    """Without sensors, the next change is the forecast hour that starts at 13:00."""
    snapshot = build_snapshot(now=NOW, indoor={}, outdoor=outdoor)

    assert snapshot.next_change_at == datetime(2026, 12, 26, 13, 0, tzinfo=UTC)


def test_nothing_to_wait_for_when_nothing_is_fresh() -> None:
    snapshot = build_snapshot(now=NOW, indoor={}, outdoor=OutdoorData())

    assert snapshot.next_change_at is None
    assert not any(m.is_fresh for m in snapshot.measurements())


def test_snapshot_is_deterministic_and_immutable(outdoor: OutdoorData) -> None:
    indoor = {Quantity.PM25: sensor("40", "μg/m³", 2)}

    first = build_snapshot(now=NOW, indoor=indoor, outdoor=outdoor)
    second = build_snapshot(now=NOW, indoor=indoor, outdoor=outdoor)

    assert first == second
    with pytest.raises(FrozenInstanceError):
        first.created_at = NOW  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        first.indoor.pm25.value = 1.0  # type: ignore[misc]


def test_policy_can_be_replaced(outdoor: OutdoorData) -> None:
    strict = FreshnessPolicy(indoor_max_age=timedelta(minutes=1))

    snapshot = build_snapshot(
        now=NOW,
        indoor={Quantity.PM25: sensor("40", "μg/m³", 2)},
        outdoor=outdoor,
        policy=strict,
    )

    assert snapshot.indoor.pm25.status is Status.STALE


def test_clock_must_have_an_offset(outdoor: OutdoorData) -> None:
    with pytest.raises(ValueError, match="no UTC offset"):
        build_snapshot(now=datetime(2026, 12, 26, 12, 30), indoor={}, outdoor=outdoor)
