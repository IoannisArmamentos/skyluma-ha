"""Whether the forecast weather suits riding a motorcycle: hours rated, and times.

Plain Python. The rules and their limits are those of the motorcycle activity
in the SkyLuma web application's activity planner, with its default settings.
They judge the weather. None says that riding is safe or what the road is
like: no data about roads is read.

An hour is unfavourable when
- the weather type is a thunderstorm, freezing rain or drizzle, snow, sleet,
  a tornado or volcanic ash,
- it feels like -28 °C or colder,
- 2 mm of precipitation or more is forecast,
- the air is at 3 °C or below and precipitation is forecast for the hour or was
  for one of the three before: ice is possible, though nothing here sees it,
- gusts reach 17 m/s,
- the visibility is below 100 m, or
- the air quality is "very poor" or worse on the European index, or "very
  unhealthy" or worse on the US one.

Otherwise it is unknown when temperature, precipitation or wind is missing,
and never favourable by default. Otherwise it is less favourable when
- the weather type is squalls, smoke or dust,
- it feels warmer than 30 °C,
- the air is below 8 °C, or at 3 °C or below, which is named apart,
- the weather type is rain while hardly any is forecast,
- 0.1 mm of precipitation or more is forecast, or its chance is 30 % or more,
- 0.1 mm or more, or snow or freezing rain, was forecast for one of the three
  hours before,
- gusts reach 14 m/s, or the sustained wind 9 m/s while the gust is not known,
- the visibility is below 1000 m, or is not known and the weather type is fog
  or mist,
- the air quality is "poor" on the European index or "unhealthy" on the US
  one, or
- the sun is down.

Weather type, recent precipitation, gusts, visibility, air quality and
daylight are optional: when one is missing its rule is left out and named as
not checked, so that "not checked" never reads as "fine".

What differs from the application, on purpose, uses its limits and no others;
`docs/motorcycle.md` gives the reasons. The limits for gusts apply to the gust
or the sustained wind of the hour, whichever is higher: a gust is never weaker
than the wind it belongs to, so a sustained wind of 16 m/s reaches the limit
of 14 m/s also when the forecast has no gust. Below that, wind from 9 m/s
without a gust is less favourable, as a careful assumption: the gust that is
not known could be above the limit. It is never estimated.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, tzinfo
from typing import Final

from ..context import (
    DEFAULT_POLICY,
    FreshnessPolicy,
    OutdoorData,
    Quantity,
    air_quality_in_use,
    plausible,
    weather_in_use,
)
from ..models import AirQualityReading, WeatherData, WeatherReading
from . import conditions as types
from .activity import ActivityPlan, read_forecast
from .plan import (
    HOUR,
    Finding,
    HourVerdict,
    Level,
    is_dry,
    level_of,
    plan_windows,
    worst_first,
)

# The shortest time worth suggesting.
MINIMUM: Final = timedelta(hours=1)

FROSTBITE: Final = -28.0
HEAT: Final = 30.0
COLD_AIR: Final = 8.0
NEAR_FREEZING: Final = 3.0
RAIN_AMOUNT_UNFAVOURABLE: Final = 2.0
RAIN_AMOUNT_LESS: Final = 0.1
RAIN_CHANCE_LESS: Final = 30.0
GUSTS_UNFAVOURABLE: Final = 17.0
GUSTS_LESS: Final = 14.0
# Sustained wind that counts while the gust is not known. The application's step
# for cycling.
WIND_WITHOUT_GUSTS_LESS: Final = 9.0
VISIBILITY_UNFAVOURABLE: Final = 100.0
VISIBILITY_LESS: Final = 1000.0
# How many hours before an hour are looked at for precipitation.
RECENT_HOURS: Final = 3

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
_FOGGY: Final = frozenset({types.FOG, types.MIST})
# A provider gives these types only for more than the least amount that counts.
_RAIN: Final = frozenset({types.RAIN, types.RAIN_SHOWERS})
_FROZEN: Final = frozenset({"freezing_precipitation", "snow"})
# The categories of each index that count, by the level they give.
_AIR_QUALITY: Final = {
    "european": {
        "poor": Level.LESS_FAVOURABLE,
        "very-poor": Level.UNFAVOURABLE,
        "extremely-poor": Level.UNFAVOURABLE,
    },
    "us": {
        "unhealthy": Level.LESS_FAVOURABLE,
        "very-unhealthy": Level.UNFAVOURABLE,
        "hazardous": Level.UNFAVOURABLE,
    },
}

# Whether precipitation that counts was forecast for hours, by their start.
# None for an hour whose forecast does not settle it.
type Precipitation = Mapping[datetime, bool | None]


@dataclass(frozen=True, slots=True, kw_only=True)
class MotorcyclePlan(ActivityPlan):
    """What the forecasts in use say about riding a motorcycle."""

    minimum: timedelta = MINIMUM


def judge_air_quality(reading: AirQualityReading | None) -> Finding | bool:
    """Return the worst that either index says, else whether any is known."""
    if reading is None:
        return False
    known = {
        "european": reading.european_aqi_category,
        "us": reading.us_aqi_category,
    }
    found = worst_first(
        Finding(kind="air_quality", level=level, scale=scale, category=category)
        for scale, category in known.items()
        if category is not None
        and (level := _AIR_QUALITY[scale].get(category)) is not None
    )
    return found[0] if found else any(known.values())


def _precipitates(hour: WeatherReading) -> bool | None:
    """Return whether precipitation that counts is forecast for an hour.

    None when there is no amount, or the weather type is rain without one.
    """
    kind = types.weather_type(hour.icon, hour.condition_id)
    if _UNFAVOURABLE_TYPES.get(kind or "") in _FROZEN:
        return True
    amount = plausible(Quantity.PRECIPITATION_AMOUNT, hour.precipitation_amount)
    if amount is not None and amount >= RAIN_AMOUNT_LESS:
        return True
    return None if amount is None or kind in _RAIN else False


def _recently(time: datetime, precipitation: Precipitation) -> bool | None:
    """Return whether precipitation was forecast for the hours before `time`.

    None when nothing says so and not all of them are known.
    """
    before = [
        precipitation.get(time - back * HOUR) for back in range(1, RECENT_HOURS + 1)
    ]
    if True in before:
        return True
    return None if None in before else False


def rate_hour(  # noqa: PLR0912, PLR0913, PLR0915 - one rule after the other
    hour: WeatherReading,
    time: datetime,
    *,
    dark: bool | None,
    night: bool,
    precipitation: Precipitation,
    air_quality: AirQualityReading | None,
) -> HourVerdict:
    """Rate the forecast hour that starts at `time`.

    `dark` says whether the sun is down, None when that is not known.
    `precipitation` tells of the hours before, as far as known.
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
    # Without an apparent temperature the air's stands in for it.
    feels = air if hour.apparent_temperature is None else hour.apparent_temperature
    if air is None:
        missing.append("temperature")
    if feels is not None:
        if feels <= FROSTBITE:
            findings.append(Finding(kind="frostbite", level=unfavourable, value=feels))
        elif feels > HEAT:
            findings.append(Finding(kind="heat", level=less, value=feels))
    if air is not None and air < COLD_AIR:
        findings.append(Finding(kind="cold_air", level=less, value=air))

    chance = plausible(
        Quantity.PRECIPITATION_PROBABILITY, hour.precipitation_probability
    )
    amount = plausible(Quantity.PRECIPITATION_AMOUNT, hour.precipitation_amount)
    if chance is None and amount is None:
        missing.append("precipitation")
    if amount is not None and amount >= RAIN_AMOUNT_UNFAVOURABLE:
        findings.append(
            Finding(kind="rain", level=unfavourable, chance=chance, amount=amount)
        )
    elif (amount is not None and amount >= RAIN_AMOUNT_LESS) or (
        chance is not None and chance >= RAIN_CHANCE_LESS
    ):
        findings.append(Finding(kind="rain", level=less, chance=chance, amount=amount))
    elif kind in _RAIN:
        findings.append(Finding(kind="rain_uncertain", level=less))
    raining = any(finding.kind == "rain" for finding in findings)
    near_freezing = air is not None and air <= NEAR_FREEZING
    recently = _recently(time, precipitation)
    if recently is None and (near_freezing or not raining):
        unchecked.append("recent_rain")
    elif recently and not raining:
        findings.append(Finding(kind="recent_rain", level=less))
    if near_freezing:
        findings.append(
            Finding(kind="ice_possible", level=unfavourable, value=air)
            if recently or _precipitates(hour)
            else Finding(kind="near_freezing", level=less, value=air)
        )

    speed = plausible(Quantity.WIND_SPEED, hour.wind_speed)
    if speed is None:
        missing.append("wind")
    gusts = plausible(Quantity.WIND_SPEED, hour.wind_gusts)
    if gusts is None:
        unchecked.append("gusts")
    # No gust is weaker than the wind it belongs to.
    strongest = max((one for one in (gusts, speed) if one is not None), default=0.0)
    if strongest >= GUSTS_LESS:
        findings.append(
            Finding(
                kind="gusts" if strongest == gusts else "wind",
                level=unfavourable if strongest >= GUSTS_UNFAVOURABLE else less,
                value=strongest,
            )
        )
    elif gusts is None and strongest >= WIND_WITHOUT_GUSTS_LESS:
        findings.append(Finding(kind="wind_gusts_unknown", level=less, value=speed))

    visibility = hour.visibility
    if visibility is None:
        # Fog says that the view is reduced, not whether it is below 100 m.
        unchecked.append("visibility")
        if kind in _FOGGY:
            findings.append(Finding(kind="fog", level=less, condition=kind))
    elif visibility < VISIBILITY_LESS:
        findings.append(
            Finding(
                kind="visibility",
                level=unfavourable if visibility < VISIBILITY_UNFAVOURABLE else less,
                value=visibility,
            )
        )

    judged = judge_air_quality(air_quality)
    if isinstance(judged, Finding):
        findings.append(judged)
    elif not judged:
        unchecked.append("air_quality")

    if dark:
        findings.append(Finding(kind="dark", level=less))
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
        wind=speed,
        gusts=gusts,
    )


