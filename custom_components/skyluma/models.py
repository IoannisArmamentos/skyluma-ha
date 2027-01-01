"""Typed views of the SkyLuma API responses.

Only the members this integration uses are parsed. The API adds members over
time, so unknown ones are ignored.

The members the ventilation rules read are parsed strictly: an answer in
which one of them has the wrong type is rejected as a whole. Everything that
was added for the weather entity and the further sensors is optional. Such a
member that is missing or malformed is unknown (None), a malformed forecast
entry is left out, and neither changes what the rest of the answer means.

For the members a sensor of its own shows, a reading also remembers which of
them were there but could not be read (`malformed`), so that "not reported"
and "reported, but not usable" can be told apart.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
import math
from typing import Any, Self

MIDNIGHT_SUN = "midnight-sun"
POLAR_NIGHT = "polar-night"

# The pollen types of the environment answer, in the order they are kept in.
POLLEN_TYPES = ("alder", "birch", "grass", "mugwort", "olive", "ragweed")
# The codes SkyLuma classes its values with, from the lowest to the highest.
EUROPEAN_AQI_CATEGORIES = (
    "good",
    "fair",
    "moderate",
    "poor",
    "very-poor",
    "extremely-poor",
)
US_AQI_CATEGORIES = (
    "good",
    "moderate",
    "unhealthy-for-sensitive-groups",
    "unhealthy",
    "very-unhealthy",
    "hazardous",
)
UV_CATEGORIES = ("low", "moderate", "high", "very-high", "extreme")
MAIN_POLLUTANTS = ("pm2-5", "pm10", "nitrogen-dioxide", "ozone", "sulphur-dioxide")
POLLEN_LEVELS = ("none", "low", "moderate", "high", "very-high")
# Whether a section of the environment answer has values at the location.
SECTION_STATUSES = ("available", "partial", "unavailable")
SECTION_UNAVAILABLE = "unavailable"

# No optional value outside these is taken from an answer. They are far
# beyond anything observed, and only keep out what cannot be a value at all.
INDEX_HIGHEST = 5000.0
UV_INDEX_HIGHEST = 30.0
_CONCENTRATION_HIGHEST = 1_000_000.0  # μg/m³, one gram in a cubic metre
_POLLEN_HIGHEST = 1_000_000.0  # grains/m³
_SOLAR_RADIATION_HIGHEST = 2000.0  # W/m², above the solar constant

# The offsets from UTC that are in use lie well within this many seconds.
LARGEST_UTC_OFFSET = 18 * 3600
# No time or date outside these is taken from an answer. A year stays free at
# either end of what a datetime can hold, so that adding hours or days to an
# accepted time, or converting it to any time zone, cannot leave that range.
_EARLIEST = datetime(2, 1, 1, tzinfo=UTC)
_LATEST = datetime(9998, 12, 31, tzinfo=UTC)


class InvalidResponseError(ValueError):
    """A response did not have the expected shape."""


def _mapping(value: Any, name: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise InvalidResponseError(f"{name} is not an object")
    return value


def _list(value: Any, name: str) -> list[Any]:
    if not isinstance(value, list):
        raise InvalidResponseError(f"{name} is not a list")
    return value


def _number(value: Any, name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InvalidResponseError(f"{name} is not a number")
    try:
        return float(value)
    except OverflowError as err:
        raise InvalidResponseError(f"{name} is out of range") from err


def _required_number(value: Any, name: str) -> float:
    if (number := _number(value, name)) is None:
        raise InvalidResponseError(f"{name} is missing")
    return number


def _instant(value: Any, name: str) -> datetime:
    if not isinstance(value, str):
        raise InvalidResponseError(f"{name} is not a timestamp")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as err:
        raise InvalidResponseError(f"{name} is not a timestamp") from err
    if parsed.tzinfo is None:
        raise InvalidResponseError(f"{name} has no UTC offset")
    # Compared before it is converted: at the ends of what a datetime can
    # hold, the conversion itself fails.
    if not _EARLIEST <= parsed <= _LATEST:
        raise InvalidResponseError(f"{name} is out of range")
    return parsed.astimezone(UTC)


def _optional_number(
    value: Any, low: float = -math.inf, high: float = math.inf
) -> float | None:
    """Return a finite number within the bounds, or None for anything else."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if math.isfinite(number) and low <= number <= high else None


