"""The forecast the SkyLuma web application's own tests of these rules use.

Leuven, 15 November 2026 (UTC+1). Hour 0 starts at 12:00 UTC, 13:00 local
time. The sun is up from 08:00 to 16:45 local time.
"""

from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from custom_components.skyluma.activities import (
    HourVerdict,
    LaundryPlan,
    plan_laundry,
    read_forecast,
)
from custom_components.skyluma.activities.laundry import rate_hour
from custom_components.skyluma.context import OutdoorData
from custom_components.skyluma.models import WeatherData, WeatherReading

START = datetime(2026, 11, 15, 12, tzinfo=UTC)
HOUR = timedelta(hours=1)
NOW = START + timedelta(minutes=10)
BRUSSELS = ZoneInfo("Europe/Brussels")


def stamp(moment: datetime) -> str:
    return moment.astimezone(UTC).isoformat().replace("+00:00", "Z")


def entry(index: float = 0, start: datetime = START, **values: Any) -> dict[str, Any]:
    """Return an hourly entry in which every laundry rule passes."""
    return {
        "time": stamp(start + index * HOUR),
        "temperature": 15,
        "feelsLike": 15,
        "precipitationProbability": 0,
        "precipitationAmount": 0,
        "windSpeed": 3,
        "windGusts": 6,
        "windDirection": 240,
        "humidity": 60,
        "pressure": 1015,
        "description": "Mainly clear",
        "icon": "1",
        "conditionId": None,
        "visibility": 20000,
        "dewPoint": 7,
        "solarRadiation": 250,
        **values,
    }


def rate(
    *, dark: bool | None = False, solar_radiation: bool = True, **values: Any
) -> HourVerdict:
    """Rate one hour in daylight, inside the suggested hours."""
    reading = WeatherReading.from_api(entry(**values), "hour", timed=True)
    assert reading.time is not None
    return rate_hour(
        reading, reading.time, dark=dark, night=False, solar_radiation=solar_radiation
    )


def kinds(verdict: HourVerdict) -> list[str]:
    return [f"{finding.kind}:{finding.level}" for finding in verdict.findings]


def sun(day: date, rise: str = "07:00", down: str = "15:45") -> dict[str, Any]:
    """Return a `daylight` entry with sunrise and sunset in UTC."""
    return {
        "date": day.isoformat(),
        "sunrise": f"{day.isoformat()}T{rise}:00Z",
        "sunset": f"{day.isoformat()}T{down}:00Z",
        "polar": None,
    }


def answer(
    hourly: list[dict[str, Any]],
    *,
    daylight: list[dict[str, Any]] | None = None,
    zone: str | None = "Europe/Brussels",
    offset: int | None = 3600,
    **members: Any,
) -> dict[str, Any]:
    """Return a weather answer with these hours."""
    if daylight is None:
        first = START.date() - timedelta(days=1)
        daylight = [sun(first + timedelta(days=ahead)) for ahead in range(5)]
    return {
        "provider": "openmeteo",
        "current": None,
        "hourly": hourly,
        "daylight": daylight,
        "timezone": zone,
        "utcOffsetSeconds": offset,
        **members,
    }


def planned(
    weather: dict[str, Any] | None,
    now: datetime = NOW,
    *,
    received: datetime | None = None,
    local_zone: Any = UTC,
) -> LaundryPlan:
    """Return what the forecast says about laundry at `now`."""
    data = None if weather is None else WeatherData.from_api(weather)
    name = None if data is None else data.timezone
    forecast = read_forecast(
        now=now,
        outdoor=OutdoorData(
            weather=data,
            weather_received_at=None if data is None else received or now,
        ),
        zone=None if name is None else ZoneInfo(name),
        local_zone=local_zone,
    )
    return plan_laundry(forecast)
