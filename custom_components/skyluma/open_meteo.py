"""Weather and air quality straight from Open-Meteo.

A second source beside the SkyLuma server, with the same two operations.
An Open-Meteo answer is first put into the form the server gives it, by the
rules the server uses, and then read by the same parser, so everything after
the client is the same for both sources. The rules:

- An hour stands for the hour that starts at its time. Open-Meteo gives
  precipitation, its probability, the strongest gust and the radiation for
  the hour that ends at a time, so those are taken from the entry one hour
  on. The weather code looks back for precipitation and not for sky and fog,
  so it is chosen from both entries.
- Air quality has no `current` of its own: the present is the hour that
  contains it, and hours that are over are left out.
- Categories, the leading pollutant, the day's highest UV index and the
  pollen levels are worked out here. A day counts only when every one of
  its hours is there.

Plain Python: nothing here is imported from Home Assistant.
"""

import asyncio
from collections.abc import Callable
from datetime import UTC, date, datetime, time, timedelta, timezone, tzinfo
from decimal import Decimal
from fractions import Fraction
import math
from typing import Any, Final
from zoneinfo import ZoneInfo

from aiohttp import ClientSession

from .api import SkyLumaResponseError, async_get_json
from .conditions import OPEN_METEO
from .models import (
    EUROPEAN_AQI_CATEGORIES,
    LARGEST_UTC_OFFSET,
    MAIN_POLLUTANTS,
    MIDNIGHT_SUN,
    POLAR_NIGHT,
    POLLEN_LEVELS,
    POLLEN_TYPES,
    SECTION_STATUSES,
    US_AQI_CATEGORIES,
    UV_CATEGORIES,
    EnvironmentData,
    InvalidResponseError,
    WeatherData,
)

FORECAST_URL: Final = "https://api.open-meteo.com/v1/forecast"
AIR_QUALITY_URL: Final = "https://air-quality-api.open-meteo.com/v1/air-quality"

# Only what the entities show. Open-Meteo counts a request by its variables.
WEATHER_CURRENT: Final = (
    "temperature_2m",
    "relative_humidity_2m",
    "apparent_temperature",
    "weather_code",
    "wind_speed_10m",
    "wind_gusts_10m",
    "wind_direction_10m",
    "pressure_msl",
)
WEATHER_HOURLY: Final = (
    "temperature_2m",
    "apparent_temperature",
    "precipitation_probability",
    "precipitation",
    "wind_speed_10m",
    "wind_gusts_10m",
    "wind_direction_10m",
    "relative_humidity_2m",
    "pressure_msl",
    "weather_code",
    "visibility",
    "dew_point_2m",
    "shortwave_radiation",
)
WEATHER_DAILY: Final = (
    "weather_code",
    "temperature_2m_max",
    "temperature_2m_min",
    "sunrise",
    "sunset",
    "precipitation_probability_max",
    "precipitation_sum",
    "wind_speed_10m_max",
    "wind_gusts_10m_max",
)
# The hours shown, and one more that ends the last of them.
HOURLY_HOURS: Final = 48

_CONCENTRATION: Final = frozenset({"μg/m³", "µg/m³"})
_GRAINS: Final = frozenset({"grains/m³"})
_INDEX: Final = frozenset({"", "Index"})
# Each variable of the air-quality request, the name it has in an hour, and
# the units it may come in.
AIR_QUALITY_HOURLY: Final = (
    ("european_aqi", "europeanAqi", frozenset({"EAQI"})),
    ("us_aqi", "usAqi", frozenset({"USAQI"})),
    ("pm2_5", "pm25", _CONCENTRATION),
    ("pm10", "pm10", _CONCENTRATION),
    ("nitrogen_dioxide", "nitrogenDioxide", _CONCENTRATION),
    ("ozone", "ozone", _CONCENTRATION),
    ("sulphur_dioxide", "sulphurDioxide", _CONCENTRATION),
    ("carbon_monoxide", "carbonMonoxide", _CONCENTRATION),
    ("dust", "dust", _CONCENTRATION),
    ("uv_index", "uvIndex", _INDEX),
    ("uv_index_clear_sky", "uvIndexClearSky", _INDEX),
    *((f"{kind}_pollen", kind, _GRAINS) for kind in POLLEN_TYPES),
)
AIR_QUALITY_DAYS: Final = 5
# Seven days of hours and one for a clock change.
_MOST_HOURS: Final = 7 * 24 + 1
_EARLIEST_HOUR: Final = 946_684_800  # 2000-01-01
_LATEST_HOUR: Final = 7_258_118_400  # 2200-01-01
# The hours ahead that are passed on, and those that say what is available.
_HOURS_AHEAD: Final = 120
_AVAILABILITY_HOURS: Final = 24
_HOUR: Final = timedelta(hours=1)

