"""Whether laundry dries outside: forecast hours rated, and the times to hang it out.

Plain Python. The rules and their limits are those of the laundry activity in
the SkyLuma web application's activity planner, with its default settings.
All of them are rules of thumb: none is a promise that laundry will be dry.

An hour is unfavourable when
- the weather type is a thunderstorm, freezing rain or drizzle, snow, sleet,
  a tornado or volcanic ash,
- the air is at or below 0 °C,
- 0.1 mm of precipitation or more is forecast, or its chance is 40 % or more,
- the relative humidity is above 85 %, or
- the sun is down.

Otherwise it is unknown when temperature, precipitation, wind or humidity is
missing, and never favourable by default. Otherwise it is less favourable when
- the weather type is squalls, smoke or dust,
- the air is below 12 °C,
- the chance of precipitation is 20 % or more,
- the wind is below 2 m/s or at 11 m/s and above, or gusts reach 14 m/s,
- the relative humidity is above 65 %,
- the air is within 2 °C of the dew point, or
- the mean solar radiation of the hour is below 100 W/m².

Weather type, gusts, dew point, solar radiation and daylight are optional:
when one is missing its rule is left out and named as not checked, so that
"not checked" never reads as "fine".
"""

from dataclasses import dataclass
from datetime import UTC, datetime, time as clock, timedelta, tzinfo
from typing import Any, Final

from ..context import (
    DEFAULT_POLICY,
    FreshnessPolicy,
    OutdoorData,
    Quantity,
    plausible,
    weather_in_use,
)
from ..forecast import is_daytime, location_zone, sun_times
from ..models import WeatherReading
from . import conditions as types
from .plan import (
    FORECAST_INCOMPLETE,
    HOUR,
    SUGGESTED_FROM,
    SUGGESTED_UNTIL,
    Finding,
    HourVerdict,
    Level,
    Plan,
    Window,
    plan_windows,
    worst_first,
)

# The shortest time worth suggesting.
MINIMUM: Final = timedelta(hours=4)

FREEZING_AIR: Final = 0.0
COLD_AIR: Final = 12.0
RAIN_AMOUNT_UNFAVOURABLE: Final = 0.1
RAIN_CHANCE_UNFAVOURABLE: Final = 40.0
RAIN_CHANCE_LESS: Final = 20.0
HUMIDITY_UNFAVOURABLE: Final = 85.0
HUMIDITY_LESS: Final = 65.0
DEW_SPREAD_LESS: Final = 2.0
RADIATION_LESS: Final = 100.0
CALM: Final = 2.0
WIND_LESS: Final = 11.0
GUSTS_LESS: Final = 14.0
# Below this chance an hour with no amount forecast still counts as dry.
_DRY_CHANCE: Final = 20.0
# The reason when there is no forecast to judge by.
NO_FORECAST: Final = "no_forecast"
_WINDOW_KEYS: Final = tuple(
    f"{name}_{part}" for name in ("best", "next") for part in ("start", "end", "level")
)

_UNFAVOURABLE_TYPES: Final = {
    types.THUNDERSTORM: "thunderstorm",
    types.THUNDERSTORM_HAIL: "thunderstorm",
    types.FREEZING_RAIN: "freezing_precipitation",
    types.FREEZING_DRIZZLE: "freezing_precipitation",
    types.TORNADO: "tornado",
    types.ASH: "ash",
    types.SNOW: "snow",
    types.SNOW_SHOWERS: "snow",
    types.SLEET: "snow",
}
_LESS_FAVOURABLE_TYPES: Final = {
    types.SQUALL: "squall",
    types.SMOKE: "smoke",
    types.DUST: "dust",
}


@dataclass(frozen=True, slots=True, kw_only=True)
class LaundryPlan:
    """What the forecast in use says about drying laundry outside."""

    # None when no weather forecast may be used: none was received, or the
    # last one is too old.
    plan: Plan | None = None
    # The time zone the hours of the day were counted in.
    zone: tzinfo = UTC
    # The earliest moment at which this stops describing the present even
    # if no new forecast arrives.
    next_change_at: datetime | None = None


