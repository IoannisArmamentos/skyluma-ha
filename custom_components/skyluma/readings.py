"""The further values of the two answers, one per sensor: what each is now.

Plain Python: nothing here is imported from Home Assistant. The readings are
built from the answers that are already here, for one moment, and ask for
nothing. They are apart from the context snapshot on purpose: nothing in
here reaches the ventilation rules or the service status.

What a value can be
-------------------
Five cases that must not look alike:

- reported: the answer has a usable number, zero included. Zero pollen
  outside the season is a forecast of none, and it is shown as 0.
- not reported: the answer may be used but has no value here (null, or no
  forecast hour that contains the present).
- invalid: the answer has something in that place that is no usable value.
- not supported: the answer says that it has no such values for this
  location or from this provider: pollen outside the area of the European
  model, solar radiation from a provider that has none.
- no data, stale, from the future: there is no answer that may be used now.

In the first four the sensor exists and says what it knows; in the last
there is nothing to say and it is unavailable. No case is ever shown as 0.

Times and freshness
-------------------
The weather values follow the snapshot: the current conditions for an hour
after the answer, then the forecast hour that contains the present, nothing
once the answer is six hours old. The values of the environment answer are
those of its hour that contains the present, while that answer may be used
(two hours). Pollen levels are SkyLuma's, one per calendar day at the
location, and today's are shown. The level of the day is told only when it
is certain; see `_pollen_level`.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta, tzinfo
from enum import StrEnum
import math

from .context import (
    DEFAULT_POLICY,
    HOUR,
    FreshnessPolicy,
    OutdoorData,
    Quantity,
    air_quality_in_use,
    plausible,
    weather_in_use,
)
from .forecast import location_zone
from .models import (
    POLLEN_LEVELS,
    POLLEN_TYPES,
    SECTION_UNAVAILABLE,
    AirQualityReading,
    EnvironmentData,
    PollenDay,
    WeatherData,
    WeatherReading,
)

ESTIMATE = "estimate"
FORECAST = "forecast"

# No pollen level is defined for olive.
LEVELLED_POLLEN = tuple(kind for kind in POLLEN_TYPES if kind != "olive")

# The European index is among what the rules' answer is checked for, so it
# is not bounded where it is read; the UV index is shared with the weather
# entity, which bounds it the same way.
_INDEX_HIGHEST = 5000.0
_UV_INDEX_HIGHEST = 30.0
# Likewise the visibility, which the weather entity passes on as it is.
_VISIBILITY_HIGHEST = 1_000_000.0  # m
_DAY = timedelta(days=1)


class ValueStatus(StrEnum):
    """What there is to say about one value at one moment."""

    REPORTED = "reported"
    NOT_REPORTED = "not_reported"
    INVALID = "invalid"
    NOT_SUPPORTED = "not_supported"
    # There is no answer that may be used now.
    NO_DATA = "no_data"
    STALE = "stale"
    FUTURE_TIMESTAMP = "future_timestamp"


_UNUSABLE = frozenset(
    {ValueStatus.NO_DATA, ValueStatus.STALE, ValueStatus.FUTURE_TIMESTAMP}
)


@dataclass(frozen=True, slots=True, kw_only=True)
class Reading:
    """One value at one moment."""

    status: ValueStatus
    # A number, or the code of a level. None unless reported.
    value: float | str | None = None
    # ESTIMATE for the provider's value of the present, FORECAST for a
    # forecast hour or day. None without an answer.
    kind: str | None = None
    # The moment the value is for: the arrival of the answer for an
    # estimate, the start of the hour or day for a forecast.
    valid_from: datetime | None = None
    # What belongs to the value: the code of its category, and the like.
    details: tuple[tuple[str, str | None], ...] = ()

    @property
    def usable(self) -> bool:
        """Return whether there is an answer the value could come from."""
        return self.status not in _UNUSABLE


@dataclass(frozen=True, slots=True, kw_only=True)
class Readings:
    """Every further value at one moment, by the key of its sensor."""

    values: Mapping[str, Reading] = field(default_factory=dict)
    # The earliest moment at which these stop describing the present even
    # if no new data arrives. None when nothing in them can change.
    next_change_at: datetime | None = None


WEATHER_KEYS = (
    "apparent_temperature",
    "wind_direction",
    "dew_point",
    "visibility",
    "precipitation_probability",
    "precipitation",
    "solar_radiation",
)
# Those among them that are temperatures, in °C here.
TEMPERATURE_KEYS = ("apparent_temperature", "dew_point")
POLLEN_KEYS = tuple(f"pollen_{kind}" for kind in POLLEN_TYPES)
ENVIRONMENT_KEYS = (
    "european_aqi",
    "us_aqi",
    "nitrogen_dioxide",
    "ozone",
    "sulphur_dioxide",
    "carbon_monoxide",
    "dust",
    "uv_index",
    "uv_index_clear_sky",
    *POLLEN_KEYS,
    "pollen_level",
)
KEYS = (*WEATHER_KEYS, *ENVIRONMENT_KEYS)


def code(value: str | None) -> str | None:
    """Return one of SkyLuma's codes in the spelling states are written in."""
    return None if value is None else value.replace("-", "_")


