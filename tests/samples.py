"""Situations in which, together, every phrase of a catalogue is said.

They are drawn at random from a fixed seed, and one is kept when it says a
phrase that none before it did.
"""

from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from functools import cache
from random import Random
from typing import Any

from custom_components.skyluma.activities import (
    Units,
    bring_laundry_in,
    explain_laundry,
    explain_motorcycle,
    explain_ventilation,
    laundry_on,
    motorcycle_on,
    summarize_laundry,
    summarize_motorcycle,
    summarize_ventilation,
    ventilation_on,
)
from custom_components.skyluma.activities.explanation import ENGLISH as LAUNDRY
from custom_components.skyluma.activities.motorcycle_explanation import (
    ENGLISH as RIDING,
)
from custom_components.skyluma.activities.ventilation_explanation import (
    ENGLISH as CONDITIONS,
)
from custom_components.skyluma.context import Quantity, Reason, Source, Status
from custom_components.skyluma.decision import (
    VentilationThresholds,
    evaluate_ventilation,
    explain,
    summarize_decision,
)
from custom_components.skyluma.decision.explanation import ENGLISH as DECISION

from .activities import data as hours, riding, test_ventilation as conditions
from .activities.data import HOUR, NOW, START
from .activities.test_summary import LIGHT as LONG_DAYS
from .decision.conftest import fresh, snapshot, unusable
from .decision.test_heat import FOR_HUMIDITY, FOR_PM25, last_reading

KMH = Units(wind_speed="km/h")
ENGLISH = {
    "advice": DECISION,
    "laundry": LAUNDRY,
    "riding": RIDING,
    "conditions": CONDITIONS,
}

type Say = Callable[[Mapping[str, str]], str | None]


@dataclass(frozen=True)
class Sample:
    """One text about one situation, in the words it is given."""

    catalogue: str
    kind: str
    say: Say
    # The phrases that it is made of.
    keys: frozenset[str]


class _Listening(dict[str, str]):
    """A catalogue that remembers what was asked of it."""

    def __init__(self, phrases: Mapping[str, str]) -> None:
        super().__init__(phrases)
        self.asked: set[str] = set()

    def get(self, key: str, default: Any = None) -> Any:
        self.asked.add(key)
        return super().get(key, default)


_WEATHER: list[dict[str, Any]] = [
    *({"icon": code} for code in ("45", "48", "51", "56", "61", "66", "71", "77")),
    *({"icon": code} for code in ("80", "85", "95", "96", "99", None)),
    *({"icon": "50d", "conditionId": code} for code in (701, 711, 731, 762, 771, 781)),
    *({"icon": "50d", "conditionId": code} for code in (202, 511, 611, 612, 615, 741)),
    {"precipitationProbability": 80, "precipitationAmount": 2.4},
    {"precipitationProbability": 45, "precipitationAmount": 0},
    {"precipitationProbability": 25},
    {"precipitationAmount": 0.05},
    {"precipitationAmount": 0.2},
    {"precipitationAmount": 0.1, "precipitationProbability": 70},
    {"icon": "61", "precipitationAmount": 0.05, "precipitationProbability": 10},
    {"precipitationProbability": None, "precipitationAmount": None},
    *({"temperature": value, "feelsLike": value} for value in (-32, -3, 2, 6, 31, 39)),
    {"temperature": 2, "feelsLike": 0, "precipitationAmount": 1},
    {"temperature": None, "feelsLike": None},
    {"windSpeed": 12, "windGusts": None},
    {"windSpeed": 3, "windGusts": None},
    {"windSpeed": 16, "windGusts": None},
    {"windSpeed": 12, "windGusts": 13},
    {"windSpeed": 13, "windGusts": 19},
    {"windSpeed": 15, "windGusts": 27},
    {"windSpeed": 0.5, "windGusts": 1},
    {"windSpeed": None, "windGusts": None},
    {"humidity": 78},
    {"humidity": 93},
    {"humidity": None},
    {"dewPoint": 13.5},
    {"dewPoint": None},
    {"solarRadiation": 40},
    {"solarRadiation": None},
    {"visibility": 600},
    {"visibility": 90},
    {"visibility": None},
    {},
]
_AIR: list[dict[str, Any]] = [
    {"pm25": 18},
    {"pm25": 40},
    {"pm25": None},
    *(
        {"europeanAqiCategory": one, "usAqiCategory": None}
        for one in ("poor", "very-poor", "extremely-poor", None)
    ),
    *(
        {"europeanAqiCategory": None, "usAqiCategory": one}
        for one in ("unhealthy", "very-unhealthy", "hazardous")
    ),
]


