"""The one line under the laundry advice: the reason, and when to start."""

from datetime import date, datetime, timedelta
from typing import Any

import pytest

from custom_components.skyluma.activities import (
    LaundryPlan,
    Units,
    summarize,
    summarize_laundry,
)
from custom_components.skyluma.activities.explanation import _BRIEF_ORDER, ENGLISH
from custom_components.skyluma.activities.laundry import (
    _LESS_FAVOURABLE_TYPES,
    _UNFAVOURABLE_TYPES,
)

from .data import HOUR, NOW, answer, entry, planned, sun

# 13:10 local time; the sun is up long enough for the hours of the night to
# matter by themselves.
LIGHT = [
    sun(date(2026, 11, 15), "00:00", "23:00"),
    sun(date(2026, 11, 16), "00:00", "23:00"),
]
RAIN = {"precipitationProbability": 70, "precipitationAmount": 1.2}


def plan(
    hours: int = 30,
    now: datetime = NOW,
    every: dict[str, Any] | None = None,
    daylight: list[dict[str, Any]] | None = LIGHT,
    **changed: dict[str, Any],
) -> LaundryPlan:
    weather = answer(
        [
            entry(index, **{**(every or {}), **changed.get(f"h{index}", {})})
            for index in range(hours)
        ],
        daylight=daylight,
    )
    return planned(weather, now)


def line(now: datetime = NOW, units: Units | None = None, **given: Any) -> str:
    return summarize_laundry(plan(now=now, **given), now=now, units=units)


def test_favourable_names_the_last_moment_to_start_not_the_end() -> None:
    assert (
        summarize(plan(hours=9))["next_end"] == NOW - timedelta(minutes=10) + 9 * HOUR
    )
    # Suitable until 22:00, which leaves four hours at 18:00.
    assert line(hours=9) == "Dry for 4 hours · Start by 18:00"


def test_favourable_with_a_small_chance_of_rain_is_not_called_dry() -> None:
    assert line(hours=9, h2={"precipitationAmount": 0.05}) == (
        "Suitable for 4 hours · Start by 18:00"
    )


@pytest.mark.parametrize(
    ("without", "said"),
    [
        ({"solarRadiation": None}, "Dry, sun unchecked"),
        ({"windGusts": None}, "Dry, gusts unchecked"),
        ({"dewPoint": None}, "Dry, dew point unchecked"),
        ({"icon": None}, "Dry, weather type unchecked"),
        ({"icon": None, "windGusts": None}, "Dry, 2 checks skipped"),
    ],
)
def test_checks_that_were_not_made_are_never_left_out(
    without: dict[str, Any], said: str
) -> None:
    assert line(hours=9, h1=without) == f"{said} · Start by 18:00"


def test_daylight_that_is_not_known() -> None:
    assert line(hours=9, daylight=[]).startswith("Dry, daylight unchecked · ")


def test_rain_ahead_and_the_next_time() -> None:
    # Dry again from 16:00 until 22:00.
    assert line(h2=RAIN) == "Rain at 15:00 · Better from 16:00"
    assert line(h8=RAIN, h2=RAIN) == "Rain at 15:00 · Better from 16:00"
    # A time of just four hours can be started at one moment only.
    assert line(hours=9, h4=RAIN) == "Rain at 17:00 · Better at 18:00"
    assert line(h6=RAIN, h2=RAIN) == "Rain at 15:00 · Better tomorrow 06:00"
    # The present hour.
    assert line(h0=RAIN) == "Rain this hour · Better from 14:00"


def test_rain_without_a_later_time_gives_the_value() -> None:
    assert line(hours=5, h2=RAIN) == "Rain at 15:00 · 70%"
    amount = {"precipitationProbability": None, "precipitationAmount": 1.2}
    assert line(hours=5, h2=amount) == "Rain at 15:00 · 1.2 mm"
    assert line(hours=5, h2=amount, units=Units(precipitation="in")) == (
        "Rain at 15:00 · 0.05 in"
    )


def test_a_chance_alone_is_a_risk_and_not_announced_as_rain() -> None:
    chance = {"precipitationProbability": 45}
    assert line(hours=5, h2=chance) == "Rain risk at 15:00 · 45%"
    unknown = {"precipitationProbability": 45, "precipitationAmount": None}
    assert line(hours=5, h2=unknown) == "Rain risk at 15:00 · 45%"
    slight = {"precipitationProbability": 25}
    assert line(hours=9, h2=slight) == "Rain risk at 15:00 · Better from 16:00"


