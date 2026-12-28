"""Tests for judging local sensor readings."""

from datetime import UTC, datetime, timedelta, timezone

import pytest

from custom_components.skyluma.context import (
    FreshnessPolicy,
    Measurement,
    Quantity,
    Reason,
    SensorProblem,
    SensorReading,
    Source,
    Status,
    evaluate_indoor,
    remember_temperature,
)
from custom_components.skyluma.context.indoor import supported_units

NOW = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)
POLICY = FreshnessPolicy()


def reading(
    state: str = "40",
    unit: str | None = "μg/m³",
    *,
    reported_ago: timedelta = timedelta(minutes=1),
    changed_ago: timedelta | None = None,
) -> SensorReading:
    """Return a sensor state that was reported, and last changed, a while ago."""
    return SensorReading(
        state=state,
        unit=unit,
        reported_at=NOW - reported_ago,
        changed_at=NOW - (reported_ago if changed_ago is None else changed_ago),
    )


def evaluate(
    value: SensorReading | None,
    quantity: Quantity = Quantity.PM25,
    *,
    configured: bool = True,
    now: datetime = NOW,
):
    return evaluate_indoor(
        quantity, value, configured=configured, now=now, policy=POLICY
    )


def test_fresh_reading() -> None:
    result = evaluate(reading("40", reported_ago=timedelta(minutes=5)))

    assert result.status is Status.FRESH
    assert result.is_fresh
    assert result.reason is None
    assert result.value == 40.0
    assert result.unit == "μg/m³"
    assert result.source is Source.SENSOR
    assert result.measured_at == NOW - timedelta(minutes=5)
    assert result.valid_until == NOW + timedelta(minutes=115)


@pytest.mark.parametrize(
    ("reported_ago", "status"),
    [
        (timedelta(0), Status.FRESH),
        (timedelta(minutes=61), Status.FRESH),
        (timedelta(hours=1, minutes=59, seconds=59), Status.FRESH),
        (timedelta(hours=2), Status.FRESH),
        (timedelta(hours=2, microseconds=1), Status.STALE),
        (timedelta(minutes=121), Status.STALE),
        (timedelta(days=3), Status.STALE),
    ],
)
@pytest.mark.parametrize(
    ("quantity", "unit"),
    [(Quantity.PM25, "μg/m³"), (Quantity.TEMPERATURE, "°C"), (Quantity.HUMIDITY, "%")],
)
def test_two_hour_boundary(
    quantity: Quantity, unit: str, reported_ago: timedelta, status: Status
) -> None:
    result = evaluate(reading(unit=unit, reported_ago=reported_ago), quantity)

    assert result.status is status


def test_stale_reading_keeps_its_last_value() -> None:
    result = evaluate(reading("40", reported_ago=timedelta(minutes=130)))

    assert result.status is Status.STALE
    assert result.reason is Reason.TOO_OLD
    assert result.value == 40.0
    assert result.valid_until is None
    assert not result.is_fresh


def test_unchanged_value_is_fresh_while_the_sensor_keeps_reporting_it() -> None:
    """A value that last changed hours ago is current if it was just reported."""
    result = evaluate(
        reading(reported_ago=timedelta(minutes=2), changed_ago=timedelta(hours=5))
    )

    assert result.status is Status.FRESH
    assert result.measured_at == NOW - timedelta(minutes=2)
    assert result.changed_at == NOW - timedelta(hours=5)


def test_value_that_changed_long_ago_and_was_not_reported_since_is_stale() -> None:
    result = evaluate(
        reading(reported_ago=timedelta(hours=5), changed_ago=timedelta(hours=5))
    )

    assert result.status is Status.STALE


def test_not_configured() -> None:
    result = evaluate(None, configured=False)

    assert (result.status, result.reason) == (Status.MISSING, Reason.NOT_CONFIGURED)
    assert result.value is None
    assert result.measured_at is None


def test_entity_without_state() -> None:
    result = evaluate(None)

    assert (result.status, result.reason) == (Status.MISSING, Reason.ENTITY_NOT_FOUND)


