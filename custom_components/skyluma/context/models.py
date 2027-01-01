"""Data models of the context snapshot."""

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import StrEnum


class Status(StrEnum):
    """Whether a measurement can be used right now."""

    FRESH = "fresh"
    STALE = "stale"
    MISSING = "missing"
    INVALID = "invalid"


class Reason(StrEnum):
    """Why a measurement is not fresh."""

    # Missing
    NOT_CONFIGURED = "not_configured"
    ENTITY_NOT_FOUND = "entity_not_found"
    ENTITY_REMOVED = "entity_removed"
    ENTITY_DISABLED = "entity_disabled"
    ENTITY_REPLACED = "entity_replaced"
    UNAVAILABLE = "unavailable"
    UNKNOWN = "unknown"
    NO_DATA = "no_data"
    VALUE_NOT_REPORTED = "value_not_reported"
    PERIOD_NOT_COVERED = "period_not_covered"
    # Invalid
    NOT_NUMERIC = "not_numeric"
    UNSUPPORTED_UNIT = "unsupported_unit"
    OUT_OF_RANGE = "out_of_range"
    FUTURE_TIMESTAMP = "future_timestamp"
    # Stale
    TOO_OLD = "too_old"


class Quantity(StrEnum):
    """A measured quantity."""

    PM25 = "pm25"
    PM10 = "pm10"
    TEMPERATURE = "temperature"
    HUMIDITY = "humidity"
    PRESSURE = "pressure"
    WIND_SPEED = "wind_speed"
    PRECIPITATION_PROBABILITY = "precipitation_probability"
    PRECIPITATION_AMOUNT = "precipitation_amount"

    @property
    def unit(self) -> str:
        """Return the unit measurements of this quantity are stored in."""
        return _UNITS[self]


_UNITS = {
    Quantity.PM25: "μg/m³",
    Quantity.PM10: "μg/m³",
    Quantity.TEMPERATURE: "°C",
    Quantity.HUMIDITY: "%",
    Quantity.PRESSURE: "hPa",
    Quantity.WIND_SPEED: "m/s",
    Quantity.PRECIPITATION_PROBABILITY: "%",
    Quantity.PRECIPITATION_AMOUNT: "mm",
}


class Source(StrEnum):
    """Where a measurement comes from.

    Only SENSOR is measured on site. Everything outdoors is model output:
    WEATHER_CURRENT is the provider's estimate for the present, and the two
    forecast sources are the forecast hour that contains the present.
    """

    SENSOR = "sensor"
    AIR_QUALITY_FORECAST = "skyluma_air_quality_forecast"
    WEATHER_CURRENT = "skyluma_weather_current"
    WEATHER_FORECAST = "skyluma_weather_forecast"


@dataclass(frozen=True, slots=True, kw_only=True)
class FreshnessPolicy:
    """How long each kind of data may be used."""

    # A local sensor reading is stale once its last report is older than this.
    # Many sensors report every hour, or only when the value changes, and many
    # integrations do not pass on a report of the same value at all.
    indoor_max_age: timedelta = timedelta(hours=2)
    # What a room was like is remembered this long to judge whether it is hotter
    # outside, and for nothing else. It never counts as a present reading.
    last_temperature_max_age: timedelta = timedelta(hours=6)
    # Outdoor air quality is stale without a successful refresh for this long.
    air_quality_max_age: timedelta = timedelta(hours=2)
    # The source's "current" weather stands for the present only for this long.
    weather_current_max_age: timedelta = timedelta(hours=1)
    # After that the forecast hour that covers the present is used, until the
    # forecast itself is this old.
    weather_forecast_max_age: timedelta = timedelta(hours=6)
    # A timestamp this far ahead of the clock is still treated as "now".
    clock_tolerance: timedelta = timedelta(minutes=1)


@dataclass(frozen=True, slots=True, kw_only=True)
class Measurement:
    """One value with everything needed to judge and explain it.

    `value` is in `quantity.unit`. It is kept for stale measurements, so that a
    message can still name the last known value, and is None for missing and
    invalid ones.
    """

    quantity: Quantity
    status: Status
    source: Source
    value: float | None = None
    reason: Reason | None = None
    # The time the value refers to: the sensor's last report, or the start of
    # the forecast hour.
    measured_at: datetime | None = None
    # Sensors only: when the reported value last changed.
    changed_at: datetime | None = None
    # SkyLuma data only: when the answer holding this value was obtained.
    retrieved_at: datetime | None = None
    # The first moment at which a fresh measurement must be judged again,
    # because it goes stale or another forecast hour applies.
    valid_until: datetime | None = None

    @property
    def unit(self) -> str:
        """Return the unit of `value`."""
        return self.quantity.unit

    @property
    def is_fresh(self) -> bool:
        """Return whether the value can be used now."""
        return self.status is Status.FRESH

    @property
    def fresh_value(self) -> float | None:
        """Return the value only while it may be relied on."""
        return self.value if self.is_fresh else None


@dataclass(frozen=True, slots=True, kw_only=True)
class IndoorConditions:
    """Readings of the sensors the user selected."""

    pm25: Measurement
    temperature: Measurement
    humidity: Measurement
    pressure: Measurement


@dataclass(frozen=True, slots=True, kw_only=True)
class OutdoorConditions:
    """Outdoor values of the source for the present hour."""

    pm25: Measurement
    pm10: Measurement
    temperature: Measurement
    humidity: Measurement
    pressure: Measurement
    wind_speed: Measurement
    wind_gusts: Measurement
    precipitation_probability: Measurement
    precipitation_amount: Measurement


@dataclass(frozen=True, slots=True, kw_only=True)
class ContextSnapshot:
    """Everything known about indoor and outdoor conditions at one moment."""

    created_at: datetime
    indoor: IndoorConditions
    outdoor: OutdoorConditions
    # The earliest moment at which this snapshot stops describing the present
    # even if no new data arrives. None when nothing in it can expire.
    next_change_at: datetime | None = field(default=None)

    def measurements(self) -> tuple[Measurement, ...]:
        """Return every measurement of the snapshot."""
        indoor, outdoor = self.indoor, self.outdoor
        return (
            indoor.pm25,
            indoor.temperature,
            indoor.humidity,
            indoor.pressure,
            outdoor.pm25,
            outdoor.pm10,
            outdoor.temperature,
            outdoor.humidity,
            outdoor.pressure,
            outdoor.wind_speed,
            outdoor.wind_gusts,
            outdoor.precipitation_probability,
            outdoor.precipitation_amount,
        )


def as_utc(value: datetime, name: str) -> datetime:
    """Return an aware time in UTC, rejecting times without an offset."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} has no UTC offset")
    return value.astimezone(UTC)
