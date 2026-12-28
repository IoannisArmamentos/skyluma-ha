"""Puts what the forecast says about drying laundry into words.

The wording lives in a catalogue of phrases, one per language, as for the
ventilation decision. The rules work in °C, m/s and mm; values are shown in
the units asked for, and times in the time zone the hours were counted in.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, tzinfo

from .laundry import LaundryPlan
from .plan import (
    HOUR,
    SUGGESTED_FROM,
    SUGGESTED_UNTIL,
    Finding,
    HourVerdict,
    Level,
    Plan,
    Window,
)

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
    "now_until": "now until {time} (start by {last})",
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
    # The line under the advice on a dashboard and in a notification: the
    # reason, then a time to act on if there is one, else the value. The
    # reason comes first: what does not fit on a narrow screen is cut off.
    "brief": "{reason} · {detail}",
    "brief_dry": "Dry",
    "brief_suitable": "Suitable",
    "brief_hours": "{verdict} for {hours} hours",
    "brief_unchecked": "{verdict}, {check} unchecked",
    "brief_unchecked_several": "{verdict}, {count} checks skipped",
    "brief_check_condition": "weather type",
    "brief_check_gusts": "gusts",
    "brief_check_dew_point": "dew point",
    "brief_check_solar_radiation": "sun",
    "brief_check_daylight": "daylight",
    "brief_no_forecast": "No current forecast",
    "brief_missing": "No {name} forecast",
    "brief_missing_several": "Forecast incomplete",
    "brief_thunderstorm": "Thunder",
    "brief_rain": "Rain",
    "brief_rain_risk": "Rain risk",
    "brief_freezing_air": "Freezing",
    "brief_cold_air": "Cool air",
    "brief_wind": "Strong wind",
    "brief_calm": "Little wind",
    "brief_gusts": "Strong gusts",
    "brief_too_humid": "Too humid",
    "brief_humidity": "High humidity",
    "brief_near_dew": "Damp air",
    "brief_low_sun": "Little sun",
    "brief_dark": "Dark outside",
    "brief_dark_later": "Dark",
    "brief_too_early": "Too early",
    "brief_too_late": "Too late today",
    "brief_this_hour": "{reason} this hour",
    "brief_at": "{reason} at {time}",
    # The last moment that leaves enough time, not the end of that time.
    "brief_start_by": "Start by {time}",
    "brief_better_from": "Better from {time}",
    "brief_better_at": "Better at {time}",
    "brief_better_day": "Better {day} {time}",
    "brief_ok_from": "OK from {time}",
    "brief_ok_at": "OK at {time}",
    "brief_ok_day": "OK {day} {time}",
}

# The catalogue of each supported language, by language code.
PHRASES: Mapping[str, Mapping[str, str]] = {"en": ENGLISH}

_MPH_PER_METRE_PER_SECOND = 2.236936
_MM_PER_INCH = 25.4
_MENTIONED_CHANCE = 20
_MENTIONED_AMOUNT = 0.1
# Which of several reasons in the same hour is the one worth a line.
_BRIEF_ORDER = (
    "tornado",
    "thunderstorm",
    "freezing_precipitation",
    "snow",
    "ash",
    "freezing_air",
    "rain",
    "dark",
    "squall",
    "humidity",
    "gusts",
    "wind",
    "smoke",
    "dust",
    "cold_air",
    "near_dew",
    "calm",
    "low_sun",
)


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

    def _window(self, window: Window, minimum: timedelta) -> str:
        end = self._clock(window.end)
        if window.start <= self._now:
            # The day of the window's last moment, so that one ending at
            # midnight still ends today.
            day = self._day(window.end - timedelta(microseconds=1))
            if day == self._say("today"):
                last = self._clock(window.end - minimum)
                return self._say("now_until", time=end, last=last)
            return self._say("now_until_day", day=day, time=end)
        return self._say(
            "range",
            day=self._day(window.start),
            start=self._clock(window.start),
            end=end,
        )

    def _suggested(self, key: str, window: Window, plan: Plan) -> str:
        values = {
            "window": self._window(window, plan.minimum),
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

    def _brief_value(self, finding: Finding) -> str | None:
        """Return the forecast value behind a reason, if it says something."""
        if finding.kind == "rain":
            if finding.chance is not None and finding.chance >= _MENTIONED_CHANCE:
                return f"{_number(finding.chance, 0)}%"
            return None if finding.amount is None else self._amount(finding.amount)
        shown: Callable[[float], str] | None = {
            "humidity": lambda value: f"{_number(value, 0)}%",
            "freezing_air": self._temperature,
            "cold_air": self._temperature,
            "wind": self._speed,
            "calm": self._speed,
            "gusts": self._speed,
        }.get(finding.kind)
        return None if shown is None or finding.value is None else shown(finding.value)

    def _brief_finding(self, finding: Finding, hour: HourVerdict, plan: Plan) -> str:
        """Return a reason with the first hour it applies to, unless it does now."""
        current = plan.start.current
        now = current is None or hour.time <= current.time
        event = finding.condition is not None or finding.kind == "rain"
        if finding.kind == "thunderstorm":
            reason = self._say("brief_thunderstorm")
        elif finding.condition is not None:
            reason = self._say(f"type_{finding.condition}")
            reason = reason[:1].upper() + reason[1:]
        elif finding.kind == "rain":
            # Rain is said to come only when an amount is forecast. A chance
            # alone is a risk.
            comes = finding.amount is not None and finding.amount >= _MENTIONED_AMOUNT
            reason = self._say("brief_rain" if comes else "brief_rain_risk")
        elif finding.kind == "humidity" and finding.level is Level.UNFAVOURABLE:
            reason = self._say("brief_too_humid")
        elif finding.kind == "dark" and not now:
            reason = self._say("brief_dark_later")
        else:
            reason = self._say(f"brief_{finding.kind}")
        if not now:
            return self._say("brief_at", reason=reason, time=self._clock(hour.time))
        return self._say("brief_this_hour", reason=reason) if event else reason

    def _brief_obstacle(self, plan: Plan) -> tuple[str, str | None]:
        """Return the first thing that gives the level of starting now."""
        start = plan.start
        for hour in start.hours:
            decisive = [one for one in hour.findings if one.level == start.level]
            if decisive:
                first = min(decisive, key=lambda one: _BRIEF_ORDER.index(one.kind))
                return (
                    self._brief_finding(first, hour, plan),
                    self._brief_value(first),
                )
            if hour.night and start.night:
                break
        # Only the hours of the night are in the way.
        local = self._now.astimezone(self._zone).hour
        early = local < SUGGESTED_FROM
        return self._say("brief_too_early" if early else "brief_too_late"), None

    def _brief_reason(self, plan: Plan) -> tuple[str, str | None]:
        """Return the reason in a few words, and the value behind it."""
        start = plan.start
        if start.level is Level.UNKNOWN:
            if len(start.missing) == 1 and start.missing != ("forecast",):
                name = self._say(f"name_{start.missing[0]}")
                return self._say("brief_missing", name=name), None
            return self._say("brief_missing_several"), None
        if start.level is not Level.FAVOURABLE:
            return self._brief_obstacle(plan)
        dry = all(hour.dry for hour in start.hours)
        verdict = self._say("brief_dry" if dry else "brief_suitable")
        # What was not looked at is said here too, not only in the sentences.
        if len(start.unchecked) == 1:
            check = self._say(f"brief_check_{start.unchecked[0]}")
            return self._say("brief_unchecked", verdict=verdict, check=check), None
        if start.unchecked:
            count = str(len(start.unchecked))
            return (
                self._say("brief_unchecked_several", verdict=verdict, count=count),
                None,
            )
        hours = self._hours(plan.minimum)
        return self._say("brief_hours", verdict=verdict, hours=hours), None

    def _brief_time(self, plan: Plan) -> str | None:
        """Return when to start: by when if now will do, else from when."""
        first = plan.earliest
        if first is None:
            return None
        key = "ok" if plan.start.level is Level.UNKNOWN else "better"
        if first.start <= self._now:
            better = [
                window
                for window in plan.windows
                if window.level is Level.FAVOURABLE and window.start > self._now
            ]
            if plan.start.level is Level.FAVOURABLE or not better:
                last = self._clock(first.end - plan.minimum)
                return self._say("brief_start_by", time=last)
            first = better[0]
        day, time = self._day(first.start), self._clock(first.start)
        if day != self._say("today"):
            return self._say(f"brief_{key}_day", day=day, time=time)
        # A time of just the minimum can be started at one moment only.
        only = first.end - first.start <= plan.minimum
        return self._say(f"brief_{key}_{'at' if only else 'from'}", time=time)

    def brief(self, plan: Plan) -> str:
        reason, value = self._brief_reason(plan)
        detail = self._brief_time(plan) or value
        if detail is None:
            return reason
        return self._say("brief", reason=reason, detail=detail)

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


def summarize_laundry(
    laundry: LaundryPlan,
    *,
    now: datetime,
    phrases: Mapping[str, str] = ENGLISH,
    units: Units | None = None,
) -> str:
    """Return the main reason and when to start, for one line under the advice."""
    explainer = _Explainer(laundry, now, phrases, units or Units())
    if laundry.plan is None:
        return explainer._say("brief_no_forecast")
    return explainer.brief(laundry.plan)
