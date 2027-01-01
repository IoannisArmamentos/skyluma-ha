"""Whether the outdoor air suits ventilating: hours rated, and times.

This judges the outdoor air alone and reads no indoor sensor, so it never says that
a room needs ventilating. That is for the recommendation in `decision/`, which does
not use this. `docs/ventilation-conditions.md` lists the limits.

An hour is unfavourable when any rule says so. Otherwise it is unknown when PM2.5
or the temperature is missing, and otherwise as good as the worst of its rules. The
limits for PM2.5 and cold are the user's, the one for cold with what feedback added.

The index, gusts, precipitation and weather type are optional: when one is
missing its rule is left out and named as not checked.

A favourable hour therefore has nothing outdoors that keeps the recommendation
from being given. Only favourable times are named as good ones. A day without
any has at most one period that is called less favourable: cold is no obstacle
to every household, and no reason to recommend anything either.
"""

from dataclasses import dataclass, replace
from datetime import date, datetime, time as clock, timedelta, tzinfo
from typing import Final

from ..context import OutdoorConditions, Quantity, plausible
from ..decision import VentilationThresholds
from ..decision.models import HOT, VERY_HOT
from ..models import AirQualityReading, WeatherReading
from . import conditions as types
from .activity import ActivityPlan, ForecastHours
from .motorcycle import judge_air_quality
from .plan import (
    HOUR,
    SUGGESTED_FROM,
    SUGGESTED_UNTIL,
    Finding,
    HourVerdict,
    Level,
    Plan,
    StartNow,
    Window,
    is_dry,
    level_of,
    plan_windows,
    spells_on,
    windows_on,
    worst_first,
)

# The shortest time worth naming.
MINIMUM: Final = HOUR
GUSTS_LESS: Final = 14.0
GUSTS_UNFAVOURABLE: Final = 17.0
RAIN_AMOUNT_LESS: Final = 2.0
# How many hours are named of a day without a favourable one, if there are.
_LESS_FAVOURABLE_HOURS: Final = (2, 1)

_TYPES: Final = {
    types.THUNDERSTORM: ("thunderstorm", Level.UNFAVOURABLE),
    types.THUNDERSTORM_HAIL: ("thunderstorm", Level.UNFAVOURABLE),
    types.TORNADO: ("tornado", Level.UNFAVOURABLE),
    types.ASH: ("ash", Level.UNFAVOURABLE),
    types.SMOKE: ("smoke", Level.LESS_FAVOURABLE),
    types.DUST: ("dust", Level.LESS_FAVOURABLE),
}


@dataclass(frozen=True, slots=True, kw_only=True)
class VentilationPlan(ActivityPlan):
    """What the forecasts in use say about the outdoor air for ventilating.

    The start of the plan is the present hour alone, because a window can be
    closed at any moment, and its best and earliest times are favourable ones.
    """

    minimum: timedelta = MINIMUM
    thresholds: VentilationThresholds


def by_day(time: datetime, zone: tzinfo) -> bool:
    """Return whether the hour from `time` lies wholly in the suggested hours.

    Where the offset from UTC is no whole number of hours, an hour that begins
    before 22:00 can end after it.
    """
    start, end = time.astimezone(zone), (time + HOUR).astimezone(zone)
    return (
        start.date() == end.date()
        and start.hour >= SUGGESTED_FROM
        and end.time() <= clock(SUGGESTED_UNTIL)
    )


def rate_hour(  # noqa: PLR0912, PLR0913 - one rule after the other
    hour: WeatherReading,
    time: datetime,
    *,
    pm25: float | None,
    temperature: float | None,
    air_quality: AirQualityReading | None,
    thresholds: VentilationThresholds,
    night: bool,
) -> HourVerdict:
    """Rate the forecast hour that starts at `time`."""
    findings: list[Finding] = []
    unchecked: list[str] = []
    missing: list[str] = []
    unfavourable, less = Level.UNFAVOURABLE, Level.LESS_FAVOURABLE

    if pm25 is None:
        missing.append("pm25")
    elif pm25 >= thresholds.outdoor_pm25_polluted:
        findings.append(Finding(kind="pm25", level=unfavourable, value=pm25))
    elif pm25 > thresholds.outdoor_pm25_clean:
        findings.append(Finding(kind="pm25", level=less, value=pm25))

    if temperature is None:
        missing.append("temperature")
    else:
        if temperature < thresholds.effective_outdoor_temperature_min:
            findings.append(Finding(kind="cold_air", level=less, value=temperature))
        if temperature >= HOT:
            level = unfavourable if temperature >= VERY_HOT else less
            findings.append(Finding(kind="heat", level=level, value=temperature))

    judged = judge_air_quality(air_quality)
    if isinstance(judged, Finding):
        findings.append(judged)
    elif not judged:
        unchecked.append("air_quality")

    kind = types.weather_type(hour.icon, hour.condition_id)
    if kind is None:
        unchecked.append("condition")
    elif kind in _TYPES:
        name, level = _TYPES[kind]
        findings.append(Finding(kind=name, level=level, condition=kind))

    gusts = plausible(Quantity.WIND_SPEED, hour.wind_gusts)
    wind = plausible(Quantity.WIND_SPEED, hour.wind_speed)
    if gusts is None:
        unchecked.append("gusts")
    # No gust is weaker than the wind it belongs to.
    strongest = max((one for one in (gusts, wind) if one is not None), default=0.0)
    if strongest >= GUSTS_LESS:
        level = unfavourable if strongest >= GUSTS_UNFAVOURABLE else less
        name = "gusts" if strongest == gusts else "wind"
        findings.append(Finding(kind=name, level=level, value=strongest))

    amount = plausible(Quantity.PRECIPITATION_AMOUNT, hour.precipitation_amount)
    if amount is None:
        unchecked.append("precipitation")
    elif amount >= RAIN_AMOUNT_LESS:
        findings.append(Finding(kind="rain", level=less, amount=amount))

    return HourVerdict(
        time=time,
        level=level_of(findings, missing),
        findings=worst_first(findings),
        unchecked=tuple(unchecked),
        missing=tuple(missing),
        night=night,
        dry=is_dry(chance=None, amount=amount, kind=kind),
    )


