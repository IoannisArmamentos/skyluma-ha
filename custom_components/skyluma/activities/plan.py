"""Suitable times for an activity, from its hours rated one by one.

Plain Python. The rules are those of the SkyLuma web application's activity
planner, so that both name the same times:

- An hour is favourable, less favourable, unfavourable or unknown. Nothing is
  added up or weighted: one unfavourable finding makes an hour unfavourable.
- A window is a run of consecutive favourable and less favourable hours that
  still lasts the activity's minimum, counted from the present for a window
  under way. An unfavourable or unknown hour ends it, and so do a missing
  hour and an hour of the night, which is rated but never suggested.
- A window is as good as its worst hour. Inside one with less favourable
  hours, each wholly favourable stretch that is long enough is offered too.
- Favourable comes before less favourable, then longer, then earlier. The
  three best are kept.

Starting now is judged apart from the present hour: it takes every hour the
activity's minimum reaches from now on. A favourable hour followed by rain is
no time to start something that takes four hours.

The minimum is strict. A run of exactly that length is a window only at the
very moment its first hour begins; a moment later too little of it is left.
A plan made at exactly such a moment is therefore due again at once.
"""

from collections.abc import Collection, Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, tzinfo
from enum import StrEnum
from typing import Final

from .conditions import PRECIPITATION

HOUR = timedelta(hours=1)
MAX_WINDOWS = 3
# Local hours that are suggested: from 06:00 until 22:00 starts.
SUGGESTED_FROM = 6
SUGGESTED_UNTIL = 22
_LIMITING_SHOWN = 3
# Reasons that are no finding of a single hour.
OUTSIDE_SUGGESTED_HOURS = "outside_suggested_hours"
FORECAST_INCOMPLETE = "forecast_incomplete"


class Level(StrEnum):
    """How well a time suits an activity."""

    FAVOURABLE = "favourable"
    LESS_FAVOURABLE = "less_favourable"
    UNFAVOURABLE = "unfavourable"
    UNKNOWN = "unknown"


_RANK = {Level.FAVOURABLE: 1, Level.LESS_FAVOURABLE: 0}
# Kinds where a lower value is worse, for picking the worst of several hours.
_LOWER_IS_WORSE = frozenset(
    {
        "cold_air",
        "freezing_air",
        "frostbite",
        "near_freezing",
        "ice_possible",
        "visibility",
        "calm",
        "near_dew",
        "low_sun",
    }
)
# Below this chance an hour with no amount forecast still counts as dry.
_DRY_CHANCE: Final = 20.0


@dataclass(frozen=True, slots=True, kw_only=True)
class Finding:
    """One reason a time is not favourable, with the forecast values behind it."""

    kind: str
    level: Level
    # What the rule compared: °C, m/s, %, W/m², m or a temperature difference.
    value: float | None = None
    # Precipitation: its chance in % and its amount in mm.
    chance: float | None = None
    amount: float | None = None
    # The weather type, when that is the reason.
    condition: str | None = None
    # Air quality: whose index, "european" or "us", and its category.
    scale: str | None = None
    category: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class HourVerdict:
    """One forecast hour rated for an activity."""

    time: datetime
    level: Level
    # Only what is not favourable, unfavourable first.
    findings: tuple[Finding, ...]
    # Optional checks that could not be made, and needed data that is missing.
    unchecked: tuple[str, ...]
    missing: tuple[str, ...]
    # Outside the suggested hours of the day.
    night: bool
    # No precipitation is forecast at all, by amount, chance and weather type.
    dry: bool
    # The forecast wind and gust in m/s, for an activity that names them also
    # where they are no reason.
    wind: float | None = None
    gusts: float | None = None

    @property
    def reasons(self) -> tuple[str, ...]:
        """Return why the hour is not favourable, as codes."""
        return (
            *(finding.kind for finding in self.findings),
            *(f"missing_{name}" for name in self.missing),
        )

    @property
    def fits(self) -> bool:
        """Return whether the hour can be part of a suggested time."""
        return not self.night and self.level in _RANK


