"""Puts what the forecast says about an activity into words, first laundry.

The wording lives in a catalogue of phrases, one per language (`languages/`), as
for the ventilation decision. The rules work in °C, m/s and mm; values are shown in
the units asked for, and times in the time zone the hours were counted in.
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, tzinfo

from ..languages import LANGUAGES, capitalized, uncapitalized
from . import laundry as rules
from .activity import ActivityPlan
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
    windows_on,
)

CELSIUS = "°C"
FAHRENHEIT = "°F"
KILOMETRES_PER_HOUR = "km/h"
MILES_PER_HOUR = "mph"
INCHES = "in"


@dataclass(frozen=True, slots=True, kw_only=True)
class Units:
    """The units values are shown in: °C or °F, m/s, km/h or mph, mm or in, m or ft."""

    temperature: str = CELSIUS
    wind_speed: str = "m/s"
    precipitation: str = "mm"
    distance: str = "m"


ENGLISH: Mapping[str, str] = {
    "decimal_point": ".",
    "percent": "{value}%",
    # Letters a language does not capitalize as English does ("ij=IJ"), and
    # first words of a reason that keep their capital inside a line.
    "first_letters": "",
    "capital_inside": "",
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
    "first_favourable": "First favourable time: {window}.",
    "earlier": "Earlier: {window}, {level}.",
    "earlier_because": "Earlier: {window}, {level} ({reasons}).",
    "none": (
        "No time of at least {hours} hours between {start} and {end} is "
        "suitable in the forecast, which ends {day} at {time}."
    ),
    "none_uncertain": (
        "No time of at least {hours} hours between {start} and {end} was found, "
        "but the forecast, which ends {day} at {time}, does not have the data "
        "to rule one out."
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
    # An amount too small to show, which is still not none.
    "rain_trace": "less than {amount} per hour",
    "less_than": "<{amount}",
    "wind": "wind {value}",
    "calm": "little wind ({value})",
    "gusts": "gusts {value}",
    "humidity": "humidity {value}%",
    "near_dew": "air within {value} of the dew point",
    "low_sun": "little sunshine ({value} W/m²)",
    "dark": "after dark",
    "outside_suggested_hours": "outside the hours from {start} to {end}",
    "missing": "{name} data missing",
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
    "brief_good": "Good",
    "brief_hours": "{verdict} for {hours} hours",
    "brief_unchecked": "{verdict}, {check} unchecked",
    "brief_unchecked_several": "{verdict}, {count} unchecked",
    "brief_check_condition": "weather type",
    "brief_check_gusts": "gusts",
    "brief_check_dew_point": "dew point",
    "brief_check_solar_radiation": "sun",
    "brief_check_daylight": "daylight",
    "brief_no_forecast": "No current forecast",
    "brief_missing": "{name} data missing",
    "brief_missing_several": "Partial forecast",
    "brief_name_precipitation": "rain",
    "brief_thunderstorm": "Thunder",
    "brief_rain": "Rain",
    "brief_rain_risk": "Rain risk",
    "brief_freezing_air": "Freezing",
    "brief_cold_air": "Cool air",
    "brief_wind": "Strong wind",
    "brief_calm": "Little wind",
    "brief_gusts": "Strong gusts",
    "brief_too_humid": "Too humid",
    "brief_humidity": "Humid",
    "brief_near_dew": "Damp air",
    "brief_low_sun": "Little sun",
    "brief_dark": "Dark outside",
    "brief_dark_later": "Dark",
    "brief_too_early": "Too early",
    "brief_too_late": "Too late today",
    "brief_none": "No suitable time in forecast",
    "brief_none_uncertain": "No time found · Partial forecast",
    "brief_this_hour": "{reason} this hour",
    "brief_at": "{reason} at {time}",
    # The last moment that leaves enough time, not the end of that time.
    "brief_start_by": "Start by {time}",
    # A less favourable time is always "OK". The others are favourable, and
    # "better" only where the present would do as well.
    "brief_better_from": "Better from {time}",
    "brief_better_at": "Better at {time}",
    "brief_better_day": "Better {day} {time}",
    "brief_good_from": "Good from {time}",
    "brief_good_at": "Good at {time}",
    "brief_good_day": "{day} {time}",
    "brief_ok_from": "OK from {time}",
    "brief_ok_at": "OK at {time}",
    "brief_ok_day": "OK {day} {time}",
    # The line about one day, for a message sent ahead.
    "day_start_between": "Start between {first} and {last}",
    "day_start_by": "Start by {last}",
    "day_start_at": "Start at {last}",
    "day_dry": "Dry",
    "day_hardly_wet": "Low rain risk",
    "day_not_ideal": "Not ideal: {reasons}",
    "day_unchecked": "{checks} unchecked",
    # The times of a day by when they begin and end.
    "day_range": "{start}–{end}",  # noqa: RUF001 - a range
    "day_until": "Until {end}",
    "day_two": "{first} and {second}",
    "day_until_two": "{first}, then {second}",
    # For the activities that look at the air quality.
    "air_quality": "air quality {category} ({scale})",
    "scale_european": "European index",
    "scale_us": "US index",
    "category_poor": "poor",
    "category_very-poor": "very poor",
    "category_extremely-poor": "extremely poor",
    "category_unhealthy": "unhealthy",
    "category_very-unhealthy": "very unhealthy",
    "category_hazardous": "hazardous",
    "check_air_quality": "air quality",
    "brief_check_air_quality": "air quality",
    "brief_air_quality": "Poor air quality",
}

# The catalogue of each supported language, by language code.
PHRASES: Mapping[str, Mapping[str, str]] = {
    "en": ENGLISH,
    **{code: words.laundry for code, words in LANGUAGES.items() if words.laundry},
}

_PER_METRE_PER_SECOND = {KILOMETRES_PER_HOUR: 3.6, MILES_PER_HOUR: 2.236936}
_MM_PER_INCH = 25.4
_MENTIONED_CHANCE = 20
_MENTIONED_AMOUNT = 0.1
# How many reasons the line about one day names.
_DAY_REASONS = 2
# How many times of a day it names, where it names several.
_DAY_TIMES = 2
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


# Added to a limit that a value has to pass, not only to reach.
OVER = 0.001


def _number(value: float, digits: int = 1, limits: Iterable[float] = ()) -> str:
    """Return a rounded value, never on the other side of a limit than the value.

    49.6 beside a limit of 50 is not "50": it gets the digits it needs.
    """
    limits = tuple(limits)
    shown = round(value, digits)
    for more in range(digits + 1, digits + 4):
        if all((shown >= limit) == (value >= limit) for limit in limits):
            break
        shown = round(value, more)
    return f"{shown + 0:g}"


class Explainer:
    """Words the plan of laundry, and what other activities word the same way."""

    # What a catalogue does not have is said in these words.
    _english: Mapping[str, str] = ENGLISH
    _order: tuple[str, ...] = _BRIEF_ORDER
    # The limits of the rules by what they are compared with, in the units of
    # the rules. No value is shown on the other side of one.
    _limits: Mapping[str, tuple[float, ...]] = {
        "temperature": (rules.FREEZING_AIR + OVER, rules.COLD_AIR),
        "speed": (rules.CALM, rules.WIND_LESS, rules.GUSTS_LESS),
        "chance": (rules.RAIN_CHANCE_LESS, rules.RAIN_CHANCE_UNFAVOURABLE),
        "amount": (rules.RAIN_AMOUNT_UNFAVOURABLE,),
        "humidity": (rules.HUMIDITY_LESS + OVER, rules.HUMIDITY_UNFAVOURABLE + OVER),
        "spread": (rules.DEW_SPREAD_LESS + OVER,),
        "radiation": (rules.RADIATION_LESS,),
    }

    def __init__(
        self,
        activity: ActivityPlan,
        now: datetime,
        phrases: Mapping[str, str],
        units: Units,
    ) -> None:
        """Word an activity as it stands at `now`."""
        self._zone: tzinfo = activity.zone
        self._now = now
        self._phrases = phrases
        self._units = units
        # How the value of a finding is shown in a sentence, by its kind, and
        # in the line under the advice where that is another way.
        self._shown: dict[str, Callable[[float], str]] = {
            "freezing_air": self._temperature,
            "cold_air": self._temperature,
            "wind": self._speed,
            "calm": self._speed,
            "gusts": self._speed,
            "near_dew": self._difference,
            "humidity": lambda value: self._near("humidity", value, 0),
            "low_sun": lambda value: self._near("radiation", value, 0),
        }
        self._brief_shown: dict[str, Callable[[float], str]] = {
            "humidity": lambda value: self._percent(self._near("humidity", value, 0)),
            "freezing_air": self._temperature,
            "cold_air": self._temperature,
            "wind": self._speed,
            "calm": self._speed,
            "gusts": self._speed,
        }

    def _say(self, key: str, **values: str) -> str:
        return self._phrases.get(key, self._english[key]).format(**values)

    def _written(self, number: str) -> str:
        return number.replace(".", self._say("decimal_point"))

    def _capitalized(self, text: str) -> str:
        return capitalized(text, self._say("first_letters"))

    def _uncapitalized(self, text: str) -> str:
        return uncapitalized(
            text, self._say("first_letters"), self._say("capital_inside")
        )

    def _percent(self, number: str) -> str:
        return self._say("percent", value=number)

    def _near(
        self, what: str, value: float, digits: int, factor: float = 1, zero: float = 0
    ) -> str:
        """Return a value in another unit, on its own side of the rules' limits."""
        return self._written(
            _number(
                value * factor + zero,
                digits,
                [limit * factor + zero for limit in self._limits[what]],
            )
        )

    def _temperature(self, celsius: float) -> str:
        unit = self._units.temperature
        scale = (9 / 5, 32) if unit == FAHRENHEIT else (1, 0)
        return f"{self._near('temperature', celsius, 0, *scale)} {unit}"

    def _difference(self, celsius: float) -> str:
        unit = self._units.temperature
        factor = 9 / 5 if unit == FAHRENHEIT else 1
        return f"{self._near('spread', celsius, 1, factor)} {unit}"

    def _speed(self, metres_per_second: float) -> str:
        unit = self._units.wind_speed
        factor = _PER_METRE_PER_SECOND.get(unit)
        if factor is None:
            return f"{self._near('speed', metres_per_second, 1)} m/s"
        return f"{self._near('speed', metres_per_second, 0, factor)} {unit}"

    def _chance(self, percent: float) -> str:
        return self._near("chance", percent, 0)

    def _shown_amount(self, millimetres: float) -> tuple[str, bool]:
        """Return an amount, and whether the real one is less than what is shown."""
        inches = self._units.precipitation == INCHES
        factor, digits, unit = (1 / _MM_PER_INCH, 2, INCHES) if inches else (1, 1, "mm")
        if millimetres > 0 and round(millimetres * factor, digits) == 0:
            return f"{self._written(_number(10**-digits, digits))} {unit}", True
        return f"{self._near('amount', millimetres, digits, factor)} {unit}", False

    def _amount(self, millimetres: float) -> str:
        shown, is_less = self._shown_amount(millimetres)
        return self._say("less_than", amount=shown) if is_less else shown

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
            parts.append(self._say("rain_chance", chance=self._chance(finding.chance)))
        if finding.amount is not None and finding.amount >= _MENTIONED_AMOUNT:
            amount, is_less = self._shown_amount(finding.amount)
            parts.append(
                self._say("rain_trace" if is_less else "rain_amount", amount=amount)
            )
        # One of the two is always there: a finding is made of nothing less.
        detail = ", ".join(parts)
        if finding.level is Level.UNFAVOURABLE:
            return self._say("too_wet", detail=detail)
        return detail

    def _finding(self, finding: Finding) -> str:
        if finding.kind == "rain":
            return self._rain(finding)
        if finding.kind == "air_quality":
            return self._say(
                "air_quality",
                category=self._say(f"category_{finding.category}"),
                scale=self._say(f"scale_{finding.scale}"),
            )
        if finding.condition is not None:
            kind = self._say(f"type_{finding.condition}")
            return self._say("condition", condition=kind)
        shown = self._shown.get(finding.kind)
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
        return self._written(_number(minimum / HOUR))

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

    def _uncertain(self, plan: Plan) -> bool:
        """Return whether missing data could hide a suitable time.

        So it is when hours that cannot be judged, or are not there, would
        make one if they were suitable, and when the forecast is too short to
        hold one at all.
        """
        rated = {hour.time: hour for hour in plan.hours}
        end = plan.hours[-1].time + HOUR
        moment = plan.hours[0].time
        possible = whole = max(moment, self._now)
        held = False
        while moment < end:
            hour = rated.get(moment)
            moment += HOUR
            local = (moment - HOUR).astimezone(self._zone).hour
            if not SUGGESTED_FROM <= local < SUGGESTED_UNTIL:
                possible = whole = moment
                continue
            held = held or moment - whole >= plan.minimum
            if hour is not None and hour.level is Level.UNFAVOURABLE:
                possible = moment
            elif moment - possible >= plan.minimum:
                return True
        return not held

    def _none(self, plan: Plan) -> str:
        """Return which phrase says that there is no suitable time."""
        return "none_uncertain" if self._uncertain(plan) else "none"

    def _best(self, plan: Plan) -> list[str]:
        if (best := plan.best) is not None:
            sentences = [self._suggested("best", best, plan)]
            first, good = plan.earliest, plan.earliest_favourable
            if good is not None and good not in (first, best):
                window = self._window(good, plan.minimum)
                sentences.append(self._say("first_favourable", window=window))
            if first is not None and first != best:
                sentences.append(self._suggested("earlier", first, plan))
            return sentences
        if not plan.hours:
            return []
        end = plan.hours[-1].time + HOUR
        sentences = [
            self._say(
                self._none(plan),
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
                return self._percent(self._chance(finding.chance))
            return None if finding.amount is None else self._amount(finding.amount)
        shown = self._brief_shown.get(finding.kind)
        return None if shown is None or finding.value is None else shown(finding.value)

    def _brief_finding(self, finding: Finding, hour: HourVerdict, plan: Plan) -> str:
        """Return a reason with the first hour it applies to, unless it does now."""
        current = plan.start.current
        now = current is None or hour.time <= current.time
        event = finding.condition is not None or finding.kind == "rain"
        if finding.kind == "dark" and not now:
            reason = self._say("brief_dark_later")
        else:
            reason = self._brief_name(finding)
        if not now:
            return self._say("brief_at", reason=reason, time=self._clock(hour.time))
        return self._say("brief_this_hour", reason=reason) if event else reason

    def _brief_name(self, finding: Finding) -> str:
        """Return a reason in a word or two, without its hour."""
        if finding.kind == "thunderstorm":
            return self._say("brief_thunderstorm")
        if finding.condition is not None:
            reason = self._say(f"type_{finding.condition}")
            return self._capitalized(reason)
        if finding.kind == "rain":
            # Rain is said to come only when an amount is forecast. A chance
            # alone is a risk.
            comes = finding.amount is not None and finding.amount >= _MENTIONED_AMOUNT
            return self._say("brief_rain" if comes else "brief_rain_risk")
        if finding.kind == "humidity" and finding.level is Level.UNFAVOURABLE:
            return self._say("brief_too_humid")
        return self._say(f"brief_{finding.kind}")

    def _brief_obstacle(self, plan: Plan) -> tuple[str, str | None]:
        """Return the first thing that gives the level of starting now."""
        start = plan.start
        for hour in start.hours:
            decisive = [one for one in hour.findings if one.level == start.level]
            if decisive:
                first = min(decisive, key=lambda one: self._order.index(one.kind))
                if first.kind == "dark" and plan.earliest is None:
                    break
                return (
                    self._brief_finding(first, hour, plan),
                    self._brief_value(first),
                )
            if hour.night and start.night:
                break
        # Only darkness or the hours of the night are in the way. Without a
        # later time, naming them would promise that waiting helps.
        if plan.earliest is None:
            key = "brief_none_uncertain" if self._uncertain(plan) else "brief_none"
            return self._say(key), None
        local = self._now.astimezone(self._zone).hour
        early = local < SUGGESTED_FROM
        return self._say("brief_too_early" if early else "brief_too_late"), None

    def _brief_reason(self, plan: Plan) -> tuple[str, str | None]:
        """Return the reason in a few words, and the value behind it."""
        start = plan.start
        if start.level is Level.UNKNOWN:
            if len(start.missing) == 1 and start.missing != ("forecast",):
                name = start.missing[0]
                rain = name == "precipitation"
                said = self._say("brief_name_precipitation" if rain else f"name_{name}")
                said = self._say("brief_missing", name=said)
                return self._capitalized(said), None
            return self._say("brief_missing_several"), None
        if start.level is not Level.FAVOURABLE:
            return self._brief_obstacle(plan)
        return self._brief_favourable(plan), None

    def _brief_favourable(self, plan: Plan) -> str:
        start = plan.start
        dry = all(hour.dry for hour in start.hours)
        verdict = self._say("brief_dry" if dry else "brief_good")
        # What was not looked at is said here too, not only in the sentences.
        if len(start.unchecked) == 1:
            check = self._say(f"brief_check_{start.unchecked[0]}")
            said = self._say("brief_unchecked", verdict=verdict, check=check)
            # A language may give the check a part of the line of its own.
            return " · ".join(map(self._capitalized, said.split(" · ")))
        if start.unchecked:
            count = str(len(start.unchecked))
            return self._say("brief_unchecked_several", verdict=verdict, count=count)
        hours = self._hours(plan.minimum)
        return self._say("brief_hours", verdict=verdict, hours=hours)

    def _brief_time(self, plan: Plan) -> str | None:
        """Return when to start: by when if now will do, else from when."""
        first = plan.earliest
        if first is None:
            return None
        if first.start <= self._now:
            good = plan.earliest_favourable
            if good is None or good.start <= self._now:
                last = self._clock(first.end - plan.minimum)
                return self._say("brief_start_by", time=last)
            first = good
        key = "good" if first.level is Level.FAVOURABLE else "ok"
        if key == "good" and plan.start.level is Level.LESS_FAVOURABLE:
            key = "better"
        return self._brief_start(key, first, plan)

    def _brief_start(self, key: str, first: Window, plan: Plan) -> str:
        """Return when a time ahead begins, as "good", "ok" or "better"."""
        day, time = self._day(first.start), self._clock(first.start)
        if day != self._say("today"):
            said = self._say(f"brief_{key}_day", day=day, time=time)
            return self._capitalized(said)
        # A time of just the minimum can be started at one moment only.
        only = first.end - first.start <= plan.minimum
        return self._say(f"brief_{key}_{'at' if only else 'from'}", time=time)

    def brief(self, plan: Plan) -> str:
        """Return the main reason, and a time to act on or else the value."""
        reason, value = self._brief_reason(plan)
        detail = self._brief_time(plan) or value
        if detail is None:
            return reason
        return self._say("brief", reason=reason, detail=detail)

    def ahead(self, hour: HourVerdict, finding: Finding) -> str:
        """Return one reason with its hour, the day if not today, and its value."""
        reason, time = self._brief_name(finding), self._clock(hour.time)
        day = self._day(hour.time)
        if hour.time <= self._now:
            said = self._say("brief_this_hour", reason=reason)
        elif day == self._say("today"):
            said = self._say("brief_at", reason=reason, time=time)
        else:
            when = self._say("brief_good_day", day=day, time=time)
            said = self._say("brief", reason=reason, detail=self._capitalized(when))
        value = self._brief_value(finding)
        return said if value is None else self._say("brief", reason=said, detail=value)

    def explain(self, plan: Plan | None) -> str:
        """Return the plan in sentences."""
        return self._say("no_forecast") if plan is None else self.text(plan)

    def summarize(self, plan: Plan | None) -> str:
        """Return the plan in one line."""
        return self._say("brief_no_forecast") if plan is None else self.brief(plan)

    def on(self, plan: Plan | None, day: date) -> str | None:
        """Return the good time of one day in one line, None when it has none."""
        if plan is None:
            return None
        windows = windows_on(plan, day, now=self._now, zone=self._zone)
        parts = self._day_parts(plan, windows) if windows else []
        return " · ".join(parts) or None

    def _day_parts(self, plan: Plan, windows: Sequence[Window]) -> list[str]:
        """Return when to start, how good that time is and what is not known."""
        window = windows[0]
        last = window.end - plan.minimum
        if window.start <= self._now:
            key = "day_start_by"
        else:
            key = "day_start_at" if window.start == last else "day_start_between"
        if window.findings:
            ordered = sorted(
                window.findings, key=lambda one: self._order.index(one.kind)
            )
            reasons = [self._brief_name(one) for one in ordered[:_DAY_REASONS]]
            quality = self._say(
                "day_not_ideal",
                reasons=", ".join(map(self._uncapitalized, reasons)),
            )
        else:
            quality = self._say("day_dry" if window.dry else "day_hardly_wet")
        return [
            self._say(key, first=self._clock(window.start), last=self._clock(last)),
            quality,
            *self._day_unchecked(window.unchecked),
        ]

    def _day_times(self, ranked: Sequence[Window]) -> list[Window]:
        """Return the times of a day that are named, in their order."""
        return sorted(ranked[:_DAY_TIMES], key=lambda one: one.start)

    def _day_range(self, times: Sequence[Window]) -> str:
        """Return one or two times of a day by when they begin and end."""
        said = [
            self._say("day_until", end=self._clock(one.end))
            if one.start <= self._now
            else self._say(
                "day_range", start=self._clock(one.start), end=self._clock(one.end)
            )
            for one in times
        ]
        if len(said) == 1:
            return said[0]
        key = "day_until_two" if times[0].start <= self._now else "day_two"
        return self._say(key, first=said[0], second=said[1])

    def _day_unchecked(self, unchecked: Sequence[str]) -> list[str]:
        """Return that checks were not made in that time, if there are any."""
        if not unchecked:
            return []
        names = ", ".join(self._say(f"brief_check_{name}") for name in unchecked)
        return [self._say("day_unchecked", checks=self._capitalized(names))]

    def _facts(self, plan: Plan) -> list[str]:
        """Return sentences about the forecast that name no reason."""
        return []

    def text(self, plan: Plan) -> str:
        """Return the level with its reasons, the times and what is unchecked."""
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
        sentences += self._facts(plan)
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
    return Explainer(laundry, now, phrases, units or Units()).explain(laundry.plan)


def summarize_laundry(
    laundry: LaundryPlan,
    *,
    now: datetime,
    phrases: Mapping[str, str] = ENGLISH,
    units: Units | None = None,
) -> str:
    """Return the main reason and when to start, for one line under the advice."""
    return Explainer(laundry, now, phrases, units or Units()).summarize(laundry.plan)


def bring_laundry_in(
    laundry: LaundryPlan,
    *,
    now: datetime,
    phrases: Mapping[str, str] = ENGLISH,
    units: Units | None = None,
) -> str | None:
    """Return what spoils laundry outside next and when, None if nothing does."""
    found = rules.first_to_spoil(laundry.plan)
    if found is None:
        return None
    return Explainer(laundry, now, phrases, units or Units()).ahead(*found)


def laundry_on(
    laundry: LaundryPlan,
    *,
    day: date,
    now: datetime,
    phrases: Mapping[str, str] = ENGLISH,
    units: Units | None = None,
) -> str | None:
    """Return when to start on that day and how good it is, None if never."""
    return Explainer(laundry, now, phrases, units or Units()).on(laundry.plan, day)
