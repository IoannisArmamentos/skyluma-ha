"""Building the context snapshot."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from ..models import EnvironmentData, WeatherData
from .indoor import INDOOR_QUANTITIES, SensorProblem, SensorReading, evaluate_indoor
from .models import (
    ContextSnapshot,
    FreshnessPolicy,
    IndoorConditions,
    OutdoorConditions,
    Quantity,
    as_utc,
)
from .outdoor import evaluate_air_quality, evaluate_weather

DEFAULT_POLICY = FreshnessPolicy()


@dataclass(frozen=True, slots=True, kw_only=True)
class OutdoorData:
    """The latest successful answer of each SkyLuma endpoint and its arrival time."""

    environment: EnvironmentData | None = None
    environment_received_at: datetime | None = None
    weather: WeatherData | None = None
    weather_received_at: datetime | None = None


def build_snapshot(
    *,
    now: datetime,
    indoor: Mapping[Quantity, SensorReading | SensorProblem | None],
    outdoor: OutdoorData,
    policy: FreshnessPolicy = DEFAULT_POLICY,
) -> ContextSnapshot:
    """Combine sensor readings and SkyLuma data into a snapshot of `now`.

    `indoor` holds an entry for each quantity the user selected a sensor for.
    Its value is None when that sensor currently has no state, or the reason
    why it cannot be read. Quantities without an entry are reported as not
    configured.
    """
    now = as_utc(now, "now")

    pm25, temperature, humidity, pressure = (
        evaluate_indoor(
            quantity,
            indoor.get(quantity),
            configured=quantity in indoor,
            now=now,
            policy=policy,
        )
        for quantity in INDOOR_QUANTITIES
    )
    outdoor_pm25, outdoor_pm10 = evaluate_air_quality(
        outdoor.environment, outdoor.environment_received_at, now=now, policy=policy
    )
    (
        outdoor_temperature,
        outdoor_humidity,
        outdoor_pressure,
        wind_speed,
        wind_gusts,
        precipitation_probability,
        precipitation_amount,
    ) = evaluate_weather(
        outdoor.weather, outdoor.weather_received_at, now=now, policy=policy
    )

    snapshot = ContextSnapshot(
        created_at=now,
        indoor=IndoorConditions(
            pm25=pm25, temperature=temperature, humidity=humidity, pressure=pressure
        ),
        outdoor=OutdoorConditions(
            pm25=outdoor_pm25,
            pm10=outdoor_pm10,
            temperature=outdoor_temperature,
            humidity=outdoor_humidity,
            pressure=outdoor_pressure,
            wind_speed=wind_speed,
            wind_gusts=wind_gusts,
            precipitation_probability=precipitation_probability,
            precipitation_amount=precipitation_amount,
        ),
    )
    expiries = [
        measurement.valid_until
        for measurement in snapshot.measurements()
        if measurement.valid_until is not None
    ]
    return ContextSnapshot(
        created_at=snapshot.created_at,
        indoor=snapshot.indoor,
        outdoor=snapshot.outdoor,
        next_change_at=min(expiries, default=None),
    )