def _optional_whole(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _optional_offset(value: Any) -> int | None:
    """Return an offset from UTC in seconds that a time zone can have."""
    offset = _optional_whole(value)
    if offset is None or abs(offset) > LARGEST_UTC_OFFSET:
        return None
    return offset


def _optional_text(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def _optional_instant(value: Any) -> datetime | None:
    try:
        return _instant(value, "optional")
    except InvalidResponseError:
        return None


def _optional_date(value: Any) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        day = date.fromisoformat(value)
    except ValueError:
        return None
    return day if _EARLIEST.date() <= day <= _LATEST.date() else None


def _optional_entries(value: Any) -> list[dict[str, Any]]:
    """Return the objects of an optional list, leaving out everything else."""
    if not isinstance(value, list):
        return []
    return [entry for entry in value if isinstance(entry, dict)]


def _polar(value: Any) -> str | None:
    return value if value in (MIDNIGHT_SUN, POLAR_NIGHT) else None


def _optional_code(value: Any, codes: tuple[str, ...]) -> str | None:
    """Return one of the known codes, or None for anything else."""
    return value if isinstance(value, str) and value in codes else None


def _optional_flag(value: Any) -> bool | None:
    return value if isinstance(value, bool) else None


class _Members:
    """Reads optional numbers of one object and notes the unreadable ones."""

    def __init__(self, data: Any) -> None:
        self._data: dict[str, Any] = data if isinstance(data, dict) else {}
        # What stands in the place of the object is no object: nothing in
        # it can be read.
        self._unreadable = data is not None and not isinstance(data, dict)
        self.malformed: set[str] = set()

    def number(
        self, member: str, low: float = -math.inf, high: float = math.inf
    ) -> float | None:
        """Return a finite number within the bounds; note a value that is none."""
        raw = self._data.get(member)
        number = _optional_number(raw, low, high)
        if number is None and (raw is not None or self._unreadable):
            self.malformed.add(member)
        return number


@dataclass(frozen=True, slots=True, kw_only=True)
class AirQualityReading:
    """Modelled outdoor air quality for one hour, concentrations in μg/m³."""

    time: datetime
    pm25: float | None
    pm10: float | None
    european_aqi: float | None
    # Optional: the UV index with clouds.
    uv_index: float | None = None
    # Optional, for sensors of their own. Indices have no unit.
    uv_index_clear_sky: float | None = None
    us_aqi: float | None = None
    nitrogen_dioxide: float | None = None
    ozone: float | None = None
    sulphur_dioxide: float | None = None
    carbon_monoxide: float | None = None
    dust: float | None = None
    # SkyLuma's codes for the values above; None for a code not known here.
    european_aqi_category: str | None = None
    european_aqi_main_pollutant: str | None = None
    us_aqi_category: str | None = None
    uv_category: str | None = None
    # Grains per m³, in the order of POLLEN_TYPES.
    pollen: tuple[float | None, ...] = (None,) * len(POLLEN_TYPES)
    # The optional members that were there but are no usable number, by
    # their name in the answer; a pollen type as "pollen.<type>".
    malformed: frozenset[str] = frozenset()

    @classmethod
    def from_api(cls, data: Any, name: str) -> Self:
        """Parse one `current` or `hourly` entry of the environment forecast."""
        data = _mapping(data, name)
        members = _Members(data)
        grains = _Members(data.get("pollen"))
        pollen = tuple(
            grains.number(kind, 0.0, _POLLEN_HIGHEST) for kind in POLLEN_TYPES
        )
        return cls(
            time=_instant(data.get("time"), f"{name}.time"),
            pm25=_number(data.get("pm25"), f"{name}.pm25"),
            pm10=_number(data.get("pm10"), f"{name}.pm10"),
            european_aqi=_number(data.get("europeanAqi"), f"{name}.europeanAqi"),
            uv_index=members.number("uvIndex", 0.0),
            uv_index_clear_sky=members.number("uvIndexClearSky", 0.0, UV_INDEX_HIGHEST),
            us_aqi=members.number("usAqi", 0.0, INDEX_HIGHEST),
            nitrogen_dioxide=members.number(
                "nitrogenDioxide", 0.0, _CONCENTRATION_HIGHEST
            ),
            ozone=members.number("ozone", 0.0, _CONCENTRATION_HIGHEST),
            sulphur_dioxide=members.number(
                "sulphurDioxide", 0.0, _CONCENTRATION_HIGHEST
            ),
            carbon_monoxide=members.number(
                "carbonMonoxide", 0.0, _CONCENTRATION_HIGHEST
            ),
            dust=members.number("dust", 0.0, _CONCENTRATION_HIGHEST),
            european_aqi_category=_optional_code(
                data.get("europeanAqiCategory"), EUROPEAN_AQI_CATEGORIES
            ),
            european_aqi_main_pollutant=_optional_code(
                data.get("europeanAqiMainPollutant"), MAIN_POLLUTANTS
            ),
            us_aqi_category=_optional_code(
                data.get("usAqiCategory"), US_AQI_CATEGORIES
            ),
            uv_category=_optional_code(data.get("uvCategory"), UV_CATEGORIES),
            pollen=pollen,
            malformed=frozenset(
                {*members.malformed, *(f"pollen.{kind}" for kind in grains.malformed)}
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class UvDay:
    """The highest UV index of one calendar day at the location."""

    date: date
    uv_index_max: float


@dataclass(frozen=True, slots=True, kw_only=True)
class PollenDay:
    """SkyLuma's pollen levels for one calendar day at the location.

    In the order of POLLEN_TYPES. A level is SkyLuma's class of the model's
    mean of that day; None where there is none, as always for olive.
    """

    date: date
    levels: tuple[str | None, ...]
    # The types in whose place something stands that is no level. A level
    # that is not there is not among them.
    malformed: frozenset[str] = frozenset()

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Self | None:
        """Parse the levels of one `daily` entry. None without a usable date."""
        if (day := _optional_date(data.get("date"))) is None:
            return None
        found = data.get("pollenLevel")
        if found is not None and not isinstance(found, dict):
            # What stands in the place of the levels is no object: none of
            # them can be read.
            return cls(
                date=day,
                levels=(None,) * len(POLLEN_TYPES),
                malformed=frozenset(POLLEN_TYPES),
            )
        given: dict[str, Any] = found or {}
        levels = tuple(
            _optional_code(given.get(kind), POLLEN_LEVELS) for kind in POLLEN_TYPES
        )
        return cls(
            date=day,
            levels=levels,
            malformed=frozenset(
                kind
                for kind, level in zip(POLLEN_TYPES, levels, strict=True)
                if level is None and given.get(kind) is not None
            ),
        )


def _section_status(availability: dict[str, Any], section: str) -> str | None:
    found = availability.get(section)
    if not isinstance(found, dict):
        return None
    return _optional_code(found.get("status"), SECTION_STATUSES)


@dataclass(frozen=True, slots=True, kw_only=True)
class EnvironmentData:
    """Answer of `GET /api/environment`."""

    latitude: float
    longitude: float
    fetched_at: datetime
    air_quality_status: str
    current: AirQualityReading | None
    hourly: tuple[AirQualityReading, ...]
    # Optional: what the dates of `uv_days` are counted in, and those days.
    timezone: str | None = None
    utc_offset_seconds: int | None = None
    uv_days: tuple[UvDay, ...] = ()
    # Optional: whether the answer has UV and pollen values at the location
    # at all, and the pollen levels of its days.
    uv_status: str | None = None
    pollen_status: str | None = None
    pollen_days: tuple[PollenDay, ...] = ()

    @classmethod
    def from_api(cls, data: Any) -> Self:
        """Parse the environment forecast."""
        data = _mapping(data, "environment")
        location = _mapping(data.get("location"), "location")
        availability = _mapping(data.get("availability"), "availability")
        air_quality = _mapping(
            availability.get("airQuality"), "availability.airQuality"
        )
        status = air_quality.get("status")
        if not isinstance(status, str):
            raise InvalidResponseError("availability.airQuality.status is missing")
        # Outside the hours the forecast covers, `current` is an object whose
        # members are all null. It then says nothing, as if it were absent.
        current = data.get("current")
        if current is not None and _mapping(current, "current").get("time") is None:
            current = None
        return cls(
            latitude=_required_number(location.get("latitude"), "location.latitude"),
            longitude=_required_number(location.get("longitude"), "location.longitude"),
            fetched_at=_instant(data.get("fetchedAt"), "fetchedAt"),
            air_quality_status=status,
            current=(
                None
                if current is None
                else AirQualityReading.from_api(current, "current")
            ),
            hourly=tuple(
                AirQualityReading.from_api(entry, f"hourly[{index}]")
                for index, entry in enumerate(_list(data.get("hourly"), "hourly"))
            ),
            timezone=_optional_text(data.get("timezone")),
            utc_offset_seconds=_optional_offset(data.get("utcOffsetSeconds")),
            uv_days=tuple(
                UvDay(date=day, uv_index_max=uv_index)
                for entry in _optional_entries(data.get("daily"))
                if (day := _optional_date(entry.get("date"))) is not None
                and (uv_index := _optional_number(entry.get("uvIndexMax"), 0.0))
                is not None
            ),
            uv_status=_section_status(availability, "uv"),
            pollen_status=_section_status(availability, "pollen"),
            pollen_days=tuple(
                levels
                for entry in _optional_entries(data.get("daily"))
                if (levels := PollenDay.from_api(entry)) is not None
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class WeatherReading:
    """Weather at one time: °C, %, hPa, m/s and mm.

    `time` is None for current conditions. The precipitation members are only
    reported for forecast hours, and so are dew point and visibility.

    A forecast hour describes the hour that starts at `time`. Precipitation,
    its probability and the gust belong to that whole hour; the other values
    are those at its start.
    """

    time: datetime | None
    temperature: float | None
    humidity: float | None
    pressure: float | None
    wind_speed: float | None
    wind_gusts: float | None
    precipitation_probability: float | None = None
    precipitation_amount: float | None = None
    # Optional members. The ventilation recommendation does not read them.
    apparent_temperature: float | None = None
    # Degrees, the direction the wind comes from.
    wind_bearing: float | None = None
    dew_point: float | None = None
    # Metres.
    visibility: float | None = None
    # The provider's code of the condition: Open-Meteo's WMO code as text in
    # `icon`, or OpenWeather's condition ID with its icon code.
    icon: str | None = None
    condition_id: int | None = None
    # W/m², the mean over the hour. Forecast hours only.
    solar_radiation: float | None = None
    # The optional numbers that were there but are not usable, by their
    # name in the answer.
    malformed: frozenset[str] = frozenset()

    @classmethod
    def from_api(cls, data: Any, name: str, *, timed: bool) -> Self:
        """Parse `current` or one `hourly` entry of the weather forecast."""
        data = _mapping(data, name)
        members = _Members(data)
        return cls(
            time=_instant(data.get("time"), f"{name}.time") if timed else None,
            temperature=_number(data.get("temperature"), f"{name}.temperature"),
            humidity=_number(data.get("humidity"), f"{name}.humidity"),
            pressure=_number(data.get("pressure"), f"{name}.pressure"),
            wind_speed=_number(data.get("windSpeed"), f"{name}.windSpeed"),
            wind_gusts=_number(data.get("windGusts"), f"{name}.windGusts"),
            precipitation_probability=_number(
                data.get("precipitationProbability"), f"{name}.precipitationProbability"
            ),
            precipitation_amount=_number(
                data.get("precipitationAmount"), f"{name}.precipitationAmount"
            ),
            apparent_temperature=members.number("feelsLike", -120.0, 80.0),
            wind_bearing=members.number("windDirection", 0.0, 360.0),
            dew_point=members.number("dewPoint", -120.0, 60.0),
            visibility=members.number("visibility", 0.0),
            icon=_optional_text(data.get("icon")),
            condition_id=_optional_whole(data.get("conditionId")),
            solar_radiation=members.number(
                "solarRadiation", 0.0, _SOLAR_RADIATION_HIGHEST
            ),
            malformed=frozenset(members.malformed),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class DailyForecast:
    """The forecast for one calendar day at the location. All of it is optional."""

    date: date
    temperature_min: float | None
    temperature_max: float | None
    # The day's total in mm and the highest chance of any of its hours.
    precipitation: float | None
    precipitation_probability: float | None
    # The day's strongest sustained wind and gust in m/s.
    wind_speed: float | None
    wind_gusts: float | None
    icon: str | None
    condition_id: int | None
    polar: str | None

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Self | None:
        """Parse one `daily` entry. None when it does not say which day it is."""
        if (day := _optional_date(data.get("date"))) is None:
            return None
        return cls(
            date=day,
            temperature_min=_optional_number(data.get("minTemperature")),
            temperature_max=_optional_number(data.get("maxTemperature")),
            precipitation=_optional_number(data.get("precipitationSum")),
            precipitation_probability=_optional_number(
                data.get("precipitationProbability")
            ),
            wind_speed=_optional_number(data.get("windSpeedMax")),
            wind_gusts=_optional_number(data.get("windGustsMax")),
            icon=_optional_text(data.get("icon")),
            condition_id=_optional_whole(data.get("conditionId")),
            polar=_polar(data.get("polar")),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Daylight:
    """When the sun is up on one calendar day at the location.

    On a day the sun does not rise or does not set, `polar` says which and
    the two times are None. All three None means it is not known.
    """

    date: date
    sunrise: datetime | None
    sunset: datetime | None
    polar: str | None

    @classmethod
    def from_api(cls, data: dict[str, Any]) -> Self | None:
        """Parse one `daylight` entry. None when it does not say which day it is."""
        if (day := _optional_date(data.get("date"))) is None:
            return None
        return cls(
            date=day,
            sunrise=_optional_instant(data.get("sunrise")),
            sunset=_optional_instant(data.get("sunset")),
            polar=_polar(data.get("polar")),
        )


# A `current` block that knows none of these says nothing about the present.
_CURRENT_VALUES: tuple[Callable[[WeatherReading], float | None], ...] = (
    lambda reading: reading.temperature,
    lambda reading: reading.humidity,
    lambda reading: reading.pressure,
    lambda reading: reading.wind_speed,
    lambda reading: reading.wind_gusts,
)


@dataclass(frozen=True, slots=True, kw_only=True)
class WeatherData:
    """Answer of `GET /api/weather`."""

    provider: str
    # None when the answer has no current conditions at all.
    current: WeatherReading | None
    hourly: tuple[WeatherReading, ...]
    # Optional members. The ventilation recommendation does not read them.
    daily: tuple[DailyForecast, ...] = ()
    daylight: tuple[Daylight, ...] = ()
    # Today's sunrise and sunset as the current conditions give them.
    sunrise: datetime | None = None
    sunset: datetime | None = None
    # The IANA name of the location's time zone and its offset from UTC at
    # the time of the answer.
    timezone: str | None = None
    utc_offset_seconds: int | None = None
    # Whether the provider forecasts solar radiation at all, when it says.
    supports_solar_radiation: bool | None = None

    @classmethod
    def from_api(cls, data: Any) -> Self:
        """Parse the weather forecast."""
        data = _mapping(data, "weather")
        provider = data.get("provider")
        if not isinstance(provider, str):
            raise InvalidResponseError("provider is missing")
        current = None
        sunrise = sunset = None
        capabilities = data.get("capabilities")
        if data.get("current") is not None:
            current = WeatherReading.from_api(data["current"], "current", timed=False)
            if all(value_fn(current) is None for value_fn in _CURRENT_VALUES):
                current = None
            sunrise = _optional_instant(data["current"].get("sunrise"))
            sunset = _optional_instant(data["current"].get("sunset"))
        return cls(
            provider=provider,
            current=current,
            hourly=tuple(
                WeatherReading.from_api(entry, f"hourly[{index}]", timed=True)
                for index, entry in enumerate(_list(data.get("hourly"), "hourly"))
            ),
            daily=tuple(
                day
                for entry in _optional_entries(data.get("daily"))
                if (day := DailyForecast.from_api(entry)) is not None
            ),
            daylight=tuple(
                sun
                for entry in _optional_entries(data.get("daylight"))
                if (sun := Daylight.from_api(entry)) is not None
            ),
            sunrise=sunrise,
            sunset=sunset,
            timezone=_optional_text(data.get("timezone")),
            utc_offset_seconds=_optional_offset(data.get("utcOffsetSeconds")),
            supports_solar_radiation=(
                _optional_flag(capabilities.get("supportsSolarRadiation"))
                if isinstance(capabilities, dict)
                else None
            ),
        )
