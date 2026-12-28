"""Context snapshot: indoor sensor readings combined with SkyLuma outdoor data.

This package is plain Python. It imports nothing from Home Assistant, so every
rule in it can be tested with fixed inputs and a fixed clock.
"""

from .indoor import (
    SensorProblem,
    SensorReading,
    evaluate_indoor,
    remember_temperature,
)
from .models import (
    ContextSnapshot,
    FreshnessPolicy,
    IndoorConditions,
    Measurement,
    OutdoorConditions,
    Quantity,
    Reason,
    Source,
    Status,
)
from .outdoor import (
    HOUR,
    WeatherInUse,
    air_quality_in_use,
    plausible,
    weather_in_use,
)
from .snapshot import DEFAULT_POLICY, OutdoorData, build_snapshot

__all__ = [
    "DEFAULT_POLICY",
    "HOUR",
    "ContextSnapshot",
    "FreshnessPolicy",
    "IndoorConditions",
    "Measurement",
    "OutdoorConditions",
    "OutdoorData",
    "Quantity",
    "Reason",
    "SensorProblem",
    "SensorReading",
    "Source",
    "Status",
    "WeatherInUse",
    "air_quality_in_use",
    "build_snapshot",
    "evaluate_indoor",
    "plausible",
    "remember_temperature",
    "weather_in_use",
]