def _present(plan: Plan) -> StartNow:
    """Return the present hour alone, and until when it stays favourable."""
    current = plan.start.current
    if current is None:
        return plan.start
    until = None
    rated = {hour.time: hour for hour in plan.hours}
    moment = current.time
    while (hour := rated.get(moment)) and hour.level is Level.FAVOURABLE:
        until = moment = moment + HOUR
    return StartNow(
        level=current.level,
        findings=tuple(one for one in current.findings if one.level is current.level),
        missing=current.missing if current.level is Level.UNKNOWN else (),
        unchecked=current.unchecked,
        hours=(current,),
        current=current,
        suitable_until=until,
    )


def plan_ventilation(
    forecast: ForecastHours | None,
    *,
    present: OutdoorConditions,
    thresholds: VentilationThresholds,
) -> VentilationPlan:
    """Return what the forecasts in use say about the outdoor air.

    `present` is what the recommendation judges by. The present hour is rated
    by the same PM2.5 and temperature, so that the two never disagree about
    them.
    """
    if forecast is None:
        return VentilationPlan(thresholds=thresholds)
    hours = []
    for hour in forecast.hours:
        air = forecast.air_quality.get(hour.time)
        if hour.time <= forecast.now:
            pm25 = present.pm25.fresh_value
            temperature = present.temperature.fresh_value
        else:
            pm25 = None if air is None else plausible(Quantity.PM25, air.pm25)
            temperature = plausible(Quantity.TEMPERATURE, hour.reading.temperature)
        hours.append(
            rate_hour(
                hour.reading,
                hour.time,
                pm25=pm25,
                temperature=temperature,
                air_quality=air,
                thresholds=thresholds,
                night=not by_day(hour.time, forecast.zone),
            )
        )
    plan = plan_windows(hours, now=forecast.now, minimum=MINIMUM, any_hour=True)
    best = plan.best
    return VentilationPlan(
        plan=replace(
            plan,
            start=_present(plan),
            best=best if best and best.level is Level.FAVOURABLE else None,
            earliest=plan.earliest_favourable,
        ),
        thresholds=thresholds,
        zone=forecast.zone,
        next_change_at=forecast.next_change_with_air_quality,
        uses_air_quality=bool(forecast.air_quality),
    )


def times_on(
    plan: Plan, day: date, *, now: datetime, zone: tzinfo
) -> tuple[Window, ...]:
    """Return the favourable times of a day, best first, or one less favourable.

    Without a favourable time it is the two hours with the fewest kinds of
    drawback, then the least cold or hot ones, then the first. None is named
    for today while less than an hour is left of a favourable one.
    """
    favourable = tuple(
        window
        for window in windows_on(plan, day, now=now, zone=zone)
        if window.level is Level.FAVOURABLE
    )
    current = plan.start.current
    if favourable or (
        current is not None
        and current.fits
        and current.level is Level.FAVOURABLE
        and day == now.astimezone(zone).date()
    ):
        return favourable

    def drawbacks(window: Window) -> tuple[int, float]:
        # Either too cold or too hot: the colder, or hotter, the worse.
        degrees = [
            -(one.value or 0) if one.kind == "cold_air" else (one.value or 0)
            for one in window.findings
            if one.kind in ("cold_air", "heat")
        ]
        return len(window.findings), max(degrees, default=-999)

    for length in _LESS_FAVOURABLE_HOURS:
        if spells := spells_on(plan, day, length, now=now, zone=zone):
            return (min(spells, key=drawbacks),)
    return ()