_AIR_QUALITY_VALUES: Final = (
    "europeanAqi",
    "usAqi",
    "pm25",
    "pm10",
    "nitrogenDioxide",
    "ozone",
    "sulphurDioxide",
    "carbonMonoxide",
    "dust",
)
_UV_VALUES: Final = ("uvIndex", "uvIndexClearSky")

# Clear sky to overcast and fog are the state at an entry's own time; the
# others are what fell in the hour before it.
_SKY_OR_FOG: Final = frozenset({0, 1, 2, 3, 45, 48})
_PRECIPITATION: Final = frozenset(
    {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 71, 73, 75, 77}
    | {80, 81, 82, 85, 86, 95, 96, 97, 99}
)

# Concentrations (μg/m³) at the European index's 0, 20, 40, 60, 80 and 100,
# in the order of MAIN_POLLUTANTS and with the names an hour has for them.
_EUROPEAN_THRESHOLDS: Final = (
    ("pm25", (0, 5, 15, 50, 90, 140)),
    ("pm10", (0, 15, 45, 120, 195, 270)),
    ("nitrogenDioxide", (0, 10, 25, 60, 100, 150)),
    ("ozone", (0, 60, 100, 120, 160, 180)),
    ("sulphurDioxide", (0, 20, 40, 125, 190, 275)),
)
# Sub-indices closer than this cannot be ranked.
_MAIN_POLLUTANT_MARGIN: Final = 1.0
# The lowest whole daily mean (grains/m³) of moderate, high and very high,
# MeteoSwiss's classes of January 2024. Low starts at 1; olive has none.
_POLLEN_CLASSES: Final = {
    "alder": (11, 70, 250),
    "birch": (11, 70, 300),
    "grass": (20, 50, 150),
    "mugwort": (6, 15, 50),
    "ragweed": (6, 11, 40),
}


def _half_up(value: float) -> int:
    """Round as the server does: a half goes up, not to the even number."""
    return math.floor(value + 0.5)


