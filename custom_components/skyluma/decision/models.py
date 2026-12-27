"""Data models of the decision engine."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
import math

from ..context import Measurement


class Verdict(StrEnum):
    """What the engine concludes about ventilating now."""

    VENTILATE = "ventilate"
    DO_NOT_VENTILATE = "do_not_ventilate"
    NO_ACTION_NEEDED = "no_action_needed"
    # The indoor air calls for ventilation, but the outdoor air is neither
    # clean enough to recommend it nor polluted enough to advise against it.
    NO_RECOMMENDATION = "no_recommendation"
    INSUFFICIENT_DATA = "insufficient_data"


class ReasonCode(StrEnum):
    """One factor behind a decision."""

    INDOOR_PM25_ELEVATED = "indoor_pm25_elevated"
    INDOOR_PM25_ACCEPTABLE = "indoor_pm25_acceptable"
    OUTDOOR_PM25_LOW = "outdoor_pm25_low"
    OUTDOOR_PM25_MODERATE = "outdoor_pm25_moderate"
    OUTDOOR_PM25_HIGH = "outdoor_pm25_high"
    OUTDOOR_TEMPERATURE_ACCEPTABLE = "outdoor_temperature_acceptable"
    OUTDOOR_TEMPERATURE_TOO_LOW = "outdoor_temperature_too_low"
    INDOOR_PM25_MISSING = "indoor_pm25_missing"
    INDOOR_PM25_STALE = "indoor_pm25_stale"
    INDOOR_PM25_INVALID = "indoor_pm25_invalid"
    OUTDOOR_PM25_MISSING = "outdoor_pm25_missing"
    OUTDOOR_PM25_STALE = "outdoor_pm25_stale"
    OUTDOOR_PM25_INVALID = "outdoor_pm25_invalid"
    OUTDOOR_TEMPERATURE_MISSING = "outdoor_temperature_missing"
    OUTDOOR_TEMPERATURE_STALE = "outdoor_temperature_stale"
    OUTDOOR_TEMPERATURE_INVALID = "outdoor_temperature_invalid"


@dataclass(frozen=True, slots=True, kw_only=True)
class VentilationThresholds:
    """The limits the ventilation rules compare against.

    PM2.5 limits are in μg/m³ and the temperature limit is in °C. All limits
    are inclusive on the side their name suggests.
    """

    # Indoor PM2.5 at or above this calls for ventilation.
    indoor_pm25: float = 25.0
    # Outdoor PM2.5 at or below this is clean enough to ventilate.
    outdoor_pm25_clean: float = 15.0
    # Outdoor PM2.5 at or above this speaks against ventilating.
    outdoor_pm25_polluted: float = 25.0
    # The configured minimum. An outdoor temperature below the effective
    # minimum speaks against ventilating.
    outdoor_temperature_min: float = 12.0
    # What feedback has added to the configured minimum.
    outdoor_temperature_adjustment: float = 0.0

    def __post_init__(self) -> None:
        """Reject limits that cannot be applied."""
        for name in self.__slots__:
            if not math.isfinite(getattr(self, name)):
                raise ValueError(f"{name} is not a finite number")
        if self.indoor_pm25 < 0 or self.outdoor_pm25_clean < 0:
            raise ValueError("PM2.5 limits cannot be negative")
        if self.outdoor_pm25_clean > self.outdoor_pm25_polluted:
            raise ValueError(
                "The clean outdoor PM2.5 limit is above the polluted limit"
            )

    @property
    def effective_outdoor_temperature_min(self) -> float:
        """Return the minimum the rules use: the configured one plus feedback."""
        return self.outdoor_temperature_min + self.outdoor_temperature_adjustment


@dataclass(frozen=True, slots=True, kw_only=True)
class Decision:
    """A verdict with everything needed to explain and reproduce it."""

    verdict: Verdict
    # The factors behind the verdict, the deciding one first.
    reasons: tuple[ReasonCode, ...]
    # The time of the snapshot the decision was made from.
    decided_at: datetime
    thresholds: VentilationThresholds
    # The inputs as the snapshot held them, with value, status, source and times.
    indoor_pm25: Measurement
    outdoor_pm25: Measurement
    outdoor_temperature: Measurement
    # Water vapour in g/m³ where temperature and humidity are fresh. It is
    # reported with the decision but does not change the verdict.
    indoor_absolute_humidity: float | None = None
    outdoor_absolute_humidity: float | None = None
    # The first moment an input that is fresh now must be judged again.
    valid_until: datetime | None = None
    # The decision as an English sentence with temperatures in °C. `explain()`
    # gives it in another unit or language.
    explanation: str = ""

    @property
    def reason(self) -> ReasonCode:
        """Return the deciding factor."""
        return self.reasons[0]