def summarize(laundry: LaundryPlan) -> dict[str, Any]:
    """Return what the plan says as plain values, for attributes and diagnostics.

    `level` is how starting now is rated and `current_conditions` the present
    hour alone. `best_*` is the suggested time ranked first, `next_*` the
    earliest of all that are long enough, whether or not it is among the
    three best; both are None when no time is suitable.
    """
    plan = laundry.plan
    if plan is None:
        return {
            "level": Level.UNKNOWN.value,
            "reasons": [NO_FORECAST],
            "current_conditions": Level.UNKNOWN.value,
            "current_reasons": [NO_FORECAST],
            "suitable_until": None,
            "minimum_hours": MINIMUM // HOUR,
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


def rate_hour(  # noqa: PLR0912, PLR0915 - one rule after the other
    hour: WeatherReading,
    time: datetime,
    *,
    dark: bool | None,
    night: bool,
    solar_radiation: bool = True,
) -> HourVerdict:
    """Rate the forecast hour that starts at `time`.

    `dark` says whether the sun is down, None when that is not known.
    `solar_radiation` is False for a provider that forecasts none.
    """
    findings: list[Finding] = []
    unchecked: list[str] = []
    missing: list[str] = []

    unfavourable, less = Level.UNFAVOURABLE, Level.LESS_FAVOURABLE
    kind = types.weather_type(hour.icon, hour.condition_id)
    if kind is None:
        unchecked.append("condition")
    elif kind in _UNFAVOURABLE_TYPES:
        findings.append(
            Finding(kind=_UNFAVOURABLE_TYPES[kind], level=unfavourable, condition=kind)
        )
    elif kind in _LESS_FAVOURABLE_TYPES:
        findings.append(
            Finding(kind=_LESS_FAVOURABLE_TYPES[kind], level=less, condition=kind)
        )

    air = plausible(Quantity.TEMPERATURE, hour.temperature)
    if air is None:
        missing.append("temperature")
    elif air <= FREEZING_AIR:
        findings.append(Finding(kind="freezing_air", level=unfavourable, value=air))
    elif air < COLD_AIR:
        findings.append(Finding(kind="cold_air", level=less, value=air))

    chance = plausible(
        Quantity.PRECIPITATION_PROBABILITY, hour.precipitation_probability
    )
    amount = plausible(Quantity.PRECIPITATION_AMOUNT, hour.precipitation_amount)
    if chance is None and amount is None:
        missing.append("precipitation")
    if (amount is not None and amount >= RAIN_AMOUNT_UNFAVOURABLE) or (
        chance is not None and chance >= RAIN_CHANCE_UNFAVOURABLE
    ):
        findings.append(
            Finding(kind="rain", level=unfavourable, chance=chance, amount=amount)
        )
    elif chance is not None and chance >= RAIN_CHANCE_LESS:
        findings.append(Finding(kind="rain", level=less, chance=chance, amount=amount))

    speed = plausible(Quantity.WIND_SPEED, hour.wind_speed)
    if speed is None:
        missing.append("wind")
    elif speed >= WIND_LESS:
        findings.append(Finding(kind="wind", level=less, value=speed))
    elif speed < CALM:
        findings.append(Finding(kind="calm", level=less, value=speed))
    gusts = plausible(Quantity.WIND_SPEED, hour.wind_gusts)
    if gusts is None:
        unchecked.append("gusts")
    elif gusts >= GUSTS_LESS:
        findings.append(Finding(kind="gusts", level=less, value=gusts))

    humidity = plausible(Quantity.HUMIDITY, hour.humidity)
    if humidity is None:
        missing.append("humidity")
    elif humidity > HUMIDITY_UNFAVOURABLE:
        findings.append(Finding(kind="humidity", level=unfavourable, value=humidity))
    elif humidity > HUMIDITY_LESS:
        findings.append(Finding(kind="humidity", level=less, value=humidity))
    if hour.dew_point is None or air is None:
        unchecked.append("dew_point")
    elif air - hour.dew_point <= DEW_SPREAD_LESS:
        findings.append(
            Finding(kind="near_dew", level=less, value=air - hour.dew_point)
        )
    # At night there is no sunshine to miss: the dark is the finding.
    if dark is not True:
        radiation = hour.solar_radiation if solar_radiation else None
        if radiation is None:
            unchecked.append("solar_radiation")
        elif radiation < RADIATION_LESS:
            findings.append(Finding(kind="low_sun", level=less, value=radiation))

    if dark:
        findings.append(Finding(kind="dark", level=unfavourable))
    elif dark is None:
        unchecked.append("daylight")

    if any(finding.level is Level.UNFAVOURABLE for finding in findings):
        level = Level.UNFAVOURABLE
    elif missing:
        level = Level.UNKNOWN
    else:
        level = Level.LESS_FAVOURABLE if findings else Level.FAVOURABLE
    return HourVerdict(
        time=time,
        level=level,
        findings=worst_first(findings),
        unchecked=tuple(unchecked),
        missing=tuple(missing),
        night=night,
        dry=(
            "precipitation" not in missing
            and not amount
            and (chance is None or chance < _DRY_CHANCE)
            and kind not in types.PRECIPITATION
        ),
    )


def plan_laundry(
    *,
    now: datetime,
    outdoor: OutdoorData,
    zone: tzinfo | None,
    local_zone: tzinfo,
    policy: FreshnessPolicy = DEFAULT_POLICY,
) -> LaundryPlan:
    """Return what the weather forecast in use says about laundry at `now`.

    `zone` is the time zone the weather answer names, when it could be
    found; without it the answer's offset from UTC stands in, and without
    that `local_zone`, the zone of this installation, for telling the hours
    of the night. Nothing is asked for: the forecast is the one already here.
    """
    now = now.astimezone(UTC)
    weather = outdoor.weather
    in_use = weather_in_use(
        weather, outdoor.weather_received_at, now=now, policy=policy
    )
    if weather is None or in_use is None:
        return LaundryPlan()

    zone = location_zone(zone, weather.utc_offset_seconds)
    days = sun_times(weather, zone)
    hours_zone = zone or local_zone
    rated: dict[datetime, HourVerdict] = {}
    # The wording names days, and a day need not begin with a forecast hour:
    # hours of UTC begin at half past where the offset is five and a half.
    tomorrow = now.astimezone(hours_zone).date() + timedelta(days=1)
    midnight = datetime.combine(tomorrow, clock.min, hours_zone).astimezone(UTC)
    changes = [in_use.expires_at, midnight]
    for hour in weather.hourly:
        time = hour.time
        if time is None or time in rated or time + HOUR <= now:
            continue
        changes += [time, time + HOUR]
        # The middle of the hour decides whether it is dark, so a sunset at
        # 16:40 darkens the hour from 16:00.
        light = is_daytime(time + HOUR / 2, days, zone)
        local = time.astimezone(hours_zone).hour
        rated[time] = rate_hour(
            hour,
            time,
            dark=None if light is None else not light,
            night=not SUGGESTED_FROM <= local < SUGGESTED_UNTIL,
            solar_radiation=weather.supports_solar_radiation is not False,
        )
    return LaundryPlan(
        plan=plan_windows(rated.values(), now=now, minimum=MINIMUM),
        zone=hours_zone,
        # Also a moment that is now: an hour that begins at this very moment
        # leaves a run of exactly the minimum too short a moment later, and
        # a forecast in its last moment of use is gone a moment later.
        next_change_at=min(
            (moment for moment in changes if moment >= now), default=None
        ),
    )