def test_first_obstacle_wins_and_the_graver_one_within_an_hour() -> None:
    storm = {"icon": "95", "temperature": -1, "dewPoint": -9, **RAIN}
    assert line(hours=5, h1={"humidity": 90}, h2=storm) == "Too humid at 14:00 · 90%"
    assert line(hours=5, h2=storm) == "Thunder at 15:00"
    # A less favourable hour before it is not what makes it unfavourable.
    assert line(hours=5, h0={"humidity": 70}, h2=RAIN) == "Rain at 15:00 · 70%"


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ({"humidity": 90}, "Too humid · 90%"),
        ({"temperature": -2, "dewPoint": -9}, "Freezing · -2 °C"),
        ({"icon": "71"}, "Snow this hour"),
        ({"humidity": 72}, "High humidity · Start by 18:00"),
        ({"temperature": 10, "dewPoint": 1}, "Cool air · Start by 18:00"),
        ({"windSpeed": 12}, "Strong wind · Start by 18:00"),
        ({"windSpeed": 1}, "Little wind · Start by 18:00"),
        ({"windGusts": 15}, "Strong gusts · Start by 18:00"),
        ({"dewPoint": 14}, "Damp air · Start by 18:00"),
        ({"solarRadiation": 40}, "Little sun · Start by 18:00"),
    ],
)
def test_each_reason_for_the_whole_forecast(
    values: dict[str, Any], expected: str
) -> None:
    assert line(hours=9, every=values) == expected


def test_less_favourable_now_and_better_later() -> None:
    damp = {"humidity": 72}
    assert line(hours=9, h0=damp, h1=damp) == "High humidity · Better from 15:00"
    assert line(hours=9, h3=damp) == "High humidity at 16:00 · Better from 17:00"
    assert line(**{f"h{index}": damp for index in range(9)}) == (
        "High humidity · Better tomorrow 06:00"
    )


def test_units() -> None:
    us = Units(temperature="°F", wind_speed="mph")
    frost = {"temperature": -2, "dewPoint": -9}
    assert line(hours=9, every=frost, units=us) == "Freezing · 28 °F"


def test_dark_and_the_hours_of_the_night() -> None:
    # The sun sets at 16:45, so the hour from 17:00 is dark.
    assert line(daylight=None) == "Dark at 17:00 · Better tomorrow 08:00"
    assert line(now=NOW + 5 * HOUR, daylight=None) == (
        "Dark outside · Better tomorrow 08:00"
    )
    # In a long summer evening the hours after 22:00 are the only obstacle.
    assert line(now=NOW + 6 * HOUR) == "Too late today · Better tomorrow 06:00"
    assert line(now=NOW + 10 * HOUR) == "Too late today · Better tomorrow 06:00"
    assert line(now=NOW + 15 * HOUR) == "Too early · Better from 06:00"


def test_missing_data() -> None:
    assert line(hours=9, h1={"humidity": None}) == (
        "No humidity forecast · OK from 15:00"
    )
    assert line(hours=9, h4={"humidity": None}) == (
        "No humidity forecast · OK at 18:00"
    )
    assert line(hours=5, h1={"humidity": None, "windSpeed": None}) == (
        "Forecast incomplete"
    )
    assert line(hours=3) == "Forecast incomplete"
    assert line(h1={"humidity": None}, h7=RAIN) == (
        "No humidity forecast · OK from 15:00"
    )
    assert line(h3={"humidity": None}, h7=RAIN) == (
        "No humidity forecast · OK tomorrow 06:00"
    )
    assert summarize_laundry(LaundryPlan(), now=NOW) == "No current forecast"


def test_every_kind_of_reason_has_a_place_and_words() -> None:
    kinds = {*_UNFAVOURABLE_TYPES.values(), *_LESS_FAVOURABLE_TYPES.values()}
    named = {
        key.removeprefix("brief_")
        for key in ENGLISH
        if key.startswith("brief_") and key.removeprefix("brief_") in _BRIEF_ORDER
    }
    assert set(_BRIEF_ORDER) == kinds | named | {"rain"}
