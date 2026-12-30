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
from datetime import UTC, datetime, timedelta, tzinfo
from typing import Final

from ..context import DEFAULT_POLICY, FreshnessPolicy, OutdoorData, Quantity, plausible
from ..models import WeatherReading
from . import conditions as types
from .activity import ActivityPlan, read_forecast
from .plan import (
    Finding,
    HourVerdict,
    Level,
    Plan,
    is_dry,
    level_of,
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
# What spoils laundry that hangs outside. Darkness, frost and humid air only
# keep it from drying.
_SPOILS_LAUNDRY: Final = frozenset(
    {"rain", *_UNFAVOURABLE_TYPES.values()},
)


@dataclass(frozen=True, slots=True, kw_only=True)
class LaundryPlan(ActivityPlan):
    """What the forecast in use says about drying laundry outside."""

    minimum: timedelta = MINIMUM


def first_to_spoil(plan: Plan | None) -> tuple[HourVerdict, Finding] | None:
    """Return the first hour, the present one included, that spoils laundry outside.

    With the gravest reason in that hour. None when the forecast holds no such
    hour, and without a forecast.
    """
    for hour in () if plan is None else plan.hours:
        for finding in hour.findings:
            if finding.level is Level.UNFAVOURABLE and finding.kind in _SPOILS_LAUNDRY:
                return hour, finding
    return None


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

    return HourVerdict(
        time=time,
        level=level_of(findings, missing),
        findings=worst_first(findings),
        unchecked=tuple(unchecked),
        missing=tuple(missing),
        night=night,
        dry=is_dry(chance=chance, amount=amount, kind=kind),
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

    See `read_forecast` for the two time zones.
    """
    now = now.astimezone(UTC)
    forecast = read_forecast(
        now=now, outdoor=outdoor, zone=zone, local_zone=local_zone, policy=policy
    )
    if forecast is None:
        return LaundryPlan()
    return LaundryPlan(
        plan=plan_windows(
            (
                rate_hour(
                    hour.reading,
                    hour.time,
                    dark=hour.dark,
                    night=hour.night,
                    solar_radiation=(
                        forecast.weather.supports_solar_radiation is not False
                    ),
                )
                for hour in forecast.hours
            ),
            now=now,
            minimum=MINIMUM,
        ),
        zone=forecast.zone,
        next_change_at=forecast.next_change_at,
    )
