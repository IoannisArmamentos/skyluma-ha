"""Puts what the forecasts say about the outdoor air for ventilating into words.

The words speak of the outdoor air only. They never say that a room should be
ventilated, and a time that is not favourable is always called less favourable.
"""

from collections.abc import Mapping, Sequence
from datetime import date, datetime

from ..decision.models import HOT, VERY_HOT
from ..languages import LANGUAGES
from . import ventilation as rules
from .explanation import ENGLISH as SHARED, OVER, Explainer, Units
from .plan import HOUR, Finding, Level, Plan, Window
from .ventilation import VentilationPlan, times_on

ENGLISH: Mapping[str, str] = {
    **SHARED,
    "no_forecast": (
        "No weather forecast is in use, so the outdoor conditions for ventilating "
        "cannot be judged."
    ),
    "start_favourable": "Outdoor conditions are favourable for ventilating this hour.",
    "start_favourable_unchecked": (
        "Outdoor conditions are favourable for ventilating this hour, as far as "
        "they could be checked."
    ),
    "start_less_favourable": (
        "Outdoor conditions are less favourable for ventilating this hour: {reasons}."
    ),
    "start_unfavourable": (
        "Outdoor conditions are unfavourable for ventilating this hour: {reasons}."
    ),
    "start_unknown": (
        "Not enough data to judge the outdoor conditions this hour: {reasons}."
    ),
    "best": "Best outdoor conditions in the forecast: {window}.",
    "earlier": "Favourable before that: {window}.",
    "now_until": "now until {time}",
    "none": (
        "No favourable time between {start} and {end} in the forecast, which ends "
        "{day} at {time}."
    ),
    "none_uncertain": (
        "No favourable time between {start} and {end} was found, but the forecast, "
        "which ends {day} at {time}, does not have the data to rule one out."
    ),
    # While the present hour is favourable, but too little is left of it.
    "none_later": (
        "No later favourable time between {start} and {end} in the forecast, which "
        "ends {day} at {time}."
    ),
    "none_later_uncertain": (
        "No later favourable time between {start} and {end} was found, but the "
        "forecast, which ends {day} at {time}, does not have the data to rule one "
        "out."
    ),
    "missing_forecast": "the forecast does not cover it",
    # What this never says otherwise.
    "outdoors_only": (
        "This is about the outdoor air only, not about whether your rooms need "
        "ventilating."
    ),
    "pm25": "outdoor PM2.5 of {value}",
    "cold_air": "{value} outside, below your minimum of {minimum}",
    "minimum_raised": "{minimum}, raised from {configured} by your feedback",
    "heat": "{value} outside, hot",
    "name_pm25": "outdoor PM2.5",
    "check_precipitation": "precipitation",
    # The line under the state.
    "brief_good_air": "Good outdoor air",
    # Where something about it is not known.
    "brief_good": "Good outdoor air",
    "brief_dry": "Good outdoor air",
    "brief_until": "Until {time}",
    "brief_until_day": "Until {day} {time}",
    "brief_throughout": "Throughout the forecast",
    "brief_good_day": "Good {day} {time}",
    "brief_pm25": "Outdoor PM2.5 {value}",
    "brief_cold_air": "{value}, below {minimum} minimum",
    "brief_heat": "Hot, {value}",
    "brief_check_precipitation": "rain",
    # The line about one day.
    "day_until": "until {end}",
    "day_favourable": "Favourable {times}",
    "day_less_favourable": "Less favourable {times}",
}

# The catalogue of each supported language, by language code.
PHRASES: Mapping[str, Mapping[str, str]] = {
    "en": ENGLISH,
    **{
        code: {**words.laundry, **words.ventilation}
        for code, words in LANGUAGES.items()
        if words.ventilation
    },
}

# How many reasons the line about a less favourable time names.
_DAY_REASONS = 2


