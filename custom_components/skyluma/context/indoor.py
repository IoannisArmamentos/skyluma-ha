"""Judging the reading of one local sensor."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum
import math

from .models import (
    FreshnessPolicy,
    Measurement,
    Quantity,
    Reason,
    Source,
    Status,
    as_utc,
)

STATE_UNAVAILABLE = "unavailable"
STATE_UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True, kw_only=True)
class SensorReading:
    """The state of a sensor entity as its platform reported it.

    `reported_at` is the last time the source wrote the state, changed or not.
    `changed_at` is the last time the state value changed.
    """

    state: str
    unit: str | None
    reported_at: datetime
    changed_at: datetime


class SensorProblem(StrEnum):
    """Why a selected sensor is not read at all."""

    # It was removed from Home Assistant.
    REMOVED = "removed"
    # It is disabled.
    DISABLED = "disabled"
    # It is gone and another entity has its entity ID. Whether that one is
    # meant is for the user to say, so it is not read.
    REPLACED = "replaced"


_PROBLEM_REASONS = {
    SensorProblem.REMOVED: Reason.ENTITY_REMOVED,
    SensorProblem.DISABLED: Reason.ENTITY_DISABLED,
    SensorProblem.REPLACED: Reason.ENTITY_REPLACED,
}


def _fahrenheit(value: float) -> float:
    return (value - 32.0) / 1.8


def _kelvin(value: float) -> float:
    return value - 273.15


def _scale(factor: float) -> Callable[[float], float]:
    return lambda value: value * factor


def _same(value: float) -> float:
    return value


# Unit symbols as Home Assistant spells them, each with its conversion to the
# quantity's own unit. "µ" (micro sign) and "μ" (Greek mu) are both in use.
_CONVERSIONS: dict[Quantity, dict[str, Callable[[float], float]]] = {
    Quantity.PM25: {
        "μg/m³": _same,
        "µg/m³": _same,
        "mg/m³": _scale(1000.0),
    },
    Quantity.TEMPERATURE: {
        "°C": _same,
        "°F": _fahrenheit,
        "K": _kelvin,
    },
    Quantity.HUMIDITY: {
        "%": _same,
    },
    Quantity.PRESSURE: {
        "hPa": _same,
        "mbar": _same,
        "Pa": _scale(0.01),
        "kPa": _scale(10.0),
        "bar": _scale(1000.0),
        "cbar": _scale(10.0),
        "mmHg": _scale(1.333223684),
        "inHg": _scale(33.86388667),
        "psi": _scale(68.94757293),
    },
}

# Values outside these bounds cannot be real indoor readings.
_RANGES: dict[Quantity, tuple[float, float]] = {
    Quantity.PM25: (0.0, 10_000.0),
    Quantity.TEMPERATURE: (-50.0, 80.0),
    Quantity.HUMIDITY: (0.0, 100.0),
    Quantity.PRESSURE: (300.0, 1100.0),
}

INDOOR_QUANTITIES = tuple(_CONVERSIONS)


def supported_units(quantity: Quantity) -> frozenset[str]:
    """Return the unit symbols accepted for an indoor quantity."""
    return frozenset(_CONVERSIONS[quantity])


def evaluate_indoor(
    quantity: Quantity,
    reading: SensorReading | SensorProblem | None,
    *,
    configured: bool,
    now: datetime,
    policy: FreshnessPolicy,
) -> Measurement:
    """Turn the state of a selected sensor into a measurement.

    `reading` is None when the entity has no state at all and nothing more is
    known about it, and a `SensorProblem` when it is known why it has none or
    must not be read.
    """
    now = as_utc(now, "now")
    if not configured:
        return _unusable(quantity, Status.MISSING, Reason.NOT_CONFIGURED)
    if isinstance(reading, SensorProblem):
        return _unusable(quantity, Status.MISSING, _PROBLEM_REASONS[reading])
    if reading is None:
        return _unusable(quantity, Status.MISSING, Reason.ENTITY_NOT_FOUND)

    status, reason, value = _judge(quantity, reading, now, policy)
    reported_at = as_utc(reading.reported_at, "reported_at")
    return Measurement(
        quantity=quantity,
        source=Source.SENSOR,
        status=status,
        reason=reason,
        value=value,
        measured_at=reported_at,
        changed_at=as_utc(reading.changed_at, "changed_at"),
        valid_until=(
            reported_at + policy.indoor_max_age if status is Status.FRESH else None
        ),
    )


def remember_temperature(
    known: Measurement | None,
    latest: Measurement,
    *,
    now: datetime,
    policy: FreshnessPolicy,
) -> Measurement | None:
    """Return the last valid temperature of the room, marked as stale.

    `latest` is what the sensor says now and `known` what this returned last. A
    sensor that is unavailable says nothing, so what it said before is kept.
    """
    if latest.value is not None and latest.measured_at is not None:
        expires_at = latest.measured_at + policy.last_temperature_max_age
        known = replace(
            latest,
            status=Status.STALE,
            reason=Reason.TOO_OLD,
            valid_until=expires_at,
        )
    if known is None or known.valid_until is None or now > known.valid_until:
        return None
    return known


def _unusable(quantity: Quantity, status: Status, reason: Reason) -> Measurement:
    return Measurement(
        quantity=quantity, source=Source.SENSOR, status=status, reason=reason
    )


def _judge(  # noqa: PLR0911 - one return per distinct finding
    quantity: Quantity,
    reading: SensorReading,
    now: datetime,
    policy: FreshnessPolicy,
) -> tuple[Status, Reason | None, float | None]:
    """Return the status, its reason and the usable value of a reading."""
    if reading.state == STATE_UNAVAILABLE:
        return Status.MISSING, Reason.UNAVAILABLE, None
    if reading.state == STATE_UNKNOWN:
        return Status.MISSING, Reason.UNKNOWN, None

    try:
        raw = float(reading.state)
    except ValueError:
        return Status.INVALID, Reason.NOT_NUMERIC, None
    if not math.isfinite(raw):
        return Status.INVALID, Reason.NOT_NUMERIC, None

    convert = _CONVERSIONS[quantity].get(reading.unit or "")
    if convert is None:
        return Status.INVALID, Reason.UNSUPPORTED_UNIT, None
    value = convert(raw)

    low, high = _RANGES[quantity]
    if not low <= value <= high:
        return Status.INVALID, Reason.OUT_OF_RANGE, None

    reported_at = as_utc(reading.reported_at, "reported_at")
    if reported_at - now > policy.clock_tolerance:
        return Status.INVALID, Reason.FUTURE_TIMESTAMP, None
    if now - reported_at > policy.indoor_max_age:
        return Status.STALE, Reason.TOO_OLD, value
    return Status.FRESH, None, value