def _number(value: Any) -> float | None:
    """Return a number an answer gave, or None for anything else."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        # A whole number too large for anything that is measured.
        return None
    return number if math.isfinite(number) else None


def _whole(value: Any) -> int | None:
    number = _number(value)
    return None if number is None or number != math.floor(number) else int(number)


def _non_negative(value: Any) -> float | None:
    number = _number(value)
    return None if number is None or number < 0 else number


def _at(values: Any, index: int | None) -> Any:
    """Return one entry of an array, or None where there is none."""
    if index is None or not isinstance(values, list) or index >= len(values):
        return None
    return values[index]


def _instant(seconds: Any) -> datetime | None:
    """Return the moment a Unix time stands for, if it is a plausible one."""
    whole = _whole(seconds)
    if whole is None or not _EARLIEST_HOUR <= whole <= _LATEST_HOUR:
        return None
    return datetime.fromtimestamp(whole, UTC)


def _stamp(moment: datetime | None) -> str | None:
    return None if moment is None else moment.isoformat()


def _zone(name: Any) -> tzinfo | None:
    if not isinstance(name, str) or not name.strip():
        return None
    try:
        return ZoneInfo(name)
    except KeyError, ValueError, OSError:
        return None


def _offset(seconds: Any) -> tzinfo | None:
    whole = _whole(seconds)
    if whole is None or abs(whole) > LARGEST_UTC_OFFSET:
        return None
    return timezone(timedelta(seconds=whole))


def _start_of_day(day: date, zone: tzinfo) -> datetime:
    """Return the first moment of a calendar day in a zone."""
    return datetime.combine(day, time.min, zone).astimezone(UTC)


# --- Weather ------------------------------------------------------------------


def _hourly_code(at_start: int | None, at_end: int | None) -> int | None:
    """Return the code of the hour between two entries, if they tell it."""
    if at_end in _PRECIPITATION:
        return at_end
    if at_start in _SKY_OR_FOG:
        return at_start
    if at_start in _PRECIPITATION and at_end in _SKY_OR_FOG:
        return at_end
    return None


def _icon(code: Any) -> str | None:
    whole = _whole(code)
    return None if whole is None else str(whole)


def _hours(hourly: Any) -> list[dict[str, Any]]:
    if not isinstance(hourly, dict) or not isinstance(hourly.get("time"), list):
        return []
    times = [_whole(value) for value in hourly["time"]]
    index_at: dict[int, int] = {}
    for index, seconds in enumerate(times):
        if seconds is not None:
            index_at.setdefault(seconds, index)
    hours = []
    for index, seconds in enumerate(times):
        if seconds is None or (start := _instant(seconds)) is None:
            continue
        # The entry that ends this hour.
        end = index_at.get(seconds + 3600)
        code = _hourly_code(
            _whole(_at(hourly.get("weather_code"), index)),
            _whole(_at(hourly.get("weather_code"), end)),
        )
        hours.append(
            {
                "time": start.isoformat(),
                "temperature": _at(hourly.get("temperature_2m"), index),
                "feelsLike": _at(hourly.get("apparent_temperature"), index),
                "precipitationProbability": _at(
                    hourly.get("precipitation_probability"), end
                ),
                "precipitationAmount": _at(hourly.get("precipitation"), end),
                "windSpeed": _at(hourly.get("wind_speed_10m"), index),
                "windGusts": _at(hourly.get("wind_gusts_10m"), end),
                "windDirection": _at(hourly.get("wind_direction_10m"), index),
                "humidity": _at(hourly.get("relative_humidity_2m"), index),
                "pressure": _at(hourly.get("pressure_msl"), index),
                "icon": None if code is None else str(code),
                "visibility": _at(hourly.get("visibility"), index),
                "dewPoint": _at(hourly.get("dew_point_2m"), index),
                "solarRadiation": _at(hourly.get("shortwave_radiation"), end),
            }
        )
    hours.sort(key=lambda hour: hour["time"])
    return hours[:HOURLY_HOURS]


def _daily_date(value: Any, zone_name: Any, offset: Any) -> date | None:
    """Return the calendar day of a daily entry.

    Open-Meteo draws its days with the offset from UTC at the time of the
    request and ignores clock changes within the forecast, so a day's time is
    its midnight at that offset, not by the zone's own rules.
    """
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None
    if (moment := _instant(value)) is None:
        return None
    if not isinstance(zone_name, str) or not zone_name.strip():
        raise InvalidResponseError("timezone is missing")
    days = _zone(zone_name) if offset is None else _offset(offset)
    return None if days is None else moment.astimezone(days).date()


def _sun(daily: dict[str, Any], index: int, day: date, zone: tzinfo | None) -> Any:
    """Return sunrise and sunset of a day, or that it has neither."""
    sunrise = _instant(_at(daily.get("sunrise"), index))
    sunset = _instant(_at(daily.get("sunset"), index))
    polar = None
    if sunrise is not None and sunset is not None:
        # Open-Meteo marks a polar night with both at the start of the day,
        # and midnight sun with the start of this day and of the next.
        if sunrise == sunset:
            polar = POLAR_NIGHT
        elif (
            zone is not None
            and sunrise == _start_of_day(day, zone)
            and sunset == _start_of_day(day + timedelta(days=1), zone)
        ):
            polar = MIDNIGHT_SUN
    return {
        "date": day.isoformat(),
        "sunrise": None if polar else _stamp(sunrise),
        "sunset": None if polar else _stamp(sunset),
        "polar": polar,
    }


def _percent(value: Any) -> int | None:
    whole = _whole(value)
    return None if whole is None or not 0 <= whole <= 100 else whole


def _days(
    daily: Any, zone_name: Any, offset: Any
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return the daily forecast and the sun times of every day."""
    if not isinstance(daily, dict) or not isinstance(daily.get("time"), list):
        return [], []
    zone = _zone(zone_name)
    needed = [
        daily.get(name)
        for name in ("temperature_2m_min", "temperature_2m_max", "weather_code")
    ]
    complete = min(
        len(values) if isinstance(values, list) else 0
        for values in (daily["time"], *needed)
    )
    forecast = []
    daylight = []
    for index, value in enumerate(daily["time"]):
        if (day := _daily_date(value, zone_name, offset)) is None:
            continue
        sun = _sun(daily, index, day, zone)
        if sun["polar"] or sun["sunrise"] or sun["sunset"]:
            daylight.append(sun)
        low, high, code = (_at(values, index) for values in needed)
        # A day without its temperatures or its code is left out; the sun
        # times of that day are kept.
        if index >= complete or low is None or high is None or code is None:
            continue
        forecast.append(
            {
                **sun,
                "minTemperature": low,
                "maxTemperature": high,
                "icon": _icon(code),
                "precipitationProbability": _percent(
                    _at(daily.get("precipitation_probability_max"), index)
                ),
                "precipitationSum": _non_negative(
                    _at(daily.get("precipitation_sum"), index)
                ),
                "windSpeedMax": _non_negative(
                    _at(daily.get("wind_speed_10m_max"), index)
                ),
                "windGustsMax": _non_negative(
                    _at(daily.get("wind_gusts_10m_max"), index)
                ),
            }
        )
    return forecast, daylight