def _precipitation(weather: WeatherData) -> Precipitation:
    return {
        hour.time: _precipitates(hour)
        for hour in weather.hourly
        if hour.time is not None
    }


def remember_precipitation(
    known: Precipitation,
    *,
    now: datetime,
    outdoor: OutdoorData,
    policy: FreshnessPolicy = DEFAULT_POLICY,
) -> Precipitation:
    """Return whether it precipitated, by forecast, in the hours up to the present.

    A new answer begins with the present hour, so what was forecast for the
    hours before it is only known if it was kept. `known` is what this
    returned last; nothing older than the rule looks back is kept.
    """
    now = now.astimezone(UTC)
    weather = outdoor.weather
    current: Precipitation = {}
    if weather is not None and weather_in_use(
        weather, outdoor.weather_received_at, now=now, policy=policy
    ):
        current = _precipitation(weather)
    oldest = now - (RECENT_HOURS + 1) * HOUR
    return {
        time: wet for time, wet in {**known, **current}.items() if oldest < time <= now
    }


def plan_motorcycle(  # noqa: PLR0913 - the forecasts, the clock and two zones
    *,
    now: datetime,
    outdoor: OutdoorData,
    zone: tzinfo | None,
    local_zone: tzinfo,
    earlier: Precipitation | None = None,
    policy: FreshnessPolicy = DEFAULT_POLICY,
) -> MotorcyclePlan:
    """Return what the forecasts in use say about riding at `now`.

    `earlier` is what `remember_precipitation` kept of earlier answers. See
    `read_forecast` for the two time zones.
    """
    now = now.astimezone(UTC)
    forecast = read_forecast(
        now=now, outdoor=outdoor, zone=zone, local_zone=local_zone, policy=policy
    )
    if outdoor.weather is None or forecast is None:
        return MotorcyclePlan()
    changes = [forecast.next_change_at]
    air_quality: dict[datetime, AirQualityReading] = {}
    in_use = air_quality_in_use(
        outdoor.environment, outdoor.environment_received_at, now=now, policy=policy
    )
    if outdoor.environment is not None and in_use is not None:
        air_quality = {reading.time: reading for reading in outdoor.environment.hourly}
        changes.append(in_use[1])
    precipitation = {**(earlier or {}), **_precipitation(outdoor.weather)}
    return MotorcyclePlan(
        plan=plan_windows(
            (
                rate_hour(
                    hour.reading,
                    hour.time,
                    dark=hour.dark,
                    night=hour.night,
                    precipitation=precipitation,
                    air_quality=air_quality.get(hour.time),
                )
                for hour in forecast.hours
            ),
            now=now,
            minimum=MINIMUM,
            # The weather of a ride at night is judged like any other.
            any_hour=True,
        ),
        zone=forecast.zone,
        next_change_at=min(
            (moment for moment in changes if moment is not None), default=None
        ),
        uses_air_quality=bool(air_quality),
    )
