"""Puts what the forecast says about drying laundry into words.

The wording lives in a catalogue of phrases, one per language, as for the
ventilation decision. The rules work in °C, m/s and mm; values are shown in
the units asked for, and times in the time zone the hours were counted in.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, tzinfo

from .laundry import LaundryPlan
from .plan import HOUR, SUGGESTED_FROM, SUGGESTED_UNTIL, Finding, Level, Plan, Window

CELSIUS = "°C"
FAHRENHEIT = "°F"
MILES_PER_HOUR = "mph"
INCHES = "in"


@dataclass(frozen=True, slots=True, kw_only=True)
class Units:
    """The units values are shown in: °C or °F, m/s or mph, mm or in."""

    temperature: str = CELSIUS
    wind_speed: str = "m/s"
    precipitation: str = "mm"


ENGLISH: Mapping[str, str] = {
    "no_forecast": (
        "No weather forecast is in use, so drying laundry outside cannot be judged."
    ),
    "start_favourable": (
        "Favourable for hanging laundry out now: the next {hours} hours pass "
        "every check."
    ),
    # Said instead when an optional check could not be made in those hours:
    # what was not looked at did not pass.
    "start_favourable_unchecked": (
        "Favourable for hanging laundry out now as far as it could be checked: "
        "none of the checks made for the next {hours} hours speaks against it."
    ),
    "start_less_favourable": (
        "Less favourable for hanging laundry out now: {reasons}."
    ),
    "start_unfavourable": "Unfavourable for hanging laundry out now: {reasons}.",
    "start_unknown": "Not enough data to judge hanging laundry out now: {reasons}.",
    "current_differs": (
        "This hour alone is {level}, but laundry needs {hours} suitable hours in a row."
    ),
    "best": "Best time in the forecast: {window}, {level}.",
    "best_because": "Best time in the forecast: {window}, {level} ({reasons}).",
    "earlier": "Earlier: {window}, {level}.",
    "earlier_because": "Earlier: {window}, {level} ({reasons}).",
    "none": (
        "No time of at least {hours} hours between {start} and {end} is "
        "suitable in the forecast, which ends {day} at {time}."
    ),
    "limits": "Main limits: {reasons}.",
    "not_checked": "Not checked: {checks}.",
    "later": "{reason}, from {time}",
    "next_reason": "; ",
    "and": " and ",
    "now_until": "now until {time}",
    "now_until_day": "now until {day} {time}",
    "range": "{day} {start} to {end}",
    "today": "today",
    "tomorrow": "tomorrow",
    "weekdays": "Monday,Tuesday,Wednesday,Thursday,Friday,Saturday,Sunday",
    "level_favourable": "favourable",
    "level_less_favourable": "less favourable",
    "level_unfavourable": "unfavourable",
    "level_unknown": "not judged",
    "condition": "{condition} forecast",
    "freezing_air": "air at {value}, laundry would freeze",
    "cold_air": "air at {value}, laundry dries slowly",
    "too_wet": "too wet ({detail})",
    "rain_chance": "{chance}% chance of precipitation",
    "rain_amount": "up to {amount} per hour",
    "wind": "wind {value}",
    "calm": "little wind ({value})",
    "gusts": "gusts {value}",
    "humidity": "humidity {value}%",
    "near_dew": "air within {value} of the dew point",
    "low_sun": "little sunshine ({value} W/m²)",
    "dark": "after dark",
    "outside_suggested_hours": "outside the hours from {start} to {end}",
    "missing": "no {name} forecast",
    # A gap inside the forecast and a forecast that ends too soon.
    "missing_forecast": "the forecast does not cover all of the next {hours} hours",
    "name_temperature": "temperature",
    "name_precipitation": "precipitation",
    "name_wind": "wind",
    "name_humidity": "humidity",
    "check_condition": "the weather type",
    "check_gusts": "gusts",
    "check_dew_point": "dew point",
    "check_solar_radiation": "sunshine",
    "check_daylight": "daylight",
    "type_thunderstorm": "thunderstorm",
    "type_thunderstorm_hail": "thunderstorm with hail",
    "type_freezing_rain": "freezing rain",
    "type_freezing_drizzle": "freezing drizzle",
    "type_snow": "snow",
    "type_snow_showers": "snow showers",
    "type_sleet": "sleet",
    "type_tornado": "tornado",
    "type_ash": "volcanic ash",
    "type_squall": "squalls",
    "type_smoke": "smoke",
    "type_dust": "dust or sand",
}

# The catalogue of each supported language, by language code.
PHRASES: Mapping[str, Mapping[str, str]] = {"en": ENGLISH}

_MPH_PER_METRE_PER_SECOND = 2.236936
_MM_PER_INCH = 25.4
_MENTIONED_CHANCE = 20
_MENTIONED_AMOUNT = 0.1


def _number(value: float, digits: int = 1) -> str:
    return f"{round(value, digits) + 0:g}"


class _Explainer:
    def __init__(
        self,
        laundry: LaundryPlan,
        now: datetime,
        phrases: Mapping[str, str],
        units: Units,
    ) -> None:
        self._zone: tzinfo = laundry.zone
        self._now = now
        self._phrases = phrases
        self._units = units

    def _say(self, key: str, **values: str) -> str:
        return self._phrases.get(key, ENGLISH[key]).format(**values)

    def _temperature(self, celsius: float) -> str:
        unit = self._units.temperature
        shown = celsius * 9 / 5 + 32 if unit == FAHRENHEIT else celsius
        return f"{_number(shown, 0)} {unit}"

    def _difference(self, celsius: float) -> str:
        unit = self._units.temperature
        return f"{_number(celsius * 9 / 5 if unit == FAHRENHEIT else celsius)} {unit}"

    def _speed(self, metres_per_second: float) -> str:
        if self._units.wind_speed == MILES_PER_HOUR:
            mph = _number(metres_per_second * _MPH_PER_METRE_PER_SECOND, 0)
            return f"{mph} {MILES_PER_HOUR}"
        return f"{_number(metres_per_second)} m/s"

    def _amount(self, millimetres: float) -> str:
        if self._units.precipitation == INCHES:
            return f"{_number(millimetres / _MM_PER_INCH, 2)} {INCHES}"
        return f"{_number(millimetres)} mm"

    def _clock(self, moment: datetime) -> str:
        local = moment.astimezone(self._zone)
        text = f"{local:%H:%M}"
        # A time the clock shows twice, when it is set back, gets the name
        # of its zone: "02:30 CEST" and "02:30 CET".
        other = local.replace(fold=1 - local.fold)
        if other.utcoffset() != local.utcoffset() and (name := local.tzname()):
            return f"{text} {name}"
        return text

    def _hour_of_day(self, hour: int) -> str:
        return f"{hour:02d}:00"

    def _day(self, moment: datetime) -> str:
        day = moment.astimezone(self._zone).date()
        ahead = (day - self._now.astimezone(self._zone).date()).days
        if ahead == 0:
            return self._say("today")
        if ahead == 1:
            return self._say("tomorrow")
        return self._say("weekdays").split(",")[day.weekday()]

    def _rain(self, finding: Finding) -> str:
        parts = []
        if finding.chance is not None and finding.chance >= _MENTIONED_CHANCE:
            parts.append(self._say("rain_chance", chance=_number(finding.chance, 0)))
        if finding.amount is not None and finding.amount >= _MENTIONED_AMOUNT:
            parts.append(self._say("rain_amount", amount=self._amount(finding.amount)))
        # One of the two is always there: a finding is made of nothing less.
        detail = ", ".join(parts)
        if finding.level is Level.UNFAVOURABLE:
            return self._say("too_wet", detail=detail)
        return detail

    def _finding(self, finding: Finding) -> str:
        if finding.kind == "rain":
            return self._rain(finding)
        if finding.condition is not None:
            kind = self._say(f"type_{finding.condition}")
            return self._say("condition", condition=kind)
        shown: Callable[[float], str] | None = {
            "freezing_air": self._temperature,
            "cold_air": self._temperature,
            "wind": self._speed,
            "calm": self._speed,
            "gusts": self._speed,
            "near_dew": self._difference,
            "humidity": lambda value: _number(value, 0),
            "low_sun": lambda value: _number(value, 0),
        }.get(finding.kind)
        if shown is None or finding.value is None:
            return self._say(finding.kind)
        return self._say(finding.kind, value=shown(finding.value))

    def _night(self) -> str:
        return self._say(
            "outside_suggested_hours",
            start=self._hour_of_day(SUGGESTED_FROM),
            end=self._hour_of_day(SUGGESTED_UNTIL),
        )

    def _hours(self, minimum: timedelta) -> str:
        return _number(minimum / HOUR)

    def _start_reasons(self, plan: Plan) -> str:
        """Return what gives the level of starting now, each with its hour."""
        start = plan.start

        def since(reason: str, applies: list[datetime]) -> str:
            first = min(applies, default=None)
            if first is None or start.current is None or first <= start.current.time:
                return reason
            return self._say("later", reason=reason, time=self._clock(first))

        reasons = [
            since(
                self._finding(finding),
                [
                    hour.time
                    for hour in start.hours
                    for other in hour.findings
                    if (other.kind, other.level) == (finding.kind, finding.level)
                ],
            )
            for finding in start.findings
        ]
        if start.night:
            reasons.append(
                since(self._night(), [hour.time for hour in start.hours if hour.night])
            )
        reasons += [
            self._say("missing_forecast", hours=self._hours(plan.minimum))
            if name == "forecast"
            else self._say("missing", name=self._say(f"name_{name}"))
            for name in start.missing
        ]
        return self._say("next_reason").join(reasons)

    def _window(self, window: Window) -> str:
        end = self._clock(window.end)
        if window.start <= self._now:
            # The day of the window's last moment, so that one ending at
            # midnight still ends today.
            day = self._day(window.end - timedelta(microseconds=1))
            if day == self._say("today"):
                return self._say("now_until", time=end)
            return self._say("now_until_day", day=day, time=end)
        return self._say(
            "range",
            day=self._day(window.start),
            start=self._clock(window.start),
            end=end,
        )

    def _suggested(self, key: str, window: Window, plan: Plan) -> str:
        values = {
            "window": self._window(window),
            "level": self._say(f"level_{window.level}"),
        }
        # What limits a time under way was said already, if starting now
        # is limited by the same.
        said = {finding.kind for finding in plan.start.findings}
        if window.start <= self._now and all(
            finding.kind in said for finding in window.findings
        ):
            return self._say(key, **values)
        if not window.findings:
            return self._say(key, **values)
        reasons = self._say("next_reason").join(map(self._finding, window.findings))
        return self._say(f"{key}_because", reasons=reasons, **values)

    def _best(self, plan: Plan) -> list[str]:
        if (best := plan.best) is not None:
            sentences = [self._suggested("best", best, plan)]
            first = plan.earliest
            if first is not None and first != best:
                sentences.append(self._suggested("earlier", first, plan))
            return sentences
        if not plan.hours:
            return []
        end = plan.hours[-1].time + HOUR
        sentences = [
            self._say(
                "none",
                hours=self._hours(plan.minimum),
                start=self._hour_of_day(SUGGESTED_FROM),
                end=self._hour_of_day(SUGGESTED_UNTIL),
                day=self._day(end - timedelta(microseconds=1)),
                time=self._clock(end),
            )
        ]
        said = {finding.kind for finding in plan.start.findings}
        if any(finding.kind not in said for finding in plan.limiting):
            reasons = self._say("next_reason").join(map(self._finding, plan.limiting))
            sentences.append(self._say("limits", reasons=reasons))
        return sentences

    def text(self, plan: Plan) -> str:
        start = plan.start
        hours = self._hours(plan.minimum)
        sentences = [
            self._say(
                "start_favourable_unchecked"
                if start.level is Level.FAVOURABLE and start.unchecked
                else f"start_{start.level}",
                hours=hours,
                reasons=self._start_reasons(plan),
            )
        ]
        current = start.current
        if (
            start.level in (Level.UNFAVOURABLE, Level.UNKNOWN)
            and current is not None
            and current.fits
        ):
            sentences.append(
                self._say(
                    "current_differs",
                    level=self._say(f"level_{current.level}"),
                    hours=hours,
                )
            )
        sentences += self._best(plan)
        if plan.unchecked:
            checks = [self._say(f"check_{name}") for name in plan.unchecked]
            listed = (
                checks[0]
                if len(checks) == 1
                else ", ".join(checks[:-1]) + self._say("and") + checks[-1]
            )
            sentences.append(self._say("not_checked", checks=listed))
        return " ".join(sentences)


def explain_laundry(
    laundry: LaundryPlan,
    *,
    now: datetime,
    phrases: Mapping[str, str] = ENGLISH,
    units: Units | None = None,
) -> str:
    """Return what the forecast says about drying laundry, in sentences.

    A phrase missing from `phrases` is taken from the English catalogue.
    """
    explainer = _Explainer(laundry, now, phrases, units or Units())
    if laundry.plan is None:
        return explainer._say("no_forecast")
    return explainer.text(laundry.plan)