class _Explainer(Explainer):
    _english = ENGLISH
    # Which of several reasons in the same hour is worth the line.
    _order = (
        "tornado",
        "thunderstorm",
        "ash",
        "pm25",
        "air_quality",
        "gusts",
        "wind",
        "smoke",
        "dust",
        "heat",
        "cold_air",
        "rain",
    )

    def __init__(
        self,
        activity: VentilationPlan,
        now: datetime,
        phrases: Mapping[str, str],
        units: Units,
    ) -> None:
        super().__init__(activity, now, phrases, units)
        self._thresholds = limits = activity.thresholds
        self._limits = {
            "temperature": (
                limits.effective_outdoor_temperature_min,
                limits.outdoor_temperature_min,
                HOT,
                VERY_HOT,
            ),
            "speed": (rules.GUSTS_LESS, rules.GUSTS_UNFAVOURABLE),
            "amount": (rules.RAIN_AMOUNT_LESS,),
            "pm25": (limits.outdoor_pm25_clean + OVER, limits.outdoor_pm25_polluted),
        }
        own = {
            "pm25": self._concentration,
            "cold_air": self._temperature,
            "heat": self._temperature,
        }
        self._shown |= own
        self._brief_shown |= own

    def _concentration(self, value: float) -> str:
        return f"{self._near('pm25', value, 0)} μg/m³"

    def _finding(self, finding: Finding) -> str:
        if finding.kind != "cold_air" or finding.value is None:
            return super()._finding(finding)
        limits = self._thresholds
        minimum = self._temperature(limits.effective_outdoor_temperature_min)
        if limits.outdoor_temperature_adjustment:
            configured = self._temperature(limits.outdoor_temperature_min)
            minimum = self._say(
                "minimum_raised", minimum=minimum, configured=configured
            )
        value = self._temperature(finding.value)
        return self._say("cold_air", value=value, minimum=minimum)

    def _uncertain(self, plan: Plan) -> bool:
        """Return whether hours that are missing or unknown could be favourable."""
        rated = {hour.time: hour for hour in plan.hours}
        # Also the hours from now on that are missing before the first one.
        moment = plan.hours[-1].time
        while moment + HOUR > self._now:
            hour = rated.get(moment)
            unknown = hour is None or hour.level is Level.UNKNOWN
            if unknown and rules.by_day(moment, self._zone):
                return True
            moment -= HOUR
        return plan.hours_considered == 0

    def _none(self, plan: Plan) -> str:
        if plan.start.level is not Level.FAVOURABLE:
            return super()._none(plan)
        return "none_later_uncertain" if self._uncertain(plan) else "none_later"

    def _brief_name(self, finding: Finding) -> str:
        if finding.kind not in ("pm25", "cold_air", "heat") or finding.value is None:
            return super()._brief_name(finding)
        minimum = self._thresholds.effective_outdoor_temperature_min
        return self._say(
            f"brief_{finding.kind}",
            value=self._shown[finding.kind](finding.value),
            minimum=self._temperature(minimum),
        )

    def _brief_value(self, finding: Finding) -> str | None:
        """Return the value behind a reason that does not hold it already."""
        if finding.kind in ("pm25", "cold_air", "heat"):
            return None
        return super()._brief_value(finding)

    def _brief_favourable(self, plan: Plan) -> str:
        if plan.start.unchecked:
            return super()._brief_favourable(plan)
        return self._say("brief_good_air")

    def _brief_time(self, plan: Plan) -> str | None:
        """Return until when it stays favourable, or when it is next."""
        until = plan.start.suitable_until
        if until is not None:
            if until > plan.hours[-1].time:
                return self._say("brief_throughout")
            day, time = self._day(until), self._clock(until)
            if day == self._say("today"):
                return self._say("brief_until", time=time)
            return self._say("brief_until_day", day=day, time=time)
        if plan.earliest is None:
            return None
        better = plan.start.level is Level.LESS_FAVOURABLE
        return self._brief_start("better" if better else "good", plan.earliest, plan)

    def on(self, plan: Plan | None, day: date) -> str | None:
        """Return the favourable times of a day, or one that is less favourable."""
        if plan is None:
            return None
        times = times_on(plan, day, now=self._now, zone=self._zone)
        return " · ".join(self._day_parts(plan, times)) if times else None

    def _day_parts(self, plan: Plan, windows: Sequence[Window]) -> list[str]:
        times = self._day_times(windows)
        said = [self._say(f"day_{times[0].level}", times=self._day_range(times))]
        ordered = sorted(times[0].findings, key=lambda one: self._order.index(one.kind))
        said += [self._brief_name(one) for one in ordered[:_DAY_REASONS]]
        names = dict.fromkeys(name for one in times for name in one.unchecked)
        return said + self._day_unchecked(tuple(names))

    def text(self, plan: Plan) -> str:
        return f"{super().text(plan)} {self._say('outdoors_only')}"


def explain_ventilation(
    ventilation: VentilationPlan,
    *,
    now: datetime,
    phrases: Mapping[str, str] = ENGLISH,
    units: Units | None = None,
) -> str:
    """Return what the forecasts say about the outdoor air, in sentences.

    A phrase missing from `phrases` is taken from the English catalogue.
    """
    explainer = _Explainer(ventilation, now, phrases, units or Units())
    return explainer.explain(ventilation.plan)


def summarize_ventilation(
    ventilation: VentilationPlan,
    *,
    now: datetime,
    phrases: Mapping[str, str] = ENGLISH,
    units: Units | None = None,
) -> str:
    """Return the main reason, and until or from when it is good, for one line."""
    explainer = _Explainer(ventilation, now, phrases, units or Units())
    return explainer.summarize(ventilation.plan)


def ventilation_on(
    ventilation: VentilationPlan,
    *,
    day: date,
    now: datetime,
    phrases: Mapping[str, str] = ENGLISH,
    units: Units | None = None,
) -> str | None:
    """Return the times of that day and how good they are, None if there are none."""
    explainer = _Explainer(ventilation, now, phrases, units or Units())
    return explainer.on(ventilation.plan, day)