def weather_answer(data: Any, latitude: float, longitude: float) -> dict[str, Any]:
    """Return an Open-Meteo forecast in the form the SkyLuma server gives it.

    Raises InvalidResponseError for an answer the server would turn down.
    """
    current = data.get("current") if isinstance(data, dict) else None
    if not isinstance(current, dict) or any(
        current.get(name) is None
        for name in (
            "temperature_2m",
            "apparent_temperature",
            "relative_humidity_2m",
            "weather_code",
        )
    ):
        raise InvalidResponseError("current weather is missing or incomplete")
    zone_name = data.get("timezone")
    forecast, daylight = _days(
        data.get("daily"), zone_name, data.get("utc_offset_seconds")
    )
    # Today's sun times, from the day the present lies in at the location.
    zone = _zone(zone_name)
    now = _instant(current.get("time"))
    today = None if now is None or zone is None else now.astimezone(zone).date()
    sun = next(
        (day for day in daylight if today and day["date"] == today.isoformat()), {}
    )
    return {
        "provider": OPEN_METEO,
        "location": {"latitude": latitude, "longitude": longitude},
        "current": {
            "temperature": current["temperature_2m"],
            "feelsLike": current["apparent_temperature"],
            "humidity": current["relative_humidity_2m"],
            "icon": _icon(current["weather_code"]),
            "windSpeed": current.get("wind_speed_10m"),
            "windGusts": current.get("wind_gusts_10m"),
            "windDirection": current.get("wind_direction_10m"),
            "pressure": current.get("pressure_msl"),
            "sunrise": sun.get("sunrise"),
            "sunset": sun.get("sunset"),
        },
        "hourly": _hours(data.get("hourly")),
        "daily": forecast,
        "daylight": daylight,
        "timezone": zone_name,
        "utcOffsetSeconds": data.get("utc_offset_seconds"),
        "capabilities": {"supportsSolarRadiation": True},
    }


# --- Air quality --------------------------------------------------------------


def _category(
    value: float | None, edges: tuple[float, ...], names: tuple[str, ...]
) -> str | None:
    """Return the class a value falls in; an edge belongs to the lower one."""
    if value is None:
        return None
    return names[sum(value > edge for edge in edges)]


def _sub_index(concentration: float, thresholds: tuple[int, ...]) -> float:
    """Return a pollutant's European index, linear between the thresholds."""
    for band in range(1, len(thresholds)):
        if concentration <= thresholds[band]:
            low, high = thresholds[band - 1], thresholds[band]
            return 20 * (band - 1) + 20 * (concentration - low) / (high - low)
    # Above the last threshold the slope of the last band goes on.
    low, high = thresholds[-2], thresholds[-1]
    return 100 + 20 * (concentration - high) / (high - low)


def _main_pollutant(hour: dict[str, Any]) -> str | None:
    """Return the pollutant that clearly leads the European index, if one does.

    Only when the index and all five concentrations are known, the highest
    sub-index is more than a point ahead of the next, and it agrees with the
    index Open-Meteo gives within a point.
    """
    index = hour["europeanAqi"]
    if index is None:
        return None
    main = None
    highest = second = -math.inf
    for (member, thresholds), name in zip(
        _EUROPEAN_THRESHOLDS, MAIN_POLLUTANTS, strict=True
    ):
        if (concentration := hour[member]) is None:
            return None
        found = _sub_index(concentration, thresholds)
        if found > highest:
            second, highest, main = highest, found, name
        elif found > second:
            second = found
    if (
        highest - second <= _MAIN_POLLUTANT_MARGIN
        or abs(highest - index) > _MAIN_POLLUTANT_MARGIN
    ):
        return None
    return main