@dataclass(slots=True)
class _Moment:
    """The moment the readings are for, and what is gathered on the way."""

    now: datetime
    policy: FreshnessPolicy
    # The moments at which a reading stops being so.
    changes: list[datetime | None] = field(default_factory=list)

    def unusable(self, retrieved_at: datetime | None) -> ValueStatus:
        """Say why an answer, obtained then, cannot be used now."""
        if retrieved_at is None:
            return ValueStatus.NO_DATA
        if retrieved_at - self.now > self.policy.clock_tolerance:
            return ValueStatus.FUTURE_TIMESTAMP
        return ValueStatus.STALE


def _number(  # noqa: PLR0913 - one flat description of a reading
    value: float | None,
    *,
    malformed: bool,
    kind: str,
    valid_from: datetime | None,
    unsupported: bool = False,
    details: tuple[tuple[str, str | None], ...] = (),
) -> Reading:
    if value is not None:
        status = ValueStatus.REPORTED
    elif malformed:
        status = ValueStatus.INVALID
    elif unsupported:
        status = ValueStatus.NOT_SUPPORTED
    else:
        status = ValueStatus.NOT_REPORTED
    return Reading(
        status=status,
        value=value,
        kind=kind,
        valid_from=valid_from,
        details=details if value is not None else tuple((k, None) for k, _ in details),
    )


def _weather(
    weather: WeatherData | None, received_at: datetime | None, moment: _Moment
) -> dict[str, Reading]:
    in_use = weather_in_use(weather, received_at, now=moment.now, policy=moment.policy)
    if weather is None or in_use is None:
        status = moment.unusable(None if weather is None else received_at)
        return dict.fromkeys(WEATHER_KEYS, Reading(status=status))
    moment.changes += [in_use.expires_at, in_use.reading_until]
    for entry in weather.hourly:
        if entry.time is not None:
            moment.changes += [entry.time, entry.time + HOUR]

    reading, hour = in_use.reading, in_use.hour
    now_kind = ESTIMATE if in_use.is_current else FORECAST
    now_from = in_use.retrieved_at if in_use.is_current else _time(hour)

    def present(
        member: str, value_fn: Callable[[WeatherReading], float | None]
    ) -> Reading:
        """Return a value of the reading that stands for the present."""
        return _number(
            None if reading is None else value_fn(reading),
            malformed=reading is not None and member in reading.malformed,
            kind=now_kind,
            valid_from=now_from,
        )

    def hourly(
        member: str,
        value_fn: Callable[[WeatherReading], float | None],
        *,
        unsupported: bool = False,
    ) -> Reading:
        """Return a value that is only forecast per hour, for the present hour."""
        return _number(
            None if hour is None else value_fn(hour),
            malformed=hour is not None and member in hour.malformed,
            kind=FORECAST,
            valid_from=_time(hour),
            unsupported=unsupported,
        )

    def either(
        member: str, value_fn: Callable[[WeatherReading], float | None]
    ) -> Reading:
        """Return the present value where there is one, else the hour's."""
        if reading is not None and value_fn(reading) is not None:
            return present(member, value_fn)
        return hourly(member, value_fn)

    def within(found: Reading, highest: float) -> Reading:
        """Return a reading whose value, if beyond `highest`, is invalid."""
        if isinstance(found.value, float) and found.value > highest:
            return Reading(
                status=ValueStatus.INVALID, kind=found.kind, valid_from=found.valid_from
            )
        return found

    def judged(quantity: Quantity, value: float | None) -> Reading:
        """Return a value the rules' own bounds apply to."""
        return _number(
            plausible(quantity, value),
            malformed=value is not None,
            kind=FORECAST,
            valid_from=_time(hour),
        )

    return {
        "apparent_temperature": present(
            "feelsLike", lambda entry: entry.apparent_temperature
        ),
        "wind_direction": present("windDirection", lambda entry: entry.wind_bearing),
        "dew_point": either("dewPoint", lambda entry: entry.dew_point),
        "visibility": within(
            either("visibility", lambda entry: entry.visibility), _VISIBILITY_HIGHEST
        ),
        "precipitation_probability": judged(
            Quantity.PRECIPITATION_PROBABILITY,
            None if hour is None else hour.precipitation_probability,
        ),
        "precipitation": judged(
            Quantity.PRECIPITATION_AMOUNT,
            None if hour is None else hour.precipitation_amount,
        ),
        "solar_radiation": hourly(
            "solarRadiation",
            lambda entry: entry.solar_radiation,
            unsupported=weather.supports_solar_radiation is False,
        ),
    }