@pytest.mark.parametrize(
    ("problem", "reason"),
    [
        (SensorProblem.REMOVED, Reason.ENTITY_REMOVED),
        (SensorProblem.DISABLED, Reason.ENTITY_DISABLED),
        (SensorProblem.REPLACED, Reason.ENTITY_REPLACED),
    ],
)
def test_sensor_that_is_not_read_says_why(
    problem: SensorProblem, reason: Reason
) -> None:
    result = evaluate_indoor(
        Quantity.PM25, problem, configured=True, now=NOW, policy=POLICY
    )

    assert (result.status, result.reason) == (Status.MISSING, reason)
    assert result.value is None
    assert result.valid_until is None


@pytest.mark.parametrize(
    ("state", "reason"),
    [("unavailable", Reason.UNAVAILABLE), ("unknown", Reason.UNKNOWN)],
)
def test_unavailable_and_unknown_are_missing(state: str, reason: Reason) -> None:
    result = evaluate(reading(state))

    assert (result.status, result.reason) == (Status.MISSING, reason)
    assert result.value is None
    assert result.measured_at == NOW - timedelta(minutes=1)


@pytest.mark.parametrize("state", ["", "high", "12,5", "nan", "inf", "-inf", "None"])
def test_malformed_value_is_invalid(state: str) -> None:
    result = evaluate(reading(state))

    assert (result.status, result.reason) == (Status.INVALID, Reason.NOT_NUMERIC)
    assert result.value is None


@pytest.mark.parametrize(
    ("quantity", "unit"),
    [
        (Quantity.PM25, None),
        (Quantity.PM25, ""),
        (Quantity.PM25, "ppm"),
        (Quantity.PM25, "ug/m3"),
        (Quantity.TEMPERATURE, "%"),
        (Quantity.HUMIDITY, "g/m³"),
        (Quantity.PRESSURE, "°C"),
    ],
)
def test_unsupported_unit_is_invalid(quantity: Quantity, unit: str | None) -> None:
    result = evaluate(reading("20", unit), quantity)

    assert (result.status, result.reason) == (Status.INVALID, Reason.UNSUPPORTED_UNIT)


@pytest.mark.parametrize(
    ("quantity", "state", "unit", "expected"),
    [
        (Quantity.PM25, "40", "μg/m³", 40.0),
        (Quantity.PM25, "40", "µg/m³", 40.0),
        (Quantity.PM25, "0.04", "mg/m³", 40.0),
        (Quantity.TEMPERATURE, "21.5", "°C", 21.5),
        (Quantity.TEMPERATURE, "68", "°F", 20.0),
        (Quantity.TEMPERATURE, "293.15", "K", 20.0),
        (Quantity.HUMIDITY, "55", "%", 55.0),
        (Quantity.PRESSURE, "1013.2", "hPa", 1013.2),
        (Quantity.PRESSURE, "1013.2", "mbar", 1013.2),
        (Quantity.PRESSURE, "101320", "Pa", 1013.2),
        (Quantity.PRESSURE, "101.32", "kPa", 1013.2),
        (Quantity.PRESSURE, "29.92", "inHg", 1013.2),
        (Quantity.PRESSURE, "760", "mmHg", 1013.25),
    ],
)
def test_units_are_converted(
    quantity: Quantity, state: str, unit: str, expected: float
) -> None:
    result = evaluate(reading(state, unit), quantity)

    assert result.status is Status.FRESH
    assert result.value == pytest.approx(expected, abs=0.05)
    assert result.unit == quantity.unit
    assert unit in supported_units(quantity)


@pytest.mark.parametrize(
    ("quantity", "state", "unit"),
    [
        (Quantity.PM25, "-1", "μg/m³"),
        (Quantity.PM25, "10001", "μg/m³"),
        (Quantity.TEMPERATURE, "-51", "°C"),
        (Quantity.TEMPERATURE, "200", "°F"),
        (Quantity.HUMIDITY, "-0.1", "%"),
        (Quantity.HUMIDITY, "100.1", "%"),
        (Quantity.PRESSURE, "0", "hPa"),
        (Quantity.PRESSURE, "101320", "hPa"),
    ],
)
def test_impossible_value_is_invalid(quantity: Quantity, state: str, unit: str) -> None:
    result = evaluate(reading(state, unit), quantity)

    assert (result.status, result.reason) == (Status.INVALID, Reason.OUT_OF_RANGE)
    assert result.value is None


@pytest.mark.parametrize(
    ("quantity", "state", "unit"),
    [
        (Quantity.PM25, "0", "μg/m³"),
        (Quantity.HUMIDITY, "0", "%"),
        (Quantity.HUMIDITY, "100", "%"),
        (Quantity.TEMPERATURE, "-50", "°C"),
    ],
)
def test_range_limits_are_valid(quantity: Quantity, state: str, unit: str) -> None:
    assert evaluate(reading(state, unit), quantity).status is Status.FRESH