def _uv_category(value: float | None) -> str | None:
    return (
        None
        if value is None
        else _category(_half_up(value), (2, 5, 7, 10), UV_CATEGORIES)
    )


def _air_quality_hours(data: Any) -> list[dict[str, Any]]:
    """Return every hour of an answer with its values, unknown ones as None."""
    hourly = data.get("hourly") if isinstance(data, dict) else None
    if not isinstance(hourly, dict):
        raise InvalidResponseError("hourly is missing")
    raw_times = hourly.get("time")
    if not isinstance(raw_times, list) or not 0 < len(raw_times) <= _MOST_HOURS:
        raise InvalidResponseError("hourly.time is missing or too long")
    times: list[datetime] = []
    for value in raw_times:
        moment = _instant(value)
        if moment is None or (times and moment <= times[-1]):
            raise InvalidResponseError("hourly.time is not a series of hours")
        times.append(moment)
    units = data.get("hourly_units")
    units = units if isinstance(units, dict) else {}
    hours: list[dict[str, Any]] = [{"time": moment, "pollen": {}} for moment in times]
    for name, member, accepted in AIR_QUALITY_HOURLY:
        values = hourly.get(name)
        if values is not None and not isinstance(values, list):
            raise InvalidResponseError(f"hourly.{name} is not a list")
        unit = units.get(name)
        # An array that is missing, has another length than the times, or
        # comes in another unit says nothing for any hour.
        if values is None or len(values) != len(times):
            values = [None] * len(times)
        if unit is not None and (not isinstance(unit, str) or unit not in accepted):
            values = [None] * len(times)
        for hour, found in zip(hours, values, strict=True):
            value = _non_negative(found)
            if member in POLLEN_TYPES:
                hour["pollen"][member] = value
            else:
                hour[member] = value
    for hour in hours:
        hour["europeanAqiCategory"] = _category(
            hour["europeanAqi"], (20, 40, 60, 80, 100), EUROPEAN_AQI_CATEGORIES
        )
        hour["europeanAqiMainPollutant"] = _main_pollutant(hour)
        us_aqi = hour["usAqi"]
        hour["usAqiCategory"] = (
            None
            if us_aqi is None
            else _category(
                _half_up(us_aqi), (50, 100, 150, 200, 300), US_AQI_CATEGORIES
            )
        )
        hour["uvCategory"] = _uv_category(hour["uvIndex"])
    return hours


def _status(
    window: list[dict[str, Any]], values: Callable[[dict[str, Any]], Any]
) -> str:
    """Say whether all, some or none of a window's values are known."""
    known = [value is not None for hour in window for value in values(hour)]
    available, partial, unavailable = SECTION_STATUSES
    if not any(known):
        return unavailable
    return available if all(known) else partial


def _pollen_level(kind: str, grains: list[float | None]) -> str | None:
    """Return a type's level from the exact mean of a day, a half rounded up."""
    classes = _POLLEN_CLASSES.get(kind)
    if classes is None or not grains or any(value is None for value in grains):
        return None
    # The decimal each value was written as, so that a mean of exactly 10.5
    # is 11 and not what binary fractions add up to.
    total = sum(Fraction(Decimal(repr(value))) for value in grains if value is not None)
    mean = math.floor(total / len(grains) + Fraction(1, 2))
    return POLLEN_LEVELS[(mean >= 1) + sum(mean >= edge for edge in classes)]


def _environment_days(
    hours: list[dict[str, Any]], zone: tzinfo, now: datetime
) -> list[dict[str, Any]]:
    today = now.astimezone(zone).date()
    by_date: dict[date, list[dict[str, Any]]] = {}
    for hour in hours:
        day = hour["time"].astimezone(zone).date()
        if day >= today:
            by_date.setdefault(day, []).append(hour)
    days = []
    for day, day_hours in by_date.items():
        # Every hour of the calendar day, from its first moment: 23, 24 or 25.
        start = _start_of_day(day, zone)
        end = _start_of_day(day + timedelta(days=1), zone)
        complete = [start + index * _HOUR for index in range(len(day_hours))] == [
            hour["time"] for hour in day_hours
        ] and start + len(day_hours) * _HOUR == end
        uv = [hour["uvIndex"] for hour in day_hours]
        days.append(
            {
                "date": day.isoformat(),
                "uvIndexMax": (
                    max(uv)
                    if complete and all(value is not None for value in uv)
                    else None
                ),
                "pollenLevel": {
                    kind: _pollen_level(
                        kind,
                        [hour["pollen"][kind] for hour in day_hours]
                        if complete
                        else [],
                    )
                    for kind in POLLEN_TYPES
                },
            }
        )
    return days


