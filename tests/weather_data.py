"""Building SkyLuma answers for the weather tests."""

from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

HOUR = timedelta(hours=1)

# Grains per m³ in every hour of an environment answer. No grass: a zero
# that is a forecast.
POLLEN = {
    "alder": 3.5,
    "birch": 120.0,
    "grass": 0.0,
    "mugwort": 0.4,
    "olive": 7.0,
    "ragweed": 1.2,
}
# SkyLuma's levels for every day of it. None is defined for olive.
POLLEN_LEVEL = {
    "alder": "low",
    "birch": "high",
    "grass": "none",
    "mugwort": "low",
    "olive": None,
    "ragweed": "moderate",
}


def stamp(moment: datetime) -> str:
    """Return an instant the way SkyLuma writes it."""
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


def hour_entry(time: datetime, **values: Any) -> dict[str, Any]:
    """Return an hourly entry: dry, mild, overcast unless told otherwise."""
    return {
        "time": stamp(time),
        "temperature": 10.0,
        "feelsLike": 8.5,
        "precipitationProbability": 0,
        "precipitationAmount": 0.0,
        "windSpeed": 3.0,
        "windGusts": 6.0,
        "windDirection": 180,
        "humidity": 70,
        "pressure": 1015.0,
        "description": "Overcast",
        "icon": "3",
        "conditionId": None,
        "visibility": 20000.0,
        "dewPoint": 4.8,
        "solarRadiation": 0.0,
        **values,
    }


def day_entry(day: date, **values: Any) -> dict[str, Any]:
    """Return a daily entry without sun times."""
    return {
        "dateTime": f"{day.isoformat()}T00:00:00Z",
        "date": day.isoformat(),
        "minTemperature": 5.0,
        "maxTemperature": 12.0,
        "humidity": None,
        "description": "Overcast",
        "icon": "3",
        "sunrise": None,
        "sunset": None,
        "precipitationProbability": 10,
        "polar": None,
        "conditionId": None,
        "precipitationSum": 0.0,
        "windSpeedMax": 5.0,
        "windGustsMax": 11.0,
        **values,
    }


def sun_entry(
    day: date,
    zone: ZoneInfo,
    rise: tuple[int, int] | None = (7, 0),
    set_: tuple[int, int] | None = (17, 0),
    polar: str | None = None,
) -> dict[str, Any]:
    """Return a `daylight` entry with sunrise and sunset in local time."""

    def at(clock: tuple[int, int] | None) -> str | None:
        if clock is None:
            return None
        return stamp(datetime(day.year, day.month, day.day, *clock, tzinfo=zone))

    return {
        "date": day.isoformat(),
        "sunrise": at(rise),
        "sunset": at(set_),
        "polar": polar,
        "astronomy": None,
    }


def weather_answer(
    start: datetime,
    *,
    zone: str = "Europe/Athens",
    hours: int = 48,
    days: int = 7,
    provider: str = "openmeteo",
) -> dict[str, Any]:
    """Return a full weather answer whose first forecast hour is `start`."""
    tz = ZoneInfo(zone)
    today = start.astimezone(tz).date()
    offset = start.astimezone(tz).utcoffset()
    assert offset is not None
    daylight = [sun_entry(today + timedelta(days=n), tz) for n in range(days)]
    return {
        "provider": provider,
        "location": {"latitude": 37.98, "longitude": 23.73},
        "current": {
            "temperature": 10.5,
            "feelsLike": 9.0,
            "humidity": 71,
            "description": "Overcast",
            "icon": "3",
            "windSpeed": 3.2,
            "windGusts": 6.5,
            "windDirection": 190,
            "pressure": 1015.5,
            "sunrise": daylight[0]["sunrise"],
            "sunset": daylight[0]["sunset"],
            "conditionId": None,
        },
        "hourly": [hour_entry(start + n * HOUR) for n in range(hours)],
        "daily": [
            day_entry(
                today + timedelta(days=n),
                sunrise=daylight[n]["sunrise"],
                sunset=daylight[n]["sunset"],
            )
            for n in range(days)
        ],
        "daylight": daylight,
        "alerts": [],
        "timezone": zone,
        "utcOffsetSeconds": int(offset.total_seconds()),
        "quarterHourly": [],
        "laterHours": [
            {
                "time": stamp(start + (hours + n) * HOUR),
                "precipitationProbability": 0,
                "precipitationAmount": 0.0,
                "icon": "3",
            }
            for n in range(3)
        ],
    }


def environment_answer(
    start: datetime, *, zone: str = "Europe/Athens", hours: int = 48, days: int = 5
) -> dict[str, Any]:
    """Return an environment answer whose first hour is `start`."""
    tz = ZoneInfo(zone)
    today = start.astimezone(tz).date()
    offset = start.astimezone(tz).utcoffset()
    assert offset is not None

    def hour(n: int) -> dict[str, Any]:
        return {
            "time": stamp(start + n * HOUR),
            "pm25": 5.0,
            "pm10": 9.0,
            "europeanAqi": 20.0,
            "europeanAqiCategory": "good",
            "europeanAqiMainPollutant": "ozone",
            "usAqi": 40.0 + n,
            "usAqiCategory": "good",
            "nitrogenDioxide": 11.0,
            "ozone": 50.0,
            "sulphurDioxide": 2.0,
            "carbonMonoxide": 210.0,
            "dust": 1.0,
            "uvIndex": round(1.0 + n / 10, 1),
            "uvIndexClearSky": round(2.0 + n / 10, 1),
            "uvCategory": "low",
            "pollen": dict(POLLEN),
        }

    return {
        "location": {"latitude": 37.98, "longitude": 23.73},
        "timezone": zone,
        "utcOffsetSeconds": int(offset.total_seconds()),
        "fetchedAt": stamp(start),
        "availability": {
            "airQuality": {"status": "available", "coverage": "global"},
            "uv": {"status": "available", "coverage": "global"},
            "pollen": {"status": "available", "coverage": "europe-seasonal"},
        },
        "current": hour(0),
        "hourly": [hour(n) for n in range(hours)],
        "daily": [
            {
                "date": (today + timedelta(days=n)).isoformat(),
                "uvIndexMax": 3.0 + n,
                "pollenLevel": dict(POLLEN_LEVEL),
            }
            for n in range(days)
        ],
    }


def without_pollen(answer: dict[str, Any]) -> dict[str, Any]:
    """Make an environment answer one of a place the pollen model leaves out."""
    answer["availability"]["pollen"] = {
        "status": "unavailable",
        "coverage": "europe-seasonal",
    }
    for entry in (answer["current"], *answer["hourly"]):
        entry["pollen"] = dict.fromkeys(POLLEN)
    for day in answer["daily"]:
        day["pollenLevel"] = dict.fromkeys(POLLEN)
    return answer
