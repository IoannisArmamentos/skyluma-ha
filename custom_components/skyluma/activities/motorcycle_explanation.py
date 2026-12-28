"""Puts what the forecast says about riding a motorcycle into words.

The words speak of the weather only. They never say that riding is safe, nor
that a road is dry, wet or icy: nothing here knows.
"""

from collections.abc import Mapping, Sequence
from datetime import date, datetime

from . import motorcycle as rules
from .explanation import ENGLISH as SHARED, OVER, Explainer, Units
from .motorcycle import MotorcyclePlan
from .plan import HOUR, Finding, HourVerdict, Level, Plan, Window

FEET = "ft"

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
    # Where no time that is named says so: at night, or a day ahead.
    "latest_start": "Start by {time} for an hour of favourable weather.",
    "too_wet": "{detail}",
    "frostbite": "feels like {value}, a high risk of frostbite",
    "heat": "feels like {value}, hot for riding",
    "cold_air": "air at {value}, cold for riding",
    "near_freezing": "air near or below freezing ({value})",
    # A possibility worked out from the forecast. Nothing here detects ice.
    "ice_possible": (
        "ice is possible: air at {value} with precipitation forecast now or in "
        "the three hours before"
    ),
    "rain_uncertain": "the weather type is rain, but hardly any is forecast",
    "wind_gusts_unknown": "wind {value} with unknown gusts, which can be stronger",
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
    "brief_wind_gusts_unknown": "Gusts unknown",
    "brief_wind_up_to": "Wind {wind}",
    "brief_wind_only": "Wind {wind}, gusts unknown",
    "brief_gusts_up_to": "Gusts {gusts}",
    "brief_valued": "{reason} · {value} · {detail}",
    # Not as bad as now, and not favourable. No promise that it will do.
    "brief_improves_from": "Improves from {time}",
    "brief_improves_at": "Improves at {time}",
    "brief_improves_day": "Improves {day} {time}",
    "brief_check_visibility": "visibility",
    "brief_check_recent_rain": "recent rain",
    "brief_check_air_quality": "air quality",
    "brief_frostbite": "Extreme cold",
    "brief_heat": "Hot",
    "brief_cold_air": "Cold",
    "brief_near_freezing": "Near freezing",
    "brief_ice_possible": "Ice possible",
    "brief_rain_uncertain": "Rain uncertain",
    "brief_below_freezing": "Freezing",
    "brief_recent_rain": "Recent rain",
    "brief_visibility": "Poor visibility",
    "brief_air_quality": "Poor air quality",
    # The line about one day, for a message sent ahead.
    "day_range": "{start}–{end}",  # noqa: RUF001 - a range
    "day_until": "Until {end}",
    "day_two": "{first} and {second}",
    "day_until_two": "{first}, then {second}",
    "day_gusts": "Gusts up to {gusts}",
    "day_wind_only": "Wind up to {wind}, gusts unknown",
}

# The catalogue of each supported language, by language code.
PHRASES: Mapping[str, Mapping[str, str]] = {"en": ENGLISH}

_FEET_PER_METRE = 1 / 0.3048
_WHOLE_TENS_FROM = 100
# How many times of a day the line about it names.
_DAY_TIMES = 2
# About as many characters as a dashboard tile has room for on a phone.
_LINE = 42


