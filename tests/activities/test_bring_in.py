"""From when the forecast spoils laundry that hangs outside, and by what."""

from datetime import timedelta
from typing import Any

import pytest

from custom_components.skyluma.activities import (
    LaundryPlan,
    Units,
    bring_laundry_in,
    first_to_spoil,
)

from .data import HOUR, NOW, START, answer, entry, planned

RAIN = {"precipitationProbability": 70, "precipitationAmount": 1.2}
HUMID = {"humidity": 95}


def found(
    hours: int = 30, **changed: dict[str, Any]
) -> tuple[float | None, str | None]:
    """Return how many hours after START it begins and what is said, at 13:10."""
    weather = answer(
        [entry(index, **changed.get(f"h{index}", {})) for index in range(hours)]
    )
    laundry = planned(weather, NOW)
    first = first_to_spoil(laundry.plan)
    text = bring_laundry_in(laundry, now=NOW)
    return (None if first is None else (first[0].time - START) / HOUR), text


@pytest.mark.parametrize(
    ("values", "text"),
    [
        (RAIN, "Rain at 15:00 · 70%"),
        ({"precipitationProbability": 40}, "Rain risk at 15:00 · 40%"),
        ({"icon": "95"}, "Thunder at 15:00"),
        ({"icon": "95", **RAIN}, "Thunder at 15:00"),
        ({"icon": "71"}, "Snow at 15:00"),
        ({"icon": "66"}, "Freezing rain at 15:00"),
    ],
)
def test_what_spoils_laundry(values: dict[str, Any], text: str) -> None:
    assert found(h2=values, h5=RAIN) == (2, text)


@pytest.mark.parametrize(
    "values",
    [
        HUMID,
        {"temperature": -3},
        {"windGusts": 20},
        {"precipitationProbability": 39},
        {"precipitationProbability": None, "precipitationAmount": None},
    ],
)
def test_what_only_keeps_it_from_drying_does_not_count(values: dict[str, Any]) -> None:
    """The forecast also has a night, which is dark."""
    assert found(h2=values) == (None, None)


def test_rain_is_found_behind_hours_that_are_unfavourable_already() -> None:
    assert found(h0=HUMID, h1=HUMID, h2=HUMID, h3={**HUMID, **RAIN}) == (
        3,
        "Rain at 16:00 · 70%",
    )


def test_rain_now_and_rain_tomorrow() -> None:
    assert found(h0=RAIN, h1=RAIN) == (0, "Rain this hour · 70%")
    assert found(h11=RAIN) == (11, "Rain · Tomorrow 00:00 · 70%")


def test_rain_ahead_is_not_said_to_be_now_when_the_present_hour_is_missing() -> None:
    laundry = planned(answer([entry(3, **RAIN), entry(4)]), NOW)
    assert bring_laundry_in(laundry, now=NOW) == "Rain at 16:00 · 70%"


def test_rain_that_is_over_does_not_count() -> None:
    weather = answer(
        [entry(index, **(RAIN if index < 1 else {})) for index in range(9)]
    )
    later = START + HOUR + timedelta(seconds=1)
    assert first_to_spoil(planned(weather, later).plan) is None


def test_nothing_is_known_without_a_forecast() -> None:
    assert first_to_spoil(None) is None
    assert bring_laundry_in(LaundryPlan(), now=NOW) is None


def test_amount_alone_is_said_in_the_units_asked_for() -> None:
    only = {"precipitationProbability": None, "precipitationAmount": 2.54}
    laundry = planned(answer([entry(0), entry(1, **only)]), NOW)
    assert bring_laundry_in(laundry, now=NOW) == "Rain at 14:00 · 2.5 mm"
    inches = Units(precipitation="in")
    assert bring_laundry_in(laundry, now=NOW, units=inches) == "Rain at 14:00 · 0.1 in"