@dataclass(frozen=True, slots=True, kw_only=True)
class Window:
    """A suggested time: consecutive hours, from the start of the first."""

    start: datetime
    end: datetime
    level: Level
    # For each kind the worst finding of any of its hours.
    findings: tuple[Finding, ...]
    unchecked: tuple[str, ...]
    dry: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class StartNow:
    """Whether the activity can be started now and carried through."""

    level: Level
    # What gives the level: the unfavourable findings of the hours it takes,
    # or their less favourable ones. None when it is favourable or unknown.
    findings: tuple[Finding, ...] = ()
    # An hour it takes lies in the night and would otherwise do.
    night: bool = False
    # Needed data that is missing in an hour it takes. "forecast" when the
    # forecast has no such hour: it has a gap there, or ends before.
    missing: tuple[str, ...] = ()
    # Optional checks that could not be made in an hour it takes.
    unchecked: tuple[str, ...] = ()
    # The hours it takes, as far as the forecast has them, and the present one.
    hours: tuple[HourVerdict, ...] = ()
    current: HourVerdict | None = None
    # Until when the hours from now on can all be part of a suggested time.
    # None when the present hour cannot.
    suitable_until: datetime | None = None

    @property
    def reasons(self) -> tuple[str, ...]:
        """Return what gives the level, as codes."""
        return (
            *(finding.kind for finding in self.findings),
            *((OUTSIDE_SUGGESTED_HOURS,) if self.night else ()),
            *(
                FORECAST_INCOMPLETE if name == "forecast" else f"missing_{name}"
                for name in self.missing
            ),
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class Plan:
    """The suggested times of a forecast, and what stands for the present."""

    hours: tuple[HourVerdict, ...]
    minimum: timedelta
    start: StartNow
    # In time order; a favourable one may lie inside a longer, less favourable one.
    windows: tuple[Window, ...]
    # The one ranked first.
    best: Window | None
    # The earliest of all that are long enough, also when three better ones
    # keep it out of `windows`. Of two that start together the better one.
    earliest: Window | None
    # The same among the favourable ones alone.
    earliest_favourable: Window | None
    # When there is no window: the main reasons in the hours that could be
    # suggested, worst and most frequent first.
    limiting: tuple[Finding, ...]
    # Of the hours that could be suggested: how many there are, and how many
    # of them lack the data to be judged.
    hours_considered: int
    unknown_hours: int
    unchecked: tuple[str, ...]
    missing: tuple[str, ...]


def _severity(finding: Finding) -> int:
    return 2 if finding.level is Level.UNFAVOURABLE else 1


def worst_first(findings: Iterable[Finding]) -> tuple[Finding, ...]:
    """Return findings with the unfavourable ones first, otherwise as they came."""
    return tuple(sorted(findings, key=lambda finding: -_severity(finding)))


def level_of(findings: Iterable[Finding], missing: Collection[str]) -> Level:
    """Return the level of an hour with these findings and gaps in needed data.

    A known problem stays visible beside missing data, and an hour that lacks
    needed data is never favourable by default.
    """
    levels = {finding.level for finding in findings}
    if Level.UNFAVOURABLE in levels:
        return Level.UNFAVOURABLE
    if missing:
        return Level.UNKNOWN
    return Level.LESS_FAVOURABLE if levels else Level.FAVOURABLE


def is_dry(*, chance: float | None, amount: float | None, kind: str | None) -> bool:
    """Return whether no precipitation is forecast, by amount, chance and type.

    Never so when neither an amount nor a chance is known.
    """
    return (
        not (chance is None and amount is None)
        and not amount
        and (chance is None or chance < _DRY_CHANCE)
        and kind not in PRECIPITATION
    )


def _measure(finding: Finding) -> float | None:
    for value in (finding.value, finding.amount, finding.chance):
        if value is not None:
            return value
    return None


def _worse(one: Finding, other: Finding) -> bool:
    """Return whether `one` is worse than `other` of the same kind."""
    if one.level is not other.level:
        return one.level is Level.UNFAVOURABLE
    mine, theirs = _measure(one), _measure(other)
    if mine is None or theirs is None:
        return False
    return mine < theirs if one.kind in _LOWER_IS_WORSE else mine > theirs


def _worst_by_kind(findings: Iterable[Finding]) -> tuple[Finding, ...]:
    worst: dict[str, Finding] = {}
    for finding in findings:
        known = worst.get(finding.kind)
        if known is None or _worse(finding, known):
            worst[finding.kind] = finding
    return worst_first(worst.values())


def _unique(names: Iterable[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(names))


def _window(hours: Sequence[HourVerdict]) -> Window:
    return Window(
        start=hours[0].time,
        end=hours[-1].time + HOUR,
        level=(
            Level.FAVOURABLE
            if all(hour.level is Level.FAVOURABLE for hour in hours)
            else Level.LESS_FAVOURABLE
        ),
        findings=_worst_by_kind(finding for hour in hours for finding in hour.findings),
        unchecked=_unique(name for hour in hours for name in hour.unchecked),
        dry=all(hour.dry for hour in hours),
    )


def _runs(hours: Sequence[HourVerdict]) -> list[list[HourVerdict]]:
    """Return the runs of consecutive hours that can be suggested."""
    runs: list[list[HourVerdict]] = []
    run: list[HourVerdict] = []
    for hour in hours:
        if hour.fits and run and hour.time - run[-1].time == HOUR:
            run.append(hour)
            continue
        if run:
            runs.append(run)
        run = [hour] if hour.fits else []
    if run:
        runs.append(run)
    return runs


def _favourable_stretches(run: Sequence[HourVerdict]) -> list[list[HourVerdict]]:
    stretches: list[list[HourVerdict]] = []
    stretch: list[HourVerdict] = []
    for hour in run:
        if hour.level is Level.FAVOURABLE:
            stretch.append(hour)
            continue
        if stretch:
            stretches.append(stretch)
        stretch = []
    if stretch:
        stretches.append(stretch)
    return stretches


def _limiting(hours: Iterable[HourVerdict]) -> tuple[Finding, ...]:
    worst: dict[str, Finding] = {}
    count: dict[str, int] = {}
    for hour in hours:
        for finding in hour.findings:
            known = worst.get(finding.kind)
            if known is None or _worse(finding, known):
                worst[finding.kind] = finding
            count[finding.kind] = count.get(finding.kind, 0) + 1
    ranked = sorted(
        worst.values(),
        key=lambda finding: (-_severity(finding), -count[finding.kind]),
    )
    return tuple(ranked[:_LIMITING_SHOWN])


def _start_now(
    hours: Sequence[HourVerdict],
    now: datetime,
    minimum: timedelta,
    *,
    any_hour: bool,
) -> StartNow:
    at = {hour.time: hour for hour in hours}
    current = next(
        (hour for hour in hours if hour.time <= now < hour.time + HOUR), None
    )
    if current is None:
        return StartNow(level=Level.UNKNOWN, missing=("forecast",))

    suitable_until = None
    moment = current.time
    while (hour := at.get(moment)) is not None and (
        hour.level in _RANK if any_hour else hour.fits
    ):
        moment += HOUR
        suitable_until = moment

    # Every hour that begins before the activity would be over.
    needed: list[HourVerdict | None] = []
    moment = current.time
    while moment < now + minimum:
        needed.append(at.get(moment))
        moment += HOUR
    there = tuple(hour for hour in needed if hour is not None)
    start = StartNow(
        level=Level.FAVOURABLE,
        unchecked=_unique(name for hour in there for name in hour.unchecked),
        hours=there,
        current=current,
        suitable_until=suitable_until,
    )

    # A known obstacle stays visible even when other hours cannot be judged.
    unfavourable = [
        finding
        for hour in there
        for finding in hour.findings
        if finding.level is Level.UNFAVOURABLE
    ]
    night = not any_hour and any(
        hour.night and hour.level is not Level.UNFAVOURABLE for hour in there
    )
    if unfavourable or night:
        return replace(
            start,
            level=Level.UNFAVOURABLE,
            findings=_worst_by_kind(unfavourable),
            night=night,
        )
    missing = _unique(
        [
            *(name for hour in there for name in hour.missing),
            *(["forecast"] if len(there) < len(needed) else []),
        ]
    )
    if missing:
        return replace(start, level=Level.UNKNOWN, missing=missing)
    findings = _worst_by_kind(finding for hour in there for finding in hour.findings)
    return replace(
        start,
        level=Level.LESS_FAVOURABLE if findings else Level.FAVOURABLE,
        findings=findings,
    )


def _earliest(ranked: Iterable[Window], now: datetime) -> Window | None:
    return min(ranked, key=lambda window: max(window.start, now), default=None)


def _ranked(
    hours: Sequence[HourVerdict], *, now: datetime, minimum: timedelta
) -> list[Window]:
    """Return every time that is long enough among hours in order, best first."""

    def length(window: Window) -> timedelta:
        # Of a window under way only what is left counts.
        return window.end - max(window.start, now)

    candidates: list[Window] = []
    for run in _runs(hours):
        whole = _window(run)
        if length(whole) >= minimum:
            candidates.append(whole)
        if whole.level is Level.FAVOURABLE:
            continue
        candidates += [
            part
            for stretch in _favourable_stretches(run)
            if length(part := _window(stretch)) >= minimum
        ]
    return sorted(
        candidates,
        key=lambda window: (
            -_RANK[window.level],
            -length(window),
            max(window.start, now),
        ),
    )


def windows_on(
    plan: Plan, day: date, *, now: datetime, zone: tzinfo
) -> tuple[Window, ...]:
    """Return every suggested time of one calendar day in `zone`, best first.

    The three best of a plan can all lie on another day, and its earliest can
    be a less favourable time around a favourable one of the same day.
    """
    return tuple(
        _ranked(
            [hour for hour in plan.hours if hour.time.astimezone(zone).date() == day],
            now=now,
            minimum=plan.minimum,
        )
    )


def spells_on(
    plan: Plan, day: date, hours: int, *, now: datetime, zone: tzinfo
) -> tuple[Window, ...]:
    """Return every run of just so many hours that fit on one day, in time order.

    Like a window each still lasts the minimum. For a day without a favourable
    time, whose longest run would say nothing.
    """
    fitting = [
        hour
        for hour in plan.hours
        if hour.fits and hour.time.astimezone(zone).date() == day
    ]
    runs = (fitting[at : at + hours] for at in range(len(fitting) - hours + 1))
    return tuple(
        _window(run)
        for run in runs
        if run[-1].time - run[0].time == (hours - 1) * HOUR
        and run[-1].time + HOUR - max(run[0].time, now) >= plan.minimum
    )


def plan_windows(
    hours: Iterable[HourVerdict],
    *,
    now: datetime,
    minimum: timedelta,
    any_hour: bool = False,
) -> Plan:
    """Return the suggested times among rated hours, none of them over at `now`.

    `any_hour` says that the activity can be started at any hour of the day:
    starting now is then rated in the night as well. Times are suggested by
    day only, whatever it says.
    """
    hours = tuple(sorted(hours, key=lambda hour: hour.time))
    ranked = _ranked(hours, now=now, minimum=minimum)
    windows = tuple(
        sorted(
            ranked[:MAX_WINDOWS],
            key=lambda window: (max(window.start, now), window.end),
        )
    )
    suggestable = [hour for hour in hours if not hour.night]
    unknown = [hour for hour in suggestable if hour.level is Level.UNKNOWN]
    return Plan(
        hours=hours,
        minimum=minimum,
        start=_start_now(hours, now, minimum, any_hour=any_hour),
        windows=windows,
        best=ranked[0] if ranked else None,
        # Sorting keeps the ranking among those that start together.
        earliest=_earliest(ranked, now),
        earliest_favourable=_earliest(
            [window for window in ranked if window.level is Level.FAVOURABLE], now
        ),
        limiting=() if windows else _limiting(suggestable),
        hours_considered=len(suggestable),
        unknown_hours=len(unknown),
        unchecked=_unique(name for hour in suggestable for name in hour.unchecked),
        missing=_unique(name for hour in unknown for name in hour.missing),
    )
