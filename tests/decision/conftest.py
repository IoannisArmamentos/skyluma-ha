"""Helpers for building context snapshots with chosen values."""

from datetime import UTC, datetime, timedelta

from custom_components.skyluma.context import (
    ContextSnapshot,
    IndoorConditions,
    Measurement,
    OutdoorConditions,
    Quantity,
    Reason,
    Source,
    Status,
)

NOW = datetime(2026, 12, 26, 12, 30, tzinfo=UTC)


def fresh(
    quantity: Quantity,
    value: float,
    source: Source = Source.SENSOR,
    *,
    valid_for: timedelta = timedelta(minutes=10),
) -> Measurement:
    """Return a usable measurement."""
    return Measurement(
        quantity=quantity,
        status=Status.FRESH,
        source=source,
        value=value,
        measured_at=NOW - timedelta(minutes=5),
        valid_until=NOW + valid_for,
    )


def unusable(
    quantity: Quantity,
    status: Status,
    reason: Reason,
    source: Source = Source.SENSOR,
    value: float | None = None,
) -> Measurement:
    """Return a measurement that is stale, missing or invalid."""
    return Measurement(
        quantity=quantity, status=status, source=source, value=value, reason=reason
    )


def absent(quantity: Quantity, source: Source = Source.SENSOR) -> Measurement:
    """Return a measurement nobody provides."""
    reason = Reason.NOT_CONFIGURED if source is Source.SENSOR else Reason.NO_DATA
    return unusable(quantity, Status.MISSING, reason, source)


def snapshot(
    *,
    indoor: float | Measurement | None = 40.0,
    outdoor: float | Measurement | None = 8.0,
    temperature: float | Measurement | None = 18.0,
    indoor_temperature: float | Measurement | None = None,
    indoor_humidity: float | Measurement | None = None,
    outdoor_humidity: float | Measurement | None = None,
) -> ContextSnapshot:
    """Return a snapshot with the given PM2.5 values (μg/m³) and temperature (°C).

    A number stands for a fresh measurement, None for one nobody provides.
    """

    def measurement(
        quantity: Quantity, given: float | Measurement | None, source: Source
    ) -> Measurement:
        if isinstance(given, Measurement):
            return given
        if given is None:
            return absent(quantity, source)
        return fresh(quantity, given, source)

    def weather(quantity: Quantity) -> Measurement:
        return absent(quantity, Source.WEATHER_FORECAST)

    return ContextSnapshot(
        created_at=NOW,
        indoor=IndoorConditions(
            pm25=measurement(Quantity.PM25, indoor, Source.SENSOR),
            temperature=measurement(
                Quantity.TEMPERATURE, indoor_temperature, Source.SENSOR
            ),
            humidity=measurement(Quantity.HUMIDITY, indoor_humidity, Source.SENSOR),
            pressure=absent(Quantity.PRESSURE),
        ),
        outdoor=OutdoorConditions(
            pm25=measurement(Quantity.PM25, outdoor, Source.AIR_QUALITY_FORECAST),
            pm10=absent(Quantity.PM10, Source.AIR_QUALITY_FORECAST),
            temperature=measurement(
                Quantity.TEMPERATURE, temperature, Source.WEATHER_CURRENT
            ),
            humidity=measurement(
                Quantity.HUMIDITY, outdoor_humidity, Source.WEATHER_CURRENT
            ),
            pressure=weather(Quantity.PRESSURE),
            wind_speed=weather(Quantity.WIND_SPEED),
            wind_gusts=weather(Quantity.WIND_SPEED),
            precipitation_probability=weather(Quantity.PRECIPITATION_PROBABILITY),
            precipitation_amount=weather(Quantity.PRECIPITATION_AMOUNT),
        ),
        next_change_at=None,
    )