def _time(hour: WeatherReading | None) -> datetime | None:
    return None if hour is None else hour.time


def _bounded(value: float | None, highest: float) -> tuple[float | None, bool]:
    """Return a value within its bounds, and whether one was there that is not."""
    if value is None:
        return None, False
    usable = math.isfinite(value) and 0.0 <= value <= highest
    return (value, False) if usable else (None, True)


def _today(
    environment: EnvironmentData, zone: tzinfo | None, now: datetime
) -> tuple[date | None, tzinfo | None]:
    """Return the calendar day at the location and the zone it is counted in."""
    zone = location_zone(zone, environment.utc_offset_seconds)
    return (None if zone is None else now.astimezone(zone).date()), zone


def _environment(
    environment: EnvironmentData | None,
    received_at: datetime | None,
    zone: tzinfo | None,
    moment: _Moment,
) -> dict[str, Reading]:
    now, changes = moment.now, moment.changes
    air = air_quality_in_use(environment, received_at, now=now, policy=moment.policy)
    if environment is None or air is None:
        status = moment.unusable(
            None
            if environment is None or received_at is None
            else min(environment.fetched_at, received_at)
        )
        return dict.fromkeys(ENVIRONMENT_KEYS, Reading(status=status))
    hour, expires_at = air
    changes.append(expires_at)
    entries = [*environment.hourly]
    if environment.current is not None:
        entries.append(environment.current)
    for entry in entries:
        changes += [entry.time, entry.time + HOUR]
    valid_from = None if hour is None else hour.time
    malformed: frozenset[str] = frozenset() if hour is None else hour.malformed

    def value(
        member: str,
        value_fn: Callable[[AirQualityReading], float | None],
        *,
        highest: float | None = None,
        details: tuple[tuple[str, str | None], ...] = (),
        unsupported: bool = False,
    ) -> Reading:
        found = None if hour is None else value_fn(hour)
        beyond = False
        if highest is not None:
            found, beyond = _bounded(found, highest)
        return _number(
            found,
            malformed=beyond or member in malformed,
            kind=FORECAST,
            valid_from=valid_from,
            details=details,
            unsupported=unsupported,
        )

    def of(value_fn: Callable[[AirQualityReading], str | None]) -> str | None:
        return None if hour is None else code(value_fn(hour))

    today, zone = _today(environment, zone, now)
    if today is not None and zone is not None:
        changes.append(datetime.combine(today + _DAY, time(), zone).astimezone(UTC))
    day = next((day for day in environment.pollen_days if day.date == today), None)
    levels = None if day is None else day.levels
    no_pollen_here = environment.pollen_status == SECTION_UNAVAILABLE
    readings = {
        "european_aqi": value(
            "europeanAqi",
            lambda entry: entry.european_aqi,
            highest=_INDEX_HIGHEST,
            details=(
                ("category", of(lambda entry: entry.european_aqi_category)),
                ("main_pollutant", of(lambda entry: entry.european_aqi_main_pollutant)),
            ),
        ),
        "us_aqi": value(
            "usAqi",
            lambda entry: entry.us_aqi,
            details=(("category", of(lambda entry: entry.us_aqi_category)),),
        ),
        "nitrogen_dioxide": value("nitrogenDioxide", lambda e: e.nitrogen_dioxide),
        "ozone": value("ozone", lambda entry: entry.ozone),
        "sulphur_dioxide": value("sulphurDioxide", lambda e: e.sulphur_dioxide),
        "carbon_monoxide": value("carbonMonoxide", lambda e: e.carbon_monoxide),
        "dust": value("dust", lambda entry: entry.dust),
        "uv_index": value(
            "uvIndex",
            lambda entry: entry.uv_index,
            highest=_UV_INDEX_HIGHEST,
            details=(("category", of(lambda entry: entry.uv_category)),),
        ),
        "uv_index_clear_sky": value(
            "uvIndexClearSky", lambda entry: entry.uv_index_clear_sky
        ),
    }
    for index, kind in enumerate(POLLEN_TYPES):
        details: tuple[tuple[str, str | None], ...] = ()
        if kind in LEVELLED_POLLEN:
            details = (("level", None if levels is None else code(levels[index])),)
        reading = value(
            f"pollen.{kind}",
            lambda entry, index=index: entry.pollen[index],  # type: ignore[misc]
            unsupported=no_pollen_here,
        )
        # A level belongs to the day, so it is told also without a value
        # for the hour.
        readings[f"pollen_{kind}"] = Reading(
            status=reading.status,
            value=reading.value,
            kind=reading.kind,
            valid_from=reading.valid_from,
            details=details,
        )
    level = _pollen_level(day, no_pollen_here=no_pollen_here)
    readings["pollen_level"] = Reading(
        status=level.status,
        value=level.value,
        kind=FORECAST,
        valid_from=(
            None
            if today is None or zone is None
            else datetime.combine(today, time(), zone).astimezone(UTC)
        ),
        details=level.details,
    )
    return readings


