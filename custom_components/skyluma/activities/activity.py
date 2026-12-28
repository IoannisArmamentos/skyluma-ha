"""What the activities have in common: the forecast they read and what they tell.

Plain Python. Each activity rates the forecast hours by rules of its own;
which hours there are, whether they are dark or in the night, and when all of
it has to be looked at again is the same for every one of them.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, time as clock, timedelta, tzinfo
from typing import Any, Final

from ..context import FreshnessPolicy, OutdoorData, weather_in_use
from ..forecast import is_daytime, location_zone, sun_times
from ..models import WeatherData, WeatherReading
from .plan import (
    FORECAST_INCOMPLETE,
    HOUR,
    SUGGESTED_FROM,
    SUGGESTED_UNTIL,
    Level,
    Plan,
    Window,
)

# The reason when there is no forecast to judge by.
NO_FORECAST: Final = "no_forecast"
_WINDOW_KEYS: Final = tuple(
    f"{name}_{part}" for name in ("best", "next") for part in ("start", "end", "level")
)


@dataclass(frozen=True, slots=True, kw_only=True)
class ActivityPlan:
    """What the forecast in use says about an activity."""

    # The shortest time worth suggesting.
    minimum: timedelta
    # None when no weather forecast may be used: none was received, or the
    # last one is too old.
    plan: Plan | None = None
    # The time zone the hours of the day were counted in.
    zone: tzinfo = UTC
    # The earliest moment at which this stops describing the present even
    # if no new forecast arrives.
    next_change_at: datetime | None = None
    # Whether an air-quality forecast that may be used took part.
    uses_air_quality: bool = False


@dataclass(frozen=True, slots=True, kw_only=True)
class ForecastHour:
    """A forecast hour that is not over, with what the clock and sun say of it."""

    time: datetime
    reading: WeatherReading
    # Whether the sun is down, None when that is not known.
    dark: bool | None
    # Outside the suggested hours of the day.
    night: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class ForecastHours:
    """The weather forecast in use, from the present hour on."""

    weather: WeatherData
    hours: tuple[ForecastHour, ...]
    zone: tzinfo
    next_change_at: datetime | None


def read_forecast(
    *,
    now: datetime,
    outdoor: OutdoorData,
    zone: tzinfo | None,
    local_zone: tzinfo,
    policy: FreshnessPolicy,
) -> ForecastHours | None:
    """Return the forecast hours that can be judged at `now`, None without any.

    `now` is in UTC. `zone` is the time zone the weather answer names, when it
    could be found; without it the answer's offset from UTC stands in, and
    without that `local_zone`, the zone of this installation, for telling the
    hours of the night. Nothing is asked for: the forecast is the one already
    here.
    """
    weather = outdoor.weather
    in_use = weather_in_use(
        weather, outdoor.weather_received_at, now=now, policy=policy
    )
    if weather is None or in_use is None:
        return None

    zone = location_zone(zone, weather.utc_offset_seconds)
    days = sun_times(weather, zone)
    hours_zone = zone or local_zone
    hours: dict[datetime, ForecastHour] = {}
    # The wording names days, and a day need not begin with a forecast hour:
    # hours of UTC begin at half past where the offset is five and a half.
    tomorrow = now.astimezone(hours_zone).date() + timedelta(days=1)
    midnight = datetime.combine(tomorrow, clock.min, hours_zone).astimezone(UTC)
    changes = [in_use.expires_at, midnight]
    for reading in weather.hourly:
        time = reading.time
        if time is None or time in hours or time + HOUR <= now:
            continue
        changes += [time, time + HOUR]
        # The middle of the hour decides whether it is dark, so a sunset at
        # 16:40 darkens the hour from 16:00.
        light = is_daytime(time + HOUR / 2, days, zone)
        local = time.astimezone(hours_zone).hour
        hours[time] = ForecastHour(
            time=time,
            reading=reading,
            dark=None if light is None else not light,
            night=not SUGGESTED_FROM <= local < SUGGESTED_UNTIL,
        )
    return ForecastHours(
        weather=weather,
        hours=tuple(hours.values()),
        zone=hours_zone,
        # Also a moment that is now: an hour that begins at this very moment
        # leaves a run of exactly the minimum too short a moment later, and
        # a forecast in its last moment of use is gone a moment later.
        next_change_at=min(
            (moment for moment in changes if moment >= now), default=None
        ),
    )


def summarize(activity: ActivityPlan) -> dict[str, Any]:
    """Return what the plan says as plain values, for attributes and diagnostics.

    `level` is how starting now is rated and `current_conditions` the present
    hour alone. `best_*` is the suggested time ranked first, `next_*` the
    earliest of all that are long enough, whether or not it is among the
    three best; both are None when no time is suitable.
    """
    plan = activity.plan
    if plan is None:
        return {
            "level": Level.UNKNOWN.value,
            "reasons": [NO_FORECAST],
            "current_conditions": Level.UNKNOWN.value,
            "current_reasons": [NO_FORECAST],
            "suitable_until": None,
            "minimum_hours": activity.minimum // HOUR,
            **dict.fromkeys(_WINDOW_KEYS),
            "forecast_until": None,
            "not_checked": [],
        }
    start, current = plan.start, plan.start.current
    return {
        "level": start.level.value,
        "reasons": list(start.reasons),
        "current_conditions": (
            Level.UNKNOWN if current is None else current.level
        ).value,
        "current_reasons": (
            [FORECAST_INCOMPLETE] if current is None else list(current.reasons)
        ),
        "suitable_until": start.suitable_until,
        "minimum_hours": plan.minimum // HOUR,
        **_window("best", plan.best),
        **_window("next", plan.earliest),
        "forecast_until": plan.hours[-1].time + HOUR if plan.hours else None,
        "not_checked": list(plan.unchecked),
    }


def _window(name: str, window: Window | None) -> dict[str, Any]:
    return {
        f"{name}_start": None if window is None else window.start,
        f"{name}_end": None if window is None else window.end,
        f"{name}_level": None if window is None else window.level.value,
    }
