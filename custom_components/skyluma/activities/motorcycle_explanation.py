"""Puts what the forecast says about riding a motorcycle into words.

The words speak of the weather only. They never say that riding is safe, nor
that a road is dry, wet or icy: nothing here knows.
"""

from collections.abc import Mapping
from datetime import datetime, timedelta

from .explanation import ENGLISH as SHARED, Explainer, Units
from .motorcycle import MotorcyclePlan
from .plan import HOUR, Finding, HourVerdict, Level, Plan

MILES = "mi"

ENGLISH: Mapping[str, str] = {
    **SHARED,
    "no_forecast": (
        "No weather forecast is in use, so the weather for riding cannot be judged."
    ),
    "start_favourable": (
        "Favourable weather for riding now: the next hour passes every check."
    ),
    "start_favourable_unchecked": (
        "Favourable weather for riding now as far as it could be checked: none "
        "of the checks made for the next hour speaks against it."
    ),
    "start_less_favourable": "Less favourable weather for riding now: {reasons}.",
    "start_unfavourable": "Unfavourable weather for riding now: {reasons}.",
    "start_unknown": "Not enough data to judge the weather for riding now: {reasons}.",
    "current_differs": (
        "This hour alone is {level}, but a ride of an hour reaches into the next."
    ),
    "wind_and_gusts": "Forecast wind up to {wind}, gusts up to {gusts}.",
    "wind_only": "Forecast wind up to {wind}.",
    "gusts_unknown": "The gusts are not known and can be stronger.",
    "none": (
        "No time of at least one hour between {start} and {end} is suitable "
        "in the forecast, which ends {day} at {time}."
    ),
    "none_uncertain": (
        "No time of at least one hour between {start} and {end} was found, "
        "but the forecast, which ends {day} at {time}, does not have the data "
        "to rule one out."
    ),
    "now_until": "now until {time}",
    "too_wet": "{detail}",
    "frostbite": "feels like {value}, a high risk of frostbite",
    "heat": "feels like {value}, hot for riding",
    "cold_air": "air at {value}, cold for riding",
    "near_freezing": "air near or below freezing ({value})",
    "recent_rain": "precipitation forecast for the hours before",
    "visibility": "visibility {value}",
    "air_quality": "air quality {category} ({scale})",
    "scale_european": "European index",
    "scale_us": "US index",
    "category_poor": "poor",
    "category_very-poor": "very poor",
    "category_extremely-poor": "extremely poor",
    "category_unhealthy": "unhealthy",
    "category_very-unhealthy": "very unhealthy",
    "category_hazardous": "hazardous",
    "missing_forecast": "the forecast does not cover all of the next hour",
    "check_visibility": "visibility",
    "check_recent_rain": "precipitation in the hours before",
    "check_air_quality": "air quality",
    "type_fog": "fog",
    "type_mist": "mist",
    # The line under the advice.
    "brief_good": "Low rain risk",
    "brief_wind": "Strong wind",
    "brief_wind_only": "Wind {wind}, gusts unknown",
    "brief_gusts_up_to": "{verdict}, gusts {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    "brief_until": "Until {time}",
    "brief_until_day": "Until {day} {time}",
    "brief_check_visibility": "visibility",
    "brief_check_recent_rain": "recent rain",
    "brief_check_air_quality": "air quality",
    "brief_frostbite": "Extreme cold",
    "brief_heat": "Hot",
    "brief_cold_air": "Cold",
    "brief_near_freezing": "Near freezing",
    "brief_below_freezing": "Freezing",
    "brief_recent_rain": "Recent rain",
    "brief_visibility": "Poor visibility",
    "brief_air_quality": "Poor air quality",
}

# The catalogue of each supported language, by language code.
PHRASES: Mapping[str, Mapping[str, str]] = {"en": ENGLISH}

_METRES_PER_MILE = 1609.344
# About as many characters as a dashboard tile has room for on a phone.
_LINE = 42