def environment_answer(
    data: Any, latitude: float, longitude: float, now: datetime
) -> dict[str, Any]:
    """Return an Open-Meteo air-quality answer in the SkyLuma server's form.

    `now` is the moment the answer arrived: it says which hour is the present
    one, and it is the time the forecast was obtained.
    Raises InvalidResponseError for an answer the server would turn down.
    """
    hours = _air_quality_hours(data)
    zone_name = data.get("timezone") if _zone(data.get("timezone")) else None
    offset = (
        data.get("utc_offset_seconds")
        if _offset(data.get("utc_offset_seconds"))
        else None
    )
    zone = _zone(zone_name) or _offset(offset)
    current = next(
        (hour for hour in hours if hour["time"] <= now < hour["time"] + _HOUR), None
    )
    ahead = [hour for hour in hours if hour["time"] + _HOUR > now][:_HOURS_AHEAD]
    window = ahead[:_AVAILABILITY_HOURS]
    days = [] if zone is None else _environment_days(hours, zone, now)

    def passed_on(hour: dict[str, Any]) -> dict[str, Any]:
        return {**hour, "time": hour["time"].isoformat()}

    return {
        "location": {"latitude": latitude, "longitude": longitude},
        "timezone": zone_name,
        "utcOffsetSeconds": offset,
        "fetchedAt": now.isoformat(),
        "availability": {
            "airQuality": {
                "status": _status(
                    window, lambda hour: [hour[name] for name in _AIR_QUALITY_VALUES]
                )
            },
            "uv": {
                "status": _status(
                    window, lambda hour: [hour[name] for name in _UV_VALUES]
                )
            },
            "pollen": {"status": _status(window, lambda hour: hour["pollen"].values())},
        },
        "current": None if current is None else passed_on(current),
        "hourly": [passed_on(hour) for hour in ahead],
        "daily": days,
    }


# --- Client -------------------------------------------------------------------


async def _in_executor[T](convert: Callable[[], T]) -> T:
    """Convert an answer off the event loop.

    Working out days needs the location's time zone, and looking one up
    reads a file.
    """
    return await asyncio.get_running_loop().run_in_executor(None, convert)


class OpenMeteoClient:
    """Read-only access to Open-Meteo, with the operations of SkyLumaClient."""

    def __init__(self, session: ClientSession) -> None:
        """Create a client that sends its requests through `session`."""
        self._session = session

    async def async_get_environment(
        self, latitude: float, longitude: float
    ) -> EnvironmentData:
        """Return the air-quality forecast for a location."""
        data = await async_get_json(
            self._session,
            AIR_QUALITY_URL,
            {
                "latitude": str(latitude),
                "longitude": str(longitude),
                "hourly": ",".join(name for name, _, _ in AIR_QUALITY_HOURLY),
                "timezone": "auto",
                "timeformat": "unixtime",
                "forecast_days": str(AIR_QUALITY_DAYS),
                "domains": "auto",
                "cell_selection": "nearest",
            },
            "Open-Meteo",
            "air quality",
        )
        now = datetime.now(UTC)
        try:
            return await _in_executor(
                lambda: EnvironmentData.from_api(
                    environment_answer(data, latitude, longitude, now)
                )
            )
        except InvalidResponseError as err:
            raise SkyLumaResponseError(f"Invalid air-quality answer: {err}") from err

    async def async_get_weather(self, latitude: float, longitude: float) -> WeatherData:
        """Return the weather forecast for a location."""
        data = await async_get_json(
            self._session,
            FORECAST_URL,
            {
                "latitude": str(latitude),
                "longitude": str(longitude),
                "current": ",".join(WEATHER_CURRENT),
                "hourly": ",".join(WEATHER_HOURLY),
                "daily": ",".join(WEATHER_DAILY),
                "timezone": "auto",
                "timeformat": "unixtime",
                "forecast_hours": str(HOURLY_HOURS + 1),
                "temperature_unit": "celsius",
                "precipitation_unit": "mm",
                "wind_speed_unit": "ms",
            },
            "Open-Meteo",
            "weather",
        )
        try:
            return await _in_executor(
                lambda: WeatherData.from_api(weather_answer(data, latitude, longitude))
            )
        except InvalidResponseError as err:
            raise SkyLumaResponseError(f"Invalid weather answer: {err}") from err