def _pollen_level(day: PollenDay | None, *, no_pollen_here: bool) -> Reading:
    """Return the level of a day, with the level of each type that has one.

    The level of the day is the highest of the five types that have levels.
    It is only told when it is certain: from all five, or from one that is
    the highest there is, which nothing that is missing could exceed. From
    fewer it is left open, so that "none" is never said of types of which
    nothing is known. Olive has no level, and a type that is added one day
    is not counted before it is known here what it means.
    """
    known: dict[str, str] = {}
    malformed: frozenset[str] = frozenset()
    if day is not None:
        known = {
            kind: level
            for kind, level in zip(POLLEN_TYPES, day.levels, strict=True)
            if kind in LEVELLED_POLLEN and level is not None
        }
        malformed = day.malformed.intersection(LEVELLED_POLLEN)
    details = tuple((kind, code(known.get(kind))) for kind in LEVELLED_POLLEN)
    highest = max(known.values(), key=POLLEN_LEVELS.index, default=None)
    if highest is not None and (
        len(known) == len(LEVELLED_POLLEN) or highest == POLLEN_LEVELS[-1]
    ):
        return Reading(
            status=ValueStatus.REPORTED, value=code(highest), details=details
        )
    if malformed:
        status = ValueStatus.INVALID
    elif no_pollen_here and not known:
        # The answer says it has no pollen here, and has none.
        status = ValueStatus.NOT_SUPPORTED
    else:
        status = ValueStatus.NOT_REPORTED
    return Reading(status=status, details=details)


def build_readings(
    *,
    now: datetime,
    outdoor: OutdoorData,
    zone: tzinfo | None = None,
    policy: FreshnessPolicy = DEFAULT_POLICY,
) -> Readings:
    """Return every further value at `now`.

    `zone` is the time zone the environment answer names, when it could be
    found; without it the answer's offset from UTC says which day it is.
    """
    moment = _Moment(now.astimezone(UTC), policy)
    values = {
        **_weather(outdoor.weather, outdoor.weather_received_at, moment),
        **_environment(
            outdoor.environment, outdoor.environment_received_at, zone, moment
        ),
    }
    return Readings(
        values=values,
        next_change_at=min(
            (
                change
                for change in moment.changes
                if change is not None and change > moment.now
            ),
            default=None,
        ),
    )
