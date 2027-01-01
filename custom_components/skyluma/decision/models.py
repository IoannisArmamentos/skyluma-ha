"""Data models of the decision engine."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
import math

from ..context import Measurement, Reason, Status


def problem_with(measurement: Measurement) -> Status:
    """Return why a value cannot be used: a fresh one that is not there is missing."""
    return Status.MISSING if measurement.is_fresh else measurement.status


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
    OUTDOOR_TEMPERATURE_TOO_HIGH = "outdoor_temperature_too_high"
    INDOOR_PM25_MISSING = "indoor_pm25_missing"
    INDOOR_PM25_STALE = "indoor_pm25_stale"
    INDOOR_PM25_INVALID = "indoor_pm25_invalid"
    OUTDOOR_PM25_MISSING = "outdoor_pm25_missing"
    OUTDOOR_PM25_STALE = "outdoor_pm25_stale"
    OUTDOOR_PM25_INVALID = "outdoor_pm25_invalid"
    OUTDOOR_TEMPERATURE_MISSING = "outdoor_temperature_missing"
    OUTDOOR_TEMPERATURE_STALE = "outdoor_temperature_stale"
    OUTDOOR_TEMPERATURE_INVALID = "outdoor_temperature_invalid"
    # Only with a limit for indoor humidity.
    INDOOR_HUMIDITY_HIGH = "indoor_humidity_high"
    INDOOR_HUMIDITY_ACCEPTABLE = "indoor_humidity_acceptable"
    OUTDOOR_AIR_DRIER = "outdoor_air_drier"
    OUTDOOR_AIR_NOT_DRIER = "outdoor_air_not_drier"
    OUTDOOR_AIR_MORE_HUMID = "outdoor_air_more_humid"
    INDOOR_HUMIDITY_MISSING = "indoor_humidity_missing"
    INDOOR_HUMIDITY_STALE = "indoor_humidity_stale"
    INDOOR_HUMIDITY_INVALID = "indoor_humidity_invalid"
    INDOOR_TEMPERATURE_MISSING = "indoor_temperature_missing"
    INDOOR_TEMPERATURE_STALE = "indoor_temperature_stale"
    INDOOR_TEMPERATURE_INVALID = "indoor_temperature_invalid"
    OUTDOOR_HUMIDITY_MISSING = "outdoor_humidity_missing"
    OUTDOOR_HUMIDITY_STALE = "outdoor_humidity_stale"
    OUTDOOR_HUMIDITY_INVALID = "outdoor_humidity_invalid"


# How much less water, in g/m³, outdoor air must hold for ventilating to be
# recommended against humidity, and how much more for it to be advised against.
# It covers the uncertainty of forecast and sensors; it is no physical limit.
MOISTURE_MARGIN = 2.0
# Advice against humidity that has begun goes on until the humidity is this
# many percentage points below its limit, or the outdoor air holds less than
# this many g/m³ less water. Otherwise a room that is being aired would end
# and renew the advice again and again.
HUMIDITY_RELEASE = 5.0
MOISTURE_MARGIN_CONTINUING = 1.0


# It is too hot outside for ventilating to be recommended from HOT on when it is
# also HOTTER_BY or more above the room, and from VERY_HOT on when it is above
# the room at all or the room's present temperature is not known. Advice that
# has begun goes on until each of these is exceeded by HEAT_RELEASE. In °C;
# rules of thumb, no health limits.
HOT = 30.0
HOTTER_BY = 5.0
VERY_HOT = 35.0
HEAT_RELEASE = 1.0
# A reading of the room is its present temperature for this long. An older one
# can hold advice back in the heat, but not allow what an unknown one would not.
ROOM_PRESENT_FOR = timedelta(minutes=15)


@dataclass(frozen=True, slots=True, kw_only=True)
class Airing:
    """A recommendation to ventilate that is going on."""

    # Whether humidity is the reason, and not indoor PM2.5.
    for_humidity: bool
    # Whether a missing reading interrupts it at the moment.
    interrupted: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class VentilationThresholds:
    """The limits the ventilation rules compare against.

    PM2.5 limits are in μg/m³, the temperature limit is in °C and the humidity
    limit in % relative humidity. All limits are inclusive on the side their
    name suggests.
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
    # Indoor humidity at or above this calls for ventilation when the outdoor
    # air is drier. None: humidity is not considered.
    indoor_humidity: float | None = None

    def __post_init__(self) -> None:
        """Reject limits that cannot be applied."""
        for name in self.__slots__:
            value = getattr(self, name)
            if value is not None and not math.isfinite(value):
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
    indoor_temperature: Measurement
    indoor_humidity: Measurement
    outdoor_humidity: Measurement
    # The last valid temperature of the room, however old within six hours. It is
    # only ever compared with the heat outside.
    last_indoor_temperature: Measurement | None = None
    # Water vapour in g/m³ where temperature and humidity are fresh. Without a
    # limit for indoor humidity it is reported and changes no verdict.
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

    @property
    def indoor_sensor_problem(self) -> Reason | None:
        """Return why an indoor reading the advice waits for cannot be used.

        A sensor that was never chosen comes before one that gives nothing,
        because without choosing one there is no advice at all.
        """
        if self.verdict is not Verdict.INSUFFICIENT_DATA:
            return None
        problems = [
            measurement.reason or Reason.UNKNOWN
            for name, measurement in (
                ("indoor_pm25", self.indoor_pm25),
                ("indoor_temperature", self.indoor_temperature),
                ("indoor_humidity", self.indoor_humidity),
            )
            if any(code.startswith(f"{name}_") for code in self.reasons)
        ]
        if Reason.NOT_CONFIGURED in problems:
            return Reason.NOT_CONFIGURED
        return problems[0] if problems else None

    @property
    def airs_humidity(self) -> bool:
        """Return whether ventilating is recommended because of humidity."""
        return (
            self.verdict is Verdict.VENTILATE
            and ReasonCode.INDOOR_HUMIDITY_HIGH in self.reasons
        )

    @property
    def too_hot_outside(self) -> bool:
        """Return whether the heat outside is why ventilating is not recommended."""
        return ReasonCode.OUTDOOR_TEMPERATURE_TOO_HIGH in self.reasons

    @property
    def room_present_until(self) -> datetime | None:
        """Return how long the present temperature of the room is known, if it is."""
        room = self.indoor_temperature
        if not room.is_fresh or room.measured_at is None:
            return None
        until = room.measured_at + ROOM_PRESENT_FOR
        return until if self.decided_at <= until else None

    @property
    def room_is_present(self) -> bool:
        """Return whether the present temperature of the room is known."""
        return self.room_present_until is not None

    @property
    def last_difference(self) -> float | None:
        """Return how much hotter than the room, as last known, it is outside."""
        inside = self.indoor_temperature
        room = inside if inside.is_fresh else self.last_indoor_temperature
        outside = self.outdoor_temperature.value
        if room is None or room.value is None or outside is None:
            return None
        return round(outside - room.value, 2)

    @property
    def room_unchecked(self) -> bool:
        """Return whether ventilating is advised in heat without knowing the room.

        A sensor is selected, but it gives no usable reading or its last one is
        too old even to be remembered.
        """
        room, outside = self.indoor_temperature, self.outdoor_temperature.value
        silent_for_a_while = (
            room.status is Status.STALE and self.last_indoor_temperature is not None
        )
        return (
            self.verdict is Verdict.VENTILATE
            and outside is not None
            and outside >= HOT
            and not room.is_fresh
            and room.reason is not Reason.NOT_CONFIGURED
            and not silent_for_a_while
        )

    def heat_unchecked(self, *, for_humidity: bool) -> bool:
        """Return whether a present reading of the room could lift the heat.

        `for_humidity` says whether advice against humidity is going on.

        The sensor is only silent for a while, what it said last does not by
        itself make it too hot outside, and nothing else is in the way.
        """
        difference = self.last_difference
        outdoor = self.outdoor_pm25.value
        return (
            (
                self.too_hot_outside
                or (for_humidity and self._humidity_is_nearly_acceptable)
            )
            and outdoor is not None
            and outdoor <= self.thresholds.outdoor_pm25_clean
            and (
                ReasonCode.INDOOR_PM25_ELEVATED in self.reasons
                or (self.moisture_difference or 0.0) >= MOISTURE_MARGIN_CONTINUING
            )
            and not self.room_is_present
            and difference is not None
            and difference < HOTTER_BY + HEAT_RELEASE
        )

    @property
    def _humidity_is_nearly_acceptable(self) -> bool:
        """Return whether humidity is below its limit, but not by enough to end advice.

        No action is needed then, and the heat is not named as what holds advice
        that is going on back.
        """
        humidity, limit = self.indoor_humidity.value, self.thresholds.indoor_humidity
        return (
            ReasonCode.INDOOR_HUMIDITY_ACCEPTABLE in self.reasons
            and humidity is not None
            and limit is not None
            and humidity >= limit - HUMIDITY_RELEASE
        )

    def has_recovered(self, *, for_humidity: bool) -> bool:
        """Return whether the indoor air no longer calls for ventilation.

        `for_humidity` says what called for it. Humidity is then compared with
        the limits at which such advice ends, and a missing reading tells nothing.
        """
        limit, drier_by = self.thresholds.indoor_humidity, self.moisture_difference
        humidity = self.indoor_humidity
        # Without a limit or one of its sensors humidity never calls for anything.
        judged = limit is not None and Reason.NOT_CONFIGURED not in (
            humidity.reason,
            self.indoor_temperature.reason,
        )
        humid: bool | None = None
        if limit is not None and humidity.is_fresh and humidity.value is not None:
            if humidity.value < limit - (HUMIDITY_RELEASE if for_humidity else 0):
                # Dry enough, whatever the outdoor air holds.
                humid = False
            elif drier_by is not None:
                humid = drier_by >= (
                    MOISTURE_MARGIN_CONTINUING if for_humidity else MOISTURE_MARGIN
                )
        if for_humidity or self.indoor_pm25.reason is Reason.NOT_CONFIGURED:
            return humid is False
        pm25 = self.indoor_pm25
        return (
            pm25.is_fresh
            and pm25.value is not None
            and pm25.value < self.thresholds.indoor_pm25
            and (humid is False or not judged)
        )

    @property
    def humidity_unchecked(self) -> bool:
        """Return whether PM2.5 alone said that nothing is to be done."""
        return (
            self.verdict is Verdict.NO_ACTION_NEEDED
            and self.thresholds.indoor_humidity is not None
            and ReasonCode.INDOOR_HUMIDITY_ACCEPTABLE not in self.reasons
        )

    @property
    def moisture_difference(self) -> float | None:
        """Return how much less water, in g/m³, outdoor air holds than indoor air."""
        if (
            self.indoor_absolute_humidity is None
            or self.outdoor_absolute_humidity is None
        ):
            return None
        return round(self.indoor_absolute_humidity - self.outdoor_absolute_humidity, 2)