@pytest.mark.parametrize(
    ("ahead", "status", "reason"),
    [
        (timedelta(seconds=30), Status.FRESH, None),
        (timedelta(minutes=1), Status.FRESH, None),
        (timedelta(minutes=1, seconds=1), Status.INVALID, Reason.FUTURE_TIMESTAMP),
        (timedelta(hours=3), Status.INVALID, Reason.FUTURE_TIMESTAMP),
    ],
)
def test_report_from_the_future(
    ahead: timedelta, status: Status, reason: Reason | None
) -> None:
    """A clock that is slightly ahead is tolerated; a far-off time is not trusted."""
    result = evaluate(reading(reported_ago=-ahead))

    assert (result.status, result.reason) == (status, reason)


def test_times_in_other_zones_are_compared_as_instants() -> None:
    athens = timezone(timedelta(hours=2))
    new_york = timezone(timedelta(hours=-5))
    reported_at = datetime(2026, 12, 26, 13, 50, tzinfo=athens)  # 11:50 UTC
    value = SensorReading(
        state="40", unit="μg/m³", reported_at=reported_at, changed_at=reported_at
    )

    result = evaluate(value, now=datetime(2026, 12, 26, 7, 0, tzinfo=new_york))

    assert result.status is Status.FRESH
    assert result.measured_at == datetime(2026, 12, 26, 11, 50, tzinfo=UTC)
    assert result.measured_at.tzinfo is UTC
    assert result.valid_until == datetime(2026, 12, 26, 13, 50, tzinfo=UTC)


def test_daylight_saving_change_does_not_shift_the_age() -> None:
    """In Athens, 02:50 UTC+3 is 130 minutes before 04:00 UTC+2 on the same night."""
    before = datetime(2026, 10, 25, 2, 50, tzinfo=timezone(timedelta(hours=3)))
    after = datetime(2026, 10, 25, 4, 0, tzinfo=timezone(timedelta(hours=2)))
    value = SensorReading(
        state="40", unit="μg/m³", reported_at=before, changed_at=before
    )

    assert evaluate(value, now=after).status is Status.STALE
    assert evaluate(value, now=before + timedelta(hours=2)).status is Status.FRESH


def test_times_without_offset_are_rejected() -> None:
    naive = datetime(2026, 12, 26, 12, 0)
    value = SensorReading(state="40", unit="μg/m³", reported_at=naive, changed_at=naive)

    with pytest.raises(ValueError, match="no UTC offset"):
        evaluate(value)
    with pytest.raises(ValueError, match="no UTC offset"):
        evaluate(reading(), now=naive)


# The last temperature of the room


def temperature(state: str, ago: float, unit: str = "°C") -> Measurement:
    given = reading(state, unit, reported_ago=timedelta(minutes=ago))
    return evaluate(given, Quantity.TEMPERATURE)


def remember(
    known: Measurement | None, latest: Measurement, *, later: float = 0
) -> Measurement | None:
    return remember_temperature(
        known, latest, now=NOW + timedelta(minutes=later), policy=POLICY
    )


@pytest.mark.parametrize("ago", [1, 15, 16, 120, 360])
def test_last_temperature_is_never_fresh(ago: float) -> None:
    last = remember(None, temperature("77", ago, "°F"))

    assert last is not None
    assert last.value == pytest.approx(25)
    assert last.status is Status.STALE
    assert not last.is_fresh
    assert last.valid_until == NOW + timedelta(minutes=360 - ago)


@pytest.mark.parametrize("state", ["unavailable", "unknown", "broken", "999"])
def test_last_temperature_outlives_a_sensor_without_a_value(state: str) -> None:
    last = remember(None, temperature("25", 10))
    gone = temperature(state, 0)

    assert remember(last, gone) == last
    assert remember(last, gone, later=350) == last
    assert remember(last, gone, later=350.1) is None


def test_last_temperature_is_replaced_by_the_next_and_forgotten() -> None:
    last = remember(remember(None, temperature("25", 10)), temperature("27", 1))
    assert last is not None
    assert last.value == 27

    assert remember(None, temperature("25", 360.1)) is None
    assert remember(None, temperature("unavailable", 0)) is None