class _Explainer(Explainer):
    _english = ENGLISH
    # Which of several reasons in the same hour is the one worth a line.
    _order = (
        "tornado",
        "thunderstorm",
        "freezing_precipitation",
        "snow",
        "ash",
        "frostbite",
        "gusts",
        "wind",
        "visibility",
        "rain",
        "air_quality",
        "squall",
        "fog",
        "near_freezing",
        "recent_rain",
        "cold_air",
        "heat",
        "smoke",
        "dust",
        "dark",
    )

    def __init__(
        self,
        activity: MotorcyclePlan,
        now: datetime,
        phrases: Mapping[str, str],
        units: Units,
    ) -> None:
        super().__init__(activity, now, phrases, units)
        own = {
            "frostbite": self._temperature,
            "heat": self._temperature,
            "near_freezing": self._temperature,
            "visibility": self._distance,
        }
        self._shown |= own
        self._brief_shown |= own

    def _distance(self, metres: float) -> str:
        """Return a visibility, never rounded up to the limit it is below."""
        if self._units.distance == MILES:
            tenths = int(metres / _METRES_PER_MILE * 10)
            if tenths == 0:
                return self._say("less_than", amount=f"0.1 {MILES}")
            return f"{tenths / 10:g} {MILES}"
        return f"{int(metres) // 10 * 10 if metres >= 10 else int(metres)} m"

    def _finding(self, finding: Finding) -> str:
        if finding.kind == "air_quality":
            return self._say(
                "air_quality",
                category=self._say(f"category_{finding.category}"),
                scale=self._say(f"scale_{finding.scale}"),
            )
        return super()._finding(finding)

    def _strongest(self, plan: Plan) -> tuple[float | None, float | None]:
        """Return the highest wind and gust of the hours a ride now takes.

        None when an hour lacks one: the highest known is not the highest.
        """

        def highest(values: list[float | None]) -> float | None:
            known = [value for value in values if value is not None]
            return max(known) if known and len(known) == len(values) else None

        hours = plan.start.hours
        if "forecast" in plan.start.missing:
            return None, None
        return (
            highest([hour.wind for hour in hours]),
            highest([hour.gusts for hour in hours]),
        )

    def _facts(self, plan: Plan) -> list[str]:
        """Return the forecast wind, as far as it was not named as a reason."""
        wind, gusts = self._strongest(plan)
        said = {finding.kind for finding in plan.start.findings}
        if wind is None or "gusts" in said:
            return []
        shown = self._speed(wind)
        if gusts is not None:
            return [self._say("wind_and_gusts", wind=shown, gusts=self._speed(gusts))]
        named = [] if "wind" in said else [self._say("wind_only", wind=shown)]
        return [*named, self._say("gusts_unknown")]

    def _brief_value(self, finding: Finding) -> str | None:
        """Return the value behind a reason, for rain its amount if one is forecast."""
        amount = finding.amount
        if finding.kind == "rain" and amount is not None and amount >= 0.1:
            return self._amount(amount)
        return super()._brief_value(finding)

    def _brief_finding(self, finding: Finding, hour: HourVerdict, plan: Plan) -> str:
        if finding.kind == "near_freezing" and (finding.value or 0) <= 0:
            return self._say("brief_below_freezing")
        return super()._brief_finding(finding, hour, plan)

    def _brief_obstacle(self, plan: Plan) -> tuple[str, str | None]:
        """Return the first thing that gives the level of starting now."""
        level = plan.start.level
        hour, finding = next(
            (
                hour,
                min(decisive, key=lambda one: self._order.index(one.kind)),
            )
            for hour in plan.start.hours
            if (decisive := [one for one in hour.findings if one.level == level])
        )
        return self._brief_finding(finding, hour, plan), self._brief_value(finding)

    def _brief_favourable(self, plan: Plan) -> str:
        """Return what is good, with the gust; or what is not known.

        A gust below the limit can still be strong, so its value is named
        and never called light.
        """
        start = plan.start
        wind, gusts = self._strongest(plan)
        if gusts is None and wind is not None:
            return self._say("brief_wind_only", wind=self._speed(wind))
        if start.unchecked or gusts is None:
            return super()._brief_favourable(plan)
        dry = all(hour.dry for hour in start.hours)
        return self._say(
            "brief_gusts_up_to",
            verdict=self._say("brief_dry" if dry else "brief_good"),
            gusts=self._speed(gusts),
        )

    def _until(self, plan: Plan) -> str | None:
        """Return until when it stays favourable, if the forecast says so.

        Not where it ends, or lacks the data for the hour after: that is no
        change of the weather.
        """
        rated = {hour.time: hour for hour in plan.hours}
        moment = plan.start.hours[0].time
        while (hour := rated.get(moment)) and hour.level is Level.FAVOURABLE:
            moment += HOUR
        if hour is None or hour.level is Level.UNKNOWN:
            return None
        day = self._day(moment - timedelta(microseconds=1))
        time = self._clock(moment)
        if day == self._say("today"):
            return self._say("brief_until", time=time)
        return self._say("brief_until_day", day=day, time=time)

    def _brief_time(self, plan: Plan) -> str | None:
        """Return until when it stays good, or when it next is."""
        level = plan.start.level
        if level is Level.FAVOURABLE:
            return self._until(plan)
        if level is Level.LESS_FAVOURABLE:
            # Another less favourable time would be no reason to wait.
            better = plan.earliest_favourable
            return None if better is None else self._brief_start("better", better, plan)
        first = plan.earliest
        if first is None:
            return None
        key = "good" if first.level is Level.FAVOURABLE else "ok"
        return self._brief_start(key, first, plan)

    def brief(self, plan: Plan) -> str:
        reason, value = self._brief_reason(plan)
        detail = self._brief_time(plan)
        if detail is not None and value is not None:
            line = self._say("brief_valued", reason=reason, value=value, detail=detail)
            if len(line) <= _LINE:
                return line
        detail = detail or value
        if detail is None:
            return reason
        return self._say("brief", reason=reason, detail=detail)


def explain_motorcycle(
    motorcycle: MotorcyclePlan,
    *,
    now: datetime,
    phrases: Mapping[str, str] = ENGLISH,
    units: Units | None = None,
) -> str:
    """Return what the forecast says about riding a motorcycle, in sentences.

    A phrase missing from `phrases` is taken from the English catalogue.
    """
    explainer = _Explainer(motorcycle, now, phrases, units or Units())
    return explainer.explain(motorcycle.plan)


def summarize_motorcycle(
    motorcycle: MotorcyclePlan,
    *,
    now: datetime,
    phrases: Mapping[str, str] = ENGLISH,
    units: Units | None = None,
) -> str:
    """Return the main reason and the next useful time, for one line."""
    explainer = _Explainer(motorcycle, now, phrases, units or Units())
    return explainer.summarize(motorcycle.plan)