class _Explainer(Explainer):
    _english = ENGLISH
    _limits: Mapping[str, tuple[float, ...]] = {
        "temperature": (
            rules.FROSTBITE + OVER,
            0.0 + OVER,
            rules.NEAR_FREEZING + OVER,
            rules.COLD_AIR,
            rules.HEAT + OVER,
        ),
        "speed": (
            rules.WIND_WITHOUT_GUSTS_LESS,
            rules.GUSTS_LESS,
            rules.GUSTS_UNFAVOURABLE,
        ),
        "chance": (rules.RAIN_CHANCE_LESS,),
        "amount": (rules.RAIN_AMOUNT_LESS, rules.RAIN_AMOUNT_UNFAVOURABLE),
        "distance": (rules.VISIBILITY_UNFAVOURABLE, rules.VISIBILITY_LESS),
    }
    # Which of several reasons is worth the line: the gravest of the hours a
    # ride takes, whichever comes first. What can take the grip or the balance
    # comes before what is seen, breathed or felt.
    _order = (
        "tornado",
        "thunderstorm",
        "freezing_precipitation",
        "ice_possible",
        "snow",
        "ash",
        "frostbite",
        "gusts",
        "wind",
        "wind_gusts_unknown",
        "near_freezing",
        "squall",
        "visibility",
        "fog",
        "rain",
        "rain_uncertain",
        "recent_rain",
        "air_quality",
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
            "ice_possible": self._temperature,
            "visibility": self._distance,
            "wind_gusts_unknown": self._speed,
        }
        self._shown |= own
        self._brief_shown |= own

    def _distance(self, metres: float) -> str:
        feet = self._units.distance == FEET
        factor = _FEET_PER_METRE if feet else 1
        digits = -1 if metres * factor >= _WHOLE_TENS_FROM else 0
        shown = self._near("distance", metres, digits, factor)
        return f"{shown} {FEET if feet else 'm'}"

    def _finding(self, finding: Finding) -> str:
        if finding.kind == "air_quality":
            return self._say(
                "air_quality",
                category=self._say(f"category_{finding.category}"),
                scale=self._say(f"scale_{finding.scale}"),
            )
        return super()._finding(finding)

    def _strongest(self, plan: Plan) -> tuple[float | None, float | None]:
        """Return the highest wind and gust of the hours a ride now takes."""
        if "forecast" in plan.start.missing:
            return None, None
        return self._strongest_of(plan.start.hours)

    def _strongest_of(
        self, hours: Sequence[HourVerdict]
    ) -> tuple[float | None, float | None]:
        """Return the highest wind and gust of these hours.

        None when an hour lacks one: the highest known is not the highest.
        """

        def highest(values: list[float | None]) -> float | None:
            known = [value for value in values if value is not None]
            return max(known) if known and len(known) == len(values) else None

        return (
            highest([hour.wind for hour in hours]),
            highest([hour.gusts for hour in hours]),
        )

    def _day_parts(self, plan: Plan, windows: Sequence[Window]) -> list[str]:
        """Return the favourable times, the wind in them and what is not known.

        Less favourable is no statement that riding is advisable, so it is
        no reason to announce a time.
        """
        good = [one for one in windows if one.level is Level.FAVOURABLE]
        if not good:
            return []
        times = sorted(good[:_DAY_TIMES], key=lambda one: one.start)
        said = [
            self._say("day_until", end=self._clock(one.end))
            if one.start <= self._now
            else self._say(
                "day_range", start=self._clock(one.start), end=self._clock(one.end)
            )
            for one in times
        ]
        if len(said) > 1:
            key = "day_until_two" if times[0].start <= self._now else "day_two"
            said = [self._say(key, first=said[0], second=said[1])]
        if not all(one.dry for one in times):
            said.append(self._say("day_hardly_wet"))
        hours = [
            hour
            for hour in plan.hours
            if any(one.start <= hour.time < one.end for one in times)
        ]
        unchecked = dict.fromkeys(name for one in times for name in one.unchecked)
        wind, gusts = self._strongest_of(hours)
        if gusts is not None:
            said.append(self._say("day_gusts", gusts=self._speed(gusts)))
        elif wind is not None:
            said.append(self._say("day_wind_only", wind=self._speed(wind)))
            unchecked.pop("gusts", None)
        return said + self._day_unchecked(tuple(unchecked))

    def _facts(self, plan: Plan) -> list[str]:
        """Return the forecast wind, unless it is a reason, and when to start by."""
        sentences = []
        wind, gusts = self._strongest(plan)
        said = {finding.kind for finding in plan.start.findings}
        if wind is not None and not said & {"gusts", "wind_gusts_unknown"}:
            shown = self._speed(wind)
            if gusts is not None:
                strongest = self._speed(gusts)
                sentences.append(
                    self._say("wind_and_gusts", wind=shown, gusts=strongest)
                )
            else:
                if "wind" not in said:
                    sentences.append(self._say("wind_only", wind=shown))
                sentences.append(self._say("gusts_unknown"))
        if plan.start.level is Level.FAVOURABLE:
            last, good = self._last_start(plan), plan.earliest_favourable
            # A time under way is named with its last start further on.
            if good is None or good.start > self._now or good.end - HOUR != last:
                sentences.append(self._say("latest_start", time=self._when(last)))
        return sentences

    def _brief_value(self, finding: Finding) -> str | None:
        """Return the value behind a reason, for rain its amount if one is forecast."""
        amount = finding.amount
        if finding.kind == "rain" and amount is not None and amount >= 0.1:
            return self._amount(amount)
        if finding.kind == "wind_gusts_unknown" and finding.value is not None:
            # Said to be the wind, so that it is not read as the gust.
            return self._say("brief_wind_up_to", wind=self._speed(finding.value))
        return super()._brief_value(finding)

    def _brief_finding(self, finding: Finding, hour: HourVerdict, plan: Plan) -> str:
        if finding.kind == "near_freezing" and (finding.value or 0) <= 0:
            return self._say("brief_below_freezing")
        return super()._brief_finding(finding, hour, plan)

    def _brief_obstacle(self, plan: Plan) -> tuple[str, str | None]:
        """Return the gravest reason, and the first hour it applies to."""
        worst = min(plan.start.findings, key=lambda one: self._order.index(one.kind))
        hour, first = next(
            (hour, finding)
            for hour in plan.start.hours
            for finding in hour.findings
            if (finding.kind, finding.level) == (worst.kind, worst.level)
        )
        # Rain is named with its hour, so its value is that hour's as well.
        value = first if worst.kind == "rain" else worst
        return self._brief_finding(value, hour, plan), self._brief_value(value)

    def _brief_reason(self, plan: Plan) -> tuple[str, str | None]:
        """Return the reason and its value; when favourable, that of the gusts.

        A gust below the limit can still be strong, so its value is named
        and never called light.
        """
        reason, value = super()._brief_reason(plan)
        start = plan.start
        if start.level is Level.FAVOURABLE and not start.unchecked:
            _, gusts = self._strongest(plan)
            if gusts is not None:
                value = self._say("brief_gusts_up_to", gusts=self._speed(gusts))
        return reason, value

    def _brief_favourable(self, plan: Plan) -> str:
        """Return what is good, or what is not known."""
        start = plan.start
        wind, gusts = self._strongest(plan)
        if gusts is None and wind is not None:
            return self._say("brief_wind_only", wind=self._speed(wind))
        if start.unchecked:
            return super()._brief_favourable(plan)
        dry = all(hour.dry for hour in start.hours)
        return self._say("brief_dry" if dry else "brief_good")

    def _last_start(self, plan: Plan) -> datetime:
        """Return the last moment to start a ride that stays favourable throughout.

        As far as the forecast can tell: a later one is less good, or takes
        an hour that cannot be judged.
        """
        rated = {hour.time: hour for hour in plan.hours}
        moment = plan.start.hours[0].time
        while (hour := rated.get(moment)) and hour.level is Level.FAVOURABLE:
            moment += HOUR
        return moment - plan.minimum

    def _when(self, moment: datetime) -> str:
        day, time = self._day(moment), self._clock(moment)
        return time if day == self._say("today") else f"{day} {time}"

    def _brief_time(self, plan: Plan) -> str | None:
        """Return by when to start while it is good, or when it next is."""
        level = plan.start.level
        if level is Level.FAVOURABLE:
            return self._say("brief_start_by", time=self._when(self._last_start(plan)))
        if level is Level.LESS_FAVOURABLE:
            # Another less favourable time would be no reason to wait.
            better = plan.earliest_favourable
            return None if better is None else self._brief_start("better", better, plan)
        first = plan.earliest
        if first is None:
            return None
        if first.level is Level.FAVOURABLE:
            return self._brief_start("good", first, plan)
        # What is not known now cannot be said to improve.
        if level is Level.UNKNOWN:
            return None
        return self._brief_start("improves", first, plan)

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


def motorcycle_on(
    motorcycle: MotorcyclePlan,
    *,
    day: date,
    now: datetime,
    phrases: Mapping[str, str] = ENGLISH,
    units: Units | None = None,
) -> str | None:
    """Return the favourable times of that day with their wind, None if none."""
    explainer = _Explainer(motorcycle, now, phrases, units or Units())
    return explainer.on(motorcycle.plan, day)
