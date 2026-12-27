"""What the weather entity shows: present conditions and the forecasts.

Plain Python: nothing here is imported from Home Assistant. The view is built
from the answers that are already here, for one moment, and asks for nothing.

Times and intervals
-------------------
An hourly entry describes the hour that starts at its time. SkyLuma has
already arranged the provider's values that way: precipitation, its
probability and the gust are those of that whole hour, the other values and
the condition are those at its start. Nothing is shifted here.

A daily entry is a calendar day at the location. Its time is that day's noon
there, which falls on the same date in every time zone up to twelve hours
away, so that an installation elsewhere shows the day the provider means.

Freshness
---------
The weather answer is used as long as the snapshot uses it: its current
conditions for an hour, then the forecast hour that contains the present,
and nothing once the answer is six hours old. Dew point and visibility are
only forecast per hour, so they always come from the present hour. The UV
index comes from the air-quality answer and is used as long as that one
is, two hours. Either answer failing leaves what the other gives untouched.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta, timezone, tzinfo

from .conditions import condition
from .context import (
    DEFAULT_POLICY,
    HOUR,
    FreshnessPolicy,
    Measurement,
    OutdoorConditions,
    OutdoorData,
    Quantity,
    air_quality_in_use,
    plausible,
    weather_in_use,
)
from .models import (
    LARGEST_UTC_OFFSET,
    MIDNIGHT_SUN,
    POLAR_NIGHT,
    DailyForecast,
    Daylight,
    EnvironmentData,
    WeatherData,
    WeatherReading,
)

DAY = timedelta(days=1)
_NOON = time(12)
_UV_INDEX_HIGHEST = 30.0


@dataclass(frozen=True, slots=True, kw_only=True)
class CurrentWeather:
    """The weather now: °C, %, hPa, m/s, degrees and metres."""

    condition: str | None
    temperature: float | None
    apparent_temperature: float | None
    humidity: float | None
    pressure: float | None
    wind_speed: float | None
    wind_gusts: float | None
    wind_bearing: float | None
    dew_point: float | None
    visibility: float | None
    uv_index: float | None


@dataclass(frozen=True, slots=True, kw_only=True)
class HourForecast:
    """The forecast for the hour that starts at `time`."""

    time: datetime
    condition: str | None
    temperature: float
    apparent_temperature: float | None
    dew_point: float | None
    humidity: float | None
    pressure: float | None
    # The whole hour's total in mm, its chance in % and its strongest gust.
    precipitation: float | None
    precipitation_probability: float | None
    wind_gusts: float | None
    wind_speed: float | None
    wind_bearing: float | None
    uv_index: float | None


@dataclass(frozen=True, slots=True, kw_only=True)
class DayForecast:
    """The forecast for one calendar day at the location."""

    date: date
    # Noon of that day at the location.
    time: datetime
    condition: str | None
    temperature_max: float
    temperature_min: float
    precipitation: float | None
    precipitation_probability: float | None
    wind_speed: float | None
    wind_gusts: float | None
    uv_index: float | None


@dataclass(frozen=True, slots=True, kw_only=True)
class WeatherView:
    """Everything the weather entity shows at one moment."""

    # False when there is no weather answer that may still be used.
    available: bool = False
    provider: str | None = None
    current: CurrentWeather | None = None
    hourly: tuple[HourForecast, ...] = ()
    daily: tuple[DayForecast, ...] = ()
    # Whether any UV index from the air-quality answer is shown.
    has_uv: bool = False
    # The earliest moment at which this view stops describing the present
    # even if no new data arrives. None when nothing in it can change.
    next_change_at: datetime | None = None


def location_zone(zone: tzinfo | None, utc_offset_seconds: int | None) -> tzinfo | None:
    """Return the time zone to count a location's days in.

    `zone` is the zone the answer names, when it could be found. Without it
    the answer's offset from UTC stands in, which is right for the present
    but knows nothing of a change to or from summer time.
    """
    if zone is not None:
        return zone
    # Checked as a number: a timedelta cannot hold every integer.
    if utc_offset_seconds is None or abs(utc_offset_seconds) > LARGEST_UTC_OFFSET:
        return None
    return timezone(timedelta(seconds=utc_offset_seconds))


def _sun_times(weather: WeatherData, zone: tzinfo | None) -> tuple[Daylight, ...]:
    """Return the days whose sun times are known, the current day included."""
    days = weather.daylight
    if weather.sunrise is None or weather.sunset is None:
        return days
    # Without a zone the date is never looked at, only the two times.
    today = weather.sunrise.astimezone(zone or UTC).date()
    if any(day.date == today for day in days):
        return days
    return (
        *days,
        Daylight(
            date=today, sunrise=weather.sunrise, sunset=weather.sunset, polar=None
        ),
    )


def is_daytime(
    at: datetime, days: Iterable[Daylight], zone: tzinfo | None
) -> bool | None:
    """Return whether the sun is up at the location at a moment.

    None when the answer does not settle it: there are no sun times for that
    day, or the location's time zone is unknown and no day's sunrise and
    sunset enclose the moment.
    """
    days = tuple(days)
    for day in days:
        if (
            day.sunrise is not None
            and day.sunset is not None
            and day.sunrise <= at < day.sunset
        ):
            return True
    if zone is None:
        return None
    local = at.astimezone(zone).date()
    for day in days:
        if day.date != local:
            continue
        if day.polar == MIDNIGHT_SUN:
            return True
        if day.polar == POLAR_NIGHT:
            return False
        if day.sunrise is not None and day.sunset is not None:
            # Before that day's sunrise or after its sunset.
            return False
    return None


def _fresh(measurement: Measurement) -> float | None:
    return measurement.value if measurement.is_fresh else None


def _uv(value: float | None) -> float | None:
    return value if value is not None and value <= _UV_INDEX_HIGHEST else None


def _same_days(weather: WeatherData, environment: EnvironmentData) -> bool:
    """Return whether both answers count their calendar days alike."""
    if weather.timezone is not None and weather.timezone == environment.timezone:
        return True
    return (
        weather.utc_offset_seconds is not None
        and weather.utc_offset_seconds == environment.utc_offset_seconds
    )


def _hours(
    weather: WeatherData,
    now: datetime,
    days: tuple[Daylight, ...],
    zone: tzinfo | None,
    uv_at: dict[datetime, float],
) -> tuple[HourForecast, ...]:
    found: dict[datetime, HourForecast] = {}
    for hour in weather.hourly:
        temperature = plausible(Quantity.TEMPERATURE, hour.temperature)
        if (
            hour.time is None
            or hour.time in found
            or hour.time + HOUR <= now
            # An hour without a temperature is not a forecast worth showing.
            or temperature is None
        ):
            continue
        found[hour.time] = HourForecast(
            time=hour.time,
            condition=condition(
                weather.provider,
                hour.icon,
                hour.condition_id,
                daytime=is_daytime(hour.time, days, zone),
            ),
            temperature=temperature,
            apparent_temperature=hour.apparent_temperature,
            dew_point=hour.dew_point,
            humidity=plausible(Quantity.HUMIDITY, hour.humidity),
            pressure=plausible(Quantity.PRESSURE, hour.pressure),
            precipitation=plausible(
                Quantity.PRECIPITATION_AMOUNT, hour.precipitation_amount
            ),
            precipitation_probability=plausible(
                Quantity.PRECIPITATION_PROBABILITY, hour.precipitation_probability
            ),
            wind_gusts=plausible(Quantity.WIND_SPEED, hour.wind_gusts),
            wind_speed=plausible(Quantity.WIND_SPEED, hour.wind_speed),
            wind_bearing=hour.wind_bearing,
            uv_index=uv_at.get(hour.time),
        )
    return tuple(found[moment] for moment in sorted(found))


def _day(
    weather: WeatherData, day: DailyForecast, zone: tzinfo, uv_index: float | None
) -> DayForecast | None:
    low = plausible(Quantity.TEMPERATURE, day.temperature_min)
    high = plausible(Quantity.TEMPERATURE, day.temperature_max)
    if low is None or high is None:
        return None
    return DayForecast(
        date=day.date,
        time=datetime.combine(day.date, _NOON, zone).astimezone(UTC),
        # The picture of a day shows the day, unless the sun never rises.
        condition=condition(
            weather.provider,
            day.icon,
            day.condition_id,
            daytime=day.polar != POLAR_NIGHT,
            whole_day=True,
        ),
        temperature_max=high,
        temperature_min=low,
        precipitation=plausible(Quantity.PRECIPITATION_AMOUNT, day.precipitation),
        precipitation_probability=plausible(
            Quantity.PRECIPITATION_PROBABILITY, day.precipitation_probability
        ),
        wind_speed=plausible(Quantity.WIND_SPEED, day.wind_speed),
        wind_gusts=plausible(Quantity.WIND_SPEED, day.wind_gusts),
        uv_index=uv_index,
    )


def _days(
    weather: WeatherData,
    now: datetime,
    zone: tzinfo | None,
    uv_on: dict[date, float],
) -> tuple[DayForecast, ...]:
    if zone is None:
        # Without the location's time zone there is no telling when its
        # days begin, nor which of them is today.
        return ()
    today = now.astimezone(zone).date()
    found: dict[date, DayForecast] = {}
    for day in weather.daily:
        if day.date < today or day.date in found:
            continue
        if (forecast := _day(weather, day, zone, uv_on.get(day.date))) is not None:
            found[day.date] = forecast
    return tuple(found[day] for day in sorted(found))


@dataclass(slots=True)
class _UvIndices:
    """The UV index of the air-quality answer, as far as it may be used."""

    now: float | None
    # By the start of the hour, and by the calendar day at the location.
    at: dict[datetime, float]
    on: dict[date, float]
    # The moments at which any of this stops being so.
    changes: list[datetime | None]


def _uv_indices(
    outdoor: OutdoorData, weather: WeatherData, now: datetime, policy: FreshnessPolicy
) -> _UvIndices:
    uv = _UvIndices(None, {}, {}, [])
    environment = outdoor.environment
    air = air_quality_in_use(
        environment, outdoor.environment_received_at, now=now, policy=policy
    )
    if environment is None or air is None:
        return uv
    covering, expires_at = air
    uv.changes.append(expires_at)
    hours = [*environment.hourly]
    if environment.current is not None:
        hours.append(environment.current)
    for hour in hours:
        uv.changes += [hour.time, hour.time + HOUR]
        if (uv_index := _uv(hour.uv_index)) is not None:
            uv.at.setdefault(hour.time, uv_index)
    if covering is not None:
        uv.now = _uv(covering.uv_index)
    # A day's highest value only belongs to the weather's day of the same
    # date when both answers draw their days alike.
    if _same_days(weather, environment):
        for day in environment.uv_days:
            if (uv_index := _uv(day.uv_index_max)) is not None:
                uv.on.setdefault(day.date, uv_index)
    return uv


def build_weather_view(
    *,
    now: datetime,
    outdoor: OutdoorData,
    conditions: OutdoorConditions,
    zone: tzinfo | None = None,
    policy: FreshnessPolicy = DEFAULT_POLICY,
) -> WeatherView:
    """Return what the weather entity shows at `now`.

    `conditions` are the outdoor values of the snapshot of the same moment,
    so that the entity and the sensors never disagree. `zone` is the time
    zone the weather answer names, when it could be found.
    """
    now = now.astimezone(UTC)
    weather = outdoor.weather
    in_use = weather_in_use(
        weather, outdoor.weather_received_at, now=now, policy=policy
    )
    if weather is None or in_use is None:
        return WeatherView()

    zone = location_zone(zone, weather.utc_offset_seconds)
    days = _sun_times(weather, zone)
    changes: list[datetime | None] = [in_use.expires_at, in_use.reading_until]

    uv = _uv_indices(outdoor, weather, now, policy)
    changes += uv.changes

    current = None
    if (reading := in_use.reading) is not None:
        current = _current(
            weather,
            reading,
            in_use.hour,
            conditions,
            daytime=is_daytime(now, days, zone),
            uv_index=uv.now,
        )
    hourly = _hours(weather, now, days, zone, uv.at)
    daily = _days(weather, now, zone, uv.on)

    for hour in weather.hourly:
        if hour.time is not None:
            changes += [hour.time, hour.time + HOUR]
    for day in days:
        changes += [day.sunrise, day.sunset]
    if zone is not None:
        tomorrow = now.astimezone(zone).date() + DAY
        changes.append(datetime.combine(tomorrow, time(), zone).astimezone(UTC))

    return WeatherView(
        available=True,
        provider=weather.provider,
        current=current,
        hourly=hourly,
        daily=daily,
        has_uv=(
            (current is not None and current.uv_index is not None)
            or any(hour.uv_index is not None for hour in hourly)
            or any(day.uv_index is not None for day in daily)
        ),
        next_change_at=min(
            (moment for moment in changes if moment is not None and moment > now),
            default=None,
        ),
    )


def _current(  # noqa: PLR0913 - the parts of one moment
    weather: WeatherData,
    reading: WeatherReading,
    hour: WeatherReading | None,
    conditions: OutdoorConditions,
    *,
    daytime: bool | None,
    uv_index: float | None,
) -> CurrentWeather:
    return CurrentWeather(
        condition=condition(
            weather.provider, reading.icon, reading.condition_id, daytime=daytime
        ),
        temperature=_fresh(conditions.temperature),
        apparent_temperature=reading.apparent_temperature,
        humidity=_fresh(conditions.humidity),
        pressure=_fresh(conditions.pressure),
        wind_speed=_fresh(conditions.wind_speed),
        wind_gusts=_fresh(conditions.wind_gusts),
        wind_bearing=reading.wind_bearing,
        # The current conditions have neither of the two; the forecast for
        # the start of the present hour has.
        dew_point=_or_hourly(reading.dew_point, hour, lambda hour: hour.dew_point),
        visibility=_or_hourly(reading.visibility, hour, lambda hour: hour.visibility),
        uv_index=uv_index,
    )


def _or_hourly(
    value: float | None,
    hour: WeatherReading | None,
    value_fn: Callable[[WeatherReading], float | None],
) -> float | None:
    return value_fn(hour) if value is None and hour is not None else value
