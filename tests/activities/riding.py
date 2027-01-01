"""The forecast of `data.py`, judged for riding a motorcycle.

Hour 0 starts at 13:00 local time; the sun sets at 16:45. The hours from three
before it are known to have been dry, unless a test says otherwise.
"""

from datetime import datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from custom_components.skyluma.activities import (
    HourVerdict,
    MotorcyclePlan,
    Units,
    explain_motorcycle,
    plan_motorcycle,
    read_forecast,
    summarize_motorcycle,
)
from custom_components.skyluma.activities.motorcycle import Precipitation, rate_hour
from custom_components.skyluma.context import OutdoorData
from custom_components.skyluma.models import (
    AirQualityReading,
    EnvironmentData,
    WeatherData,
    WeatherReading,
)

from .data import BRUSSELS, HOUR, NOW, START, answer, entry, stamp

DRY_BEFORE: Precipitation = {START - back * HOUR: False for back in (1, 2, 3)}
RAIN = {"precipitationProbability": 80, "precipitationAmount": 2.4}
COLD = {"temperature": 7, "feelsLike": 5}


def air(
    european: str | None = "good", us: str | None = "good", time: datetime = START
) -> AirQualityReading:
    """Return an hour of the air-quality forecast."""
    return AirQualityReading(
        time=time,
        pm25=5.0,
        pm10=9.0,
        european_aqi=20.0,
        european_aqi_category=european,
        us_aqi_category=us,
    )


def rate(
    *,
    dark: bool | None = False,
    before: Precipitation = DRY_BEFORE,
    air_quality: AirQualityReading | None = air(),  # noqa: B008 - frozen
    **values: Any,
) -> HourVerdict:
    """Rate hour 0, in which every rule passes unless `values` changes that."""
    reading = WeatherReading.from_api(entry(**values), "hour", timed=True)
    return rate_hour(
        reading,
        START,
        dark=dark,
        night=False,
        precipitation=before,
        air_quality=air_quality,
    )


def environment(
    hours: int = 72, *, fetched: datetime = START, **changed: dict[str, Any]
) -> EnvironmentData:
    """Return good air for `hours`; `h2={...}` changes the third hour."""
    covered = {"status": "available"}
    return EnvironmentData.from_api(
        {
            "location": {"latitude": 50.88, "longitude": 4.7},
            "fetchedAt": stamp(fetched),
            "availability": {"airQuality": covered},
            "current": None,
            "hourly": [
                {
                    "time": stamp(START + index * HOUR),
                    "europeanAqiCategory": "good",
                    "usAqiCategory": "good",
                    **changed.get(f"h{index}", {}),
                }
                for index in range(hours)
            ],
        }
    )


def ride(
    now: datetime = NOW,
    *,
    hours: int = 48,
    every: dict[str, Any] | None = None,
    skip: tuple[int, ...] = (),
    earlier: Precipitation | None = DRY_BEFORE,
    air_quality: EnvironmentData | None = environment(),  # noqa: B008 - frozen
    received: datetime | None = None,
    members: dict[str, Any] | None = None,
    **changed: dict[str, Any],
) -> MotorcyclePlan:
    """Plan a ride in mild, dry weather; `h2={...}` changes the third hour."""
    weather = WeatherData.from_api(
        answer(
            [
                entry(index, **{**(every or {}), **changed.get(f"h{index}", {})})
                for index in range(hours)
                if index not in skip
            ],
            **(members or {}),
        )
    )
    forecast = read_forecast(
        now=now,
        outdoor=OutdoorData(
            weather=weather,
            weather_received_at=received or now,
            environment=air_quality,
            environment_received_at=None if air_quality is None else now,
        ),
        zone=None if weather.timezone is None else ZoneInfo(weather.timezone),
        local_zone=BRUSSELS,
    )
    return plan_motorcycle(forecast, earlier=earlier)


def line(now: datetime = NOW, *, units: Units | None = None, **given: Any) -> str:
    """Return the line under the advice."""
    return summarize_motorcycle(ride(now, **given), now=now, units=units)


def text(now: datetime = NOW, *, units: Units | None = None, **given: Any) -> str:
    """Return the explanation."""
    return explain_motorcycle(ride(now, **given), now=now, units=units)


def spell(first: int, last: int, values: dict[str, Any]) -> dict[str, Any]:
    """Give the hours from `first` to before `last` these values."""
    return {f"h{index}": values for index in range(first, last)}


LATE = START + timedelta(hours=10, minutes=10)