def _spells(draw: Random, values: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Give one to three stretches of the forecast something of their own."""
    changed: dict[str, dict[str, Any]] = {}
    for _ in range(draw.randint(1, 3)):
        begin, own = draw.choice((0, 0, 0, 1, 2, 5, 18)), draw.choice(values)
        for hour in range(begin, begin + draw.choice((1, 3, 6, 40))):
            changed[f"h{hour}"] = changed.get(f"h{hour}", {}) | own
    return changed


def _activity_samples(draw: Random) -> Iterator[tuple[str, str, Say]]:
    now = NOW + draw.choice((-9, 0, 0, 0, 2, 6, 11)) * HOUR
    length = draw.choice((3, 6, 12, 30, 48, 72))
    units = draw.choice((KMH, KMH, KMH, Units(precipitation="in", distance="ft")))
    every = draw.choice(({}, {}, draw.choice(_WEATHER)))
    changed, today = _spells(draw, _WEATHER), date(2026, 11, 15)
    given: dict[str, Any] = {"now": now, "units": units}
    after = {"day": today + draw.choice((0, 0, 1)) * timedelta(days=1), **given}
    begin = START if now > START else now.replace(minute=0)

    weather = hours.answer(
        [
            hours.entry(at, begin, **{**every, **changed.get(f"h{at}", {})})
            for at in range(length)
        ],
        daylight=draw.choice(([], None, LONG_DAYS, LONG_DAYS)),
    )
    laundry = hours.planned(weather if draw.random() > 0.02 else None, now)
    yield "laundry", "summary", lambda p: summarize_laundry(laundry, phrases=p, **given)
    yield "laundry", "text", lambda p: explain_laundry(laundry, phrases=p, **given)
    yield "laundry", "day", lambda p: laundry_on(laundry, phrases=p, **after)
    yield "laundry", "in", lambda p: bring_laundry_in(laundry, phrases=p, **given)

    if now >= NOW:
        air = {
            f"h{at}": draw.choice(_AIR)
            for at in range(draw.choice((0, 0, 1, 3)), draw.choice((1, 5)))
        }
        ride = riding.ride(
            now,
            hours=length,
            every=every,
            earlier=draw.choice((None, riding.DRY_BEFORE, {START - HOUR: True})),
            air_quality=draw.choice((None, riding.environment(**air))),
            received=now - 7 * HOUR if draw.random() < 0.02 else None,
            members=draw.choice(({}, {"daylight": []}, {"daylight": LONG_DAYS})),
            **changed,
        )
        yield (
            "riding",
            "summary",
            lambda p: summarize_motorcycle(ride, phrases=p, **given),
        )
        yield "riding", "text", lambda p: explain_motorcycle(ride, phrases=p, **given)
        yield "riding", "day", lambda p: motorcycle_on(ride, phrases=p, **after)

    if draw.random() < 0.7:
        changed = {
            at: values | draw.choice(_AIR)
            for at, values in _spells(draw, _WEATHER).items()
        }
    raised = draw.choice((0.0, 0.0, 2.0))
    outdoors = conditions.plan(
        now,
        thresholds=VentilationThresholds(outdoor_temperature_adjustment=raised),
        start=begin,
        hours=length,
        every=every,
        weather_age=timedelta(hours=draw.choice((0, 0, 0, 0, 7))),
        **changed,
    )
    yield (
        "conditions",
        "summary",
        lambda p: summarize_ventilation(outdoors, phrases=p, **given),
    )
    yield (
        "conditions",
        "text",
        lambda p: explain_ventilation(outdoors, phrases=p, **given),
    )
    yield "conditions", "day", lambda p: ventilation_on(outdoors, phrases=p, **after)


def _advice_samples(draw: Random) -> Iterator[tuple[str, str, Say]]:
    def maybe(value: float, quantity: Quantity) -> Any:
        if draw.random() < 0.85:
            return value
        status = draw.choice((Status.MISSING, Status.STALE, Status.INVALID))
        return unusable(quantity, status, draw.choice(list(Reason)))

    limit = draw.choice((None, 60.0, 60.0))
    outside = draw.choice((4.5, 14.0, 18.0, 31.5, 36.0))
    inside = draw.choice((21.0, 24.0, 35.0))
    source = draw.choice((Source.WEATHER_CURRENT, Source.WEATHER_FORECAST))
    room = draw.choice((maybe(inside, Quantity.TEMPERATURE), inside, None))
    decision = evaluate_ventilation(
        snapshot(
            indoor=draw.choice((None, *(maybe(v, Quantity.PM25) for v in (8, 40.5)))),
            outdoor=maybe(draw.choice((8.5, 8.5, 20, 31)), Quantity.PM25),
            temperature=draw.choice(
                (*[fresh(Quantity.TEMPERATURE, outside, source)] * 6, None)
            ),
            indoor_temperature=room,
            indoor_humidity=maybe(draw.choice((45, 57, 68)), Quantity.HUMIDITY),
            outdoor_humidity=maybe(
                draw.choice((10, 40, 60, 78, 95, 98)), Quantity.HUMIDITY
            ),
        ),
        VentilationThresholds(
            indoor_humidity=limit,
            outdoor_temperature_adjustment=draw.choice((0.0, 0.0, 1.0)),
        ),
        airing=draw.choice((None, None, FOR_PM25, FOR_HUMIDITY)),
        last_indoor_temperature=draw.choice((None, last_reading(inside))),
    )
    yield "advice", "summary", lambda p: summarize_decision(decision, phrases=p)
    yield "advice", "text", lambda p: explain(decision, phrases=p)


@cache
def samples(rounds: int = 2000) -> tuple[Sample, ...]:
    """Return texts that are made of every phrase there is, as far as they are drawn."""
    draw = Random(18)  # noqa: S311 - the same ones every time
    said: dict[tuple[str, str], set[str]] = {}
    kept = []
    for _ in range(rounds):
        for catalogue, kind, say in (*_activity_samples(draw), *_advice_samples(draw)):
            phrases = _Listening(ENGLISH[catalogue])
            text = say(phrases)
            known = said.setdefault((catalogue, kind), set())
            if text is not None and not phrases.asked <= known:
                known |= phrases.asked
                kept.append(Sample(catalogue, kind, say, frozenset(phrases.asked)))
    return tuple(kept)


def unsaid(catalogue: str) -> set[str]:
    """Return the phrases that no sample is made of."""
    said = {key for one in samples() if one.catalogue == catalogue for key in one.keys}
    return set(ENGLISH[catalogue]) - said
