"""Judging the outdoor data the source returned."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
import math

from ..models import (
    SECTION_UNAVAILABLE,
    AirQualityReading,
    EnvironmentData,
    WeatherData,
    WeatherReading,
)
from .models import (
    FreshnessPolicy,
    Measurement,
    Quantity,
    Reason,
    Source,
    Status,
    as_utc,
)

HOUR = timedelta(hours=1)

# Values outside these bounds are not plausible and are treated as invalid.
_RANGES: dict[Quantity, tuple[float, float]] = {
    Quantity.PM25: (0.0, 10_000.0),
    Quantity.PM10: (0.0, 10_000.0),
    Quantity.TEMPERATURE: (-90.0, 60.0),
    Quantity.HUMIDITY: (0.0, 100.0),
    Quantity.PRESSURE: (850.0, 1100.0),
    Quantity.WIND_SPEED: (0.0, 120.0),
    Quantity.PRECIPITATION_PROBABILITY: (0.0, 100.0),
    Quantity.PRECIPITATION_AMOUNT: (0.0, 500.0),
}


def _covering[T: (AirQualityReading, WeatherReading)](
    entries: Sequence[T], now: datetime
) -> T | None:
    """Return the forecast entry of the hour that contains `now`."""
    for entry in entries:
        if entry.time is not None and entry.time <= now < entry.time + HOUR:
            return entry
    return None


def _measure(  # noqa: PLR0913 - one flat description of a measurement
    quantity: Quantity,
    source: Source,
    value: float | None,
    *,
    measured_at: datetime,
    retrieved_at: datetime,
    valid_until: datetime,
) -> Measurement:
    """Build the measurement of one value from an answer that is usable now."""
    status, reason = Status.FRESH, None
    low, high = _RANGES[quantity]
    if value is None:
        status, reason = Status.MISSING, Reason.VALUE_NOT_REPORTED
    elif not math.isfinite(value) or not low <= value <= high:
        status, reason = Status.INVALID, Reason.OUT_OF_RANGE
    fresh = status is Status.FRESH
    return Measurement(
        quantity=quantity,
        source=source,
        status=status,
        reason=reason,
        value=value if fresh else None,
        measured_at=measured_at,
        retrieved_at=retrieved_at,
        valid_until=valid_until if fresh else None,
    )


def _all(
    quantities: Sequence[Quantity],
    source: Source,
    status: Status,
    reason: Reason,
    retrieved_at: datetime | None = None,
) -> tuple[Measurement, ...]:
    """Give every quantity the same unusable status."""
    return tuple(
        Measurement(
            quantity=quantity,
            source=source,
            status=status,
            reason=reason,
            retrieved_at=retrieved_at,
        )
        for quantity in quantities
    )


def evaluate_air_quality(
    environment: EnvironmentData | None,
    received_at: datetime | None,
    *,
    now: datetime,
    policy: FreshnessPolicy,
) -> tuple[Measurement, Measurement]:
    """Return outdoor PM2.5 and PM10 for the present hour.

    The answer's age counts from the older of the time it says it was fetched
    and the time it arrived here, so an answer from the cache of a SkyLuma
    server is not mistaken for a new one.
    """
    now = as_utc(now, "now")
    quantities = (Quantity.PM25, Quantity.PM10)
    source = Source.AIR_QUALITY_FORECAST

    def unusable(
        status: Status, reason: Reason, retrieved_at: datetime | None = None
    ) -> tuple[Measurement, Measurement]:
        pm25, pm10 = _all(quantities, source, status, reason, retrieved_at)
        return pm25, pm10

    if environment is None or received_at is None:
        return unusable(Status.MISSING, Reason.NO_DATA)

    retrieved_at = min(
        as_utc(environment.fetched_at, "fetched_at"),
        as_utc(received_at, "received_at"),
    )
    if retrieved_at - now > policy.clock_tolerance:
        return unusable(Status.INVALID, Reason.FUTURE_TIMESTAMP, retrieved_at)
    expires_at = retrieved_at + policy.air_quality_max_age
    if now > expires_at:
        return unusable(Status.STALE, Reason.TOO_OLD, retrieved_at)
    if environment.air_quality_status == SECTION_UNAVAILABLE:
        return unusable(Status.MISSING, Reason.VALUE_NOT_REPORTED, retrieved_at)

    candidates = list(environment.hourly)
    if environment.current is not None:
        candidates.append(environment.current)
    reading = _covering(candidates, now)
    if reading is None:
        return unusable(Status.MISSING, Reason.PERIOD_NOT_COVERED, retrieved_at)

    valid_until = min(expires_at, reading.time + HOUR)
    pm25, pm10 = (
        _measure(
            quantity,
            source,
            value,
            measured_at=reading.time,
            retrieved_at=retrieved_at,
            valid_until=valid_until,
        )
        for quantity, value in (
            (Quantity.PM25, reading.pm25),
            (Quantity.PM10, reading.pm10),
        )
    )
    return pm25, pm10


# The weather values of the snapshot, in the order `evaluate_weather` returns them.
_WEATHER_VALUES: tuple[tuple[Quantity, Callable[[WeatherReading], float | None]], ...]
_WEATHER_VALUES = (
    (Quantity.TEMPERATURE, lambda reading: reading.temperature),
    (Quantity.HUMIDITY, lambda reading: reading.humidity),
    (Quantity.PRESSURE, lambda reading: reading.pressure),
    (Quantity.WIND_SPEED, lambda reading: reading.wind_speed),
    (Quantity.WIND_SPEED, lambda reading: reading.wind_gusts),
)
_PRECIPITATION_VALUES: tuple[
    tuple[Quantity, Callable[[WeatherReading], float | None]], ...
] = (
    (
        Quantity.PRECIPITATION_PROBABILITY,
        lambda reading: reading.precipitation_probability,
    ),
    (Quantity.PRECIPITATION_AMOUNT, lambda reading: reading.precipitation_amount),
)


def evaluate_weather(
    weather: WeatherData | None,
    received_at: datetime | None,
    *,
    now: datetime,
    policy: FreshnessPolicy,
) -> tuple[Measurement, ...]:
    """Return outdoor weather for the present.

    The result holds temperature, humidity, pressure, wind speed, wind gusts,
    precipitation probability and precipitation amount, in that order.

    While the answer is recent its "current" block is used. Later, or when the
    answer has no current conditions, the forecast hour that contains the
    present takes over, until the forecast is too old.
    Precipitation is only forecast per hour, so it always comes from that hour.
    """
    now = as_utc(now, "now")
    values = (*_WEATHER_VALUES, *_PRECIPITATION_VALUES)
    quantities = [quantity for quantity, _ in values]

    if weather is None or received_at is None:
        return _all(quantities, Source.WEATHER_FORECAST, Status.MISSING, Reason.NO_DATA)

    retrieved_at = as_utc(received_at, "received_at")
    if retrieved_at - now > policy.clock_tolerance:
        return _all(
            quantities,
            Source.WEATHER_FORECAST,
            Status.INVALID,
            Reason.FUTURE_TIMESTAMP,
            retrieved_at,
        )
    forecast_expires_at = retrieved_at + policy.weather_forecast_max_age
    if now > forecast_expires_at:
        return _all(
            quantities,
            Source.WEATHER_FORECAST,
            Status.STALE,
            Reason.TOO_OLD,
            retrieved_at,
        )

    hour = _covering(weather.hourly, now)

    def from_forecast(
        members: Sequence[tuple[Quantity, Callable[[WeatherReading], float | None]]],
    ) -> tuple[Measurement, ...]:
        if hour is None or hour.time is None:
            return _all(
                [quantity for quantity, _ in members],
                Source.WEATHER_FORECAST,
                Status.MISSING,
                Reason.PERIOD_NOT_COVERED,
                retrieved_at,
            )
        return tuple(
            _measure(
                quantity,
                Source.WEATHER_FORECAST,
                value_fn(hour),
                measured_at=hour.time,
                retrieved_at=retrieved_at,
                valid_until=min(forecast_expires_at, hour.time + HOUR),
            )
            for quantity, value_fn in members
        )

    current_expires_at = retrieved_at + policy.weather_current_max_age
    conditions = weather.current
    if conditions is None or now > current_expires_at:
        return (*from_forecast(_WEATHER_VALUES), *from_forecast(_PRECIPITATION_VALUES))

    current = tuple(
        _measure(
            quantity,
            Source.WEATHER_CURRENT,
            value_fn(conditions),
            measured_at=retrieved_at,
            retrieved_at=retrieved_at,
            valid_until=current_expires_at,
        )
        for quantity, value_fn in _WEATHER_VALUES
    )
    return (*current, *from_forecast(_PRECIPITATION_VALUES))


def plausible(quantity: Quantity, value: float | None) -> float | None:
    """Return a value that a measurement of the quantity would accept, or None."""
    if value is None or not math.isfinite(value):
        return None
    low, high = _RANGES[quantity]
    return value if low <= value <= high else None


@dataclass(frozen=True, slots=True, kw_only=True)
class WeatherInUse:
    """Which part of a weather answer stands for the present.

    The same choice `evaluate_weather` makes for the values of the snapshot,
    for whoever needs the other members of that reading.
    """

    retrieved_at: datetime
    # Until when the answer's forecast may be used at all.
    expires_at: datetime
    # The current conditions while they are recent, then the forecast hour
    # that contains the present. None when neither is there.
    reading: WeatherReading | None
    is_current: bool
    # The forecast hour that contains the present, whichever of the two is
    # in use. Some values are only forecast per hour.
    hour: WeatherReading | None
    # When another reading takes over, the forecast staying usable.
    reading_until: datetime | None


def weather_in_use(
    weather: WeatherData | None,
    received_at: datetime | None,
    *,
    now: datetime,
    policy: FreshnessPolicy,
) -> WeatherInUse | None:
    """Return what of a weather answer is used now. None when nothing is."""
    now = as_utc(now, "now")
    if weather is None or received_at is None:
        return None
    retrieved_at = as_utc(received_at, "received_at")
    expires_at = retrieved_at + policy.weather_forecast_max_age
    if retrieved_at - now > policy.clock_tolerance or now > expires_at:
        return None
    current_expires_at = retrieved_at + policy.weather_current_max_age
    hour = _covering(weather.hourly, now)
    if weather.current is not None and now <= current_expires_at:
        return WeatherInUse(
            retrieved_at=retrieved_at,
            expires_at=expires_at,
            reading=weather.current,
            is_current=True,
            hour=hour,
            reading_until=current_expires_at,
        )
    return WeatherInUse(
        retrieved_at=retrieved_at,
        expires_at=expires_at,
        reading=hour,
        is_current=False,
        hour=hour,
        reading_until=(None if hour is None or hour.time is None else hour.time + HOUR),
    )


def air_quality_in_use(
    environment: EnvironmentData | None,
    received_at: datetime | None,
    *,
    now: datetime,
    policy: FreshnessPolicy,
) -> tuple[AirQualityReading | None, datetime] | None:
    """Return the hour of an environment answer that contains the present.

    With it comes the time until which the answer may be used. None when the
    answer is missing, from the future or too old, by the rules of
    `evaluate_air_quality`.
    """
    now = as_utc(now, "now")
    if environment is None or received_at is None:
        return None
    retrieved_at = min(
        as_utc(environment.fetched_at, "fetched_at"),
        as_utc(received_at, "received_at"),
    )
    expires_at = retrieved_at + policy.air_quality_max_age
    if retrieved_at - now > policy.clock_tolerance or now > expires_at:
        return None
    candidates = list(environment.hourly)
    if environment.current is not None:
        candidates.append(environment.current)
    return _covering(candidates, now), expires_at
