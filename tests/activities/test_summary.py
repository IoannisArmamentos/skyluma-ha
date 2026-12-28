"""The one line under the laundry advice: the reason, and when to start."""

from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from custom_components.skyluma.activities import (
    LaundryPlan,
    Units,
    explain_laundry,
    summarize,
    summarize_laundry,
)
from custom_components.skyluma.activities.explanation import (
    _BRIEF_ORDER,
    ENGLISH,
    Explainer,
)
from custom_components.skyluma.activities.laundry import (
    _LESS_FAVOURABLE_TYPES,
    _UNFAVOURABLE_TYPES,
)

from .data import HOUR, NOW, START, answer, entry, planned, sun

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
        "Good for 4 hours · Start by 18:00"
    )


@pytest.mark.parametrize(
    ("without", "said"),
    [
        ({"solarRadiation": None}, "Dry, sun unchecked"),
        ({"windGusts": None}, "Dry, gusts unchecked"),
        ({"dewPoint": None}, "Dry, dew point unchecked"),
        ({"icon": None}, "Dry, weather type unchecked"),
        ({"icon": None, "windGusts": None}, "Dry, 2 unchecked"),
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
    assert line(h2=RAIN) == "Rain at 15:00 · Good from 16:00"
    assert line(h8=RAIN, h2=RAIN) == "Rain at 15:00 · Good from 16:00"
    # A time of just four hours can be started at one moment only.
    assert line(hours=9, h4=RAIN) == "Rain at 17:00 · Good at 18:00"
    assert line(h6=RAIN, h2=RAIN) == "Rain at 15:00 · Tomorrow 06:00"
    # The present hour.
    assert line(h0=RAIN) == "Rain this hour · Good from 14:00"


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
        ({"humidity": 72}, "Humid · Start by 18:00"),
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
    assert line(hours=9, h0=damp, h1=damp) == "Humid · Better from 15:00"
    assert line(hours=9, h3=damp) == "Humid at 16:00 · Better from 17:00"
    assert line(**{f"h{index}": damp for index in range(9)}) == (
        "Humid · Better tomorrow 06:00"
    )


def test_units() -> None:
    us = Units(temperature="°F", wind_speed="mph")
    frost = {"temperature": -2, "dewPoint": -9}
    assert line(hours=9, every=frost, units=us) == "Freezing · 28 °F"


def test_dark_and_the_hours_of_the_night() -> None:
    # The sun sets at 16:45, so the hour from 17:00 is dark.
    assert line(daylight=None) == "Dark at 17:00 · Tomorrow 08:00"
    assert line(now=NOW + 5 * HOUR, daylight=None) == ("Dark outside · Tomorrow 08:00")
    # In a long summer evening the hours after 22:00 are the only obstacle.
    assert line(now=NOW + 6 * HOUR) == "Too late today · Tomorrow 06:00"
    assert line(now=NOW + 10 * HOUR) == "Too late today · Tomorrow 06:00"
    assert line(now=NOW + 15 * HOUR) == "Too early · Good from 06:00"


def test_missing_data() -> None:
    assert line(hours=9, h1={"humidity": None}) == (
        "Humidity data missing · Good from 15:00"
    )
    assert line(hours=9, h4={"humidity": None}) == (
        "Humidity data missing · Good at 18:00"
    )
    assert line(hours=5, h1={"humidity": None, "windSpeed": None}) == (
        "Partial forecast"
    )
    assert line(hours=3) == "Partial forecast"
    assert line(h1={"humidity": None}, h7=RAIN) == (
        "Humidity data missing · Good from 15:00"
    )
    assert line(h3={"humidity": None}, h7=RAIN) == (
        "Humidity data missing · Tomorrow 06:00"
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


def test_first_favourable_time_is_named_beside_three_longer_ones() -> None:
    # At 14:10: humid until 16:00, favourable until 21:00. The next two days hold
    # three longer favourable times, which are the three that are kept.
    now = NOW + HOUR
    given = {
        "hours": 58,
        "now": now,
        "h1": {"humidity": 70},
        "h2": {"humidity": 70},
        "h8": RAIN,
        "h24": RAIN,
        "daylight": [
            sun(date(2026, 11, day), "06:00", "23:00") for day in (15, 16, 17)
        ],
    }
    found = plan(**given).plan
    assert found is not None
    assert [window.start - START for window in found.windows] == [
        18 * HOUR,
        25 * HOUR,
        42 * HOUR,
    ]
    assert found.earliest_favourable is not None
    assert found.earliest_favourable.start == START + 3 * HOUR
    assert line(**given) == "Humid · Better from 16:00"
    assert (
        "First favourable time: today 16:00 to 21:00. Earlier: now until 21:00 "
        "(start by 17:00), less favourable."
    ) in explain_laundry(plan(**given), now=now)
    # What the attributes name is ranked and found as before.
    attributes = summarize(plan(**given))
    assert attributes["best_start"] == START + 42 * HOUR
    assert attributes["next_start"] == START + HOUR
    assert attributes["next_level"] == "less_favourable"


def test_less_favourable_time_is_not_called_good() -> None:
    humid = {f"h{index}": {"humidity": 70} for index in range(3, 9)}
    assert line(hours=9, h2=RAIN, **humid) == "Rain at 15:00 · OK from 16:00"
    humid = {f"h{index}": {"humidity": 70} for index in range(9, 34)}
    wet = {f"h{index}": RAIN for index in range(2, 9)}
    assert line(hours=33, **wet, **humid) == "Rain at 15:00 · OK tomorrow 06:00"


def test_missing_rain_data_is_neither_dry_nor_a_risk() -> None:
    nothing = {"precipitationProbability": None, "precipitationAmount": None}
    assert line(hours=9, h1=nothing) == "Rain data missing · Good from 15:00"
    assert "precipitation data missing" in explain_laundry(
        plan(hours=9, h1=nothing), now=NOW
    )
    none = {"precipitationProbability": 0, "precipitationAmount": 0}
    assert line(hours=9, h1=none) == "Dry for 4 hours · Start by 18:00"


def test_evening_and_night_without_a_later_time() -> None:
    evening, night = NOW + 6 * HOUR, NOW + 15 * HOUR
    wet = {f"h{index}": RAIN for index in range(16, 33)}
    # The whole of tomorrow is known and unsuitable.
    assert line(hours=33, now=evening, **wet) == "No suitable time in forecast"
    assert line(hours=33, now=night, **wet) == "No suitable time in forecast"
    assert "is suitable in the forecast" in explain_laundry(
        plan(hours=33, now=evening, **wet), now=evening
    )
    # Hours that cannot be judged, a gap, and a forecast that is too short.
    unknown = {**wet, **{f"h{index}": {"humidity": None} for index in range(20, 25)}}
    said = "No time found · Partial forecast"
    assert line(hours=33, now=evening, **unknown) == said
    assert line(hours=14, now=evening) == said
    assert line(hours=19, now=night) == said
    assert "does not have the data to rule one out" in explain_laundry(
        plan(hours=14, now=evening), now=evening
    )
    # Three such hours are too few to hide a time.
    few = {**wet, **{f"h{index}": {"humidity": None} for index in range(20, 23)}}
    assert line(hours=33, now=evening, **few) == "No suitable time in forecast"


# Brussels in the middle of November: light from 08:00 to 16:45.
NOVEMBER = [sun(date(2026, 11, day), "07:00", "15:45") for day in (15, 16, 17)]


def test_darkness_without_a_later_time_says_so() -> None:
    late = NOW + 10 * HOUR  # 23:10
    wet = {f"h{index}": RAIN for index in range(11, 35)}
    wet_tomorrow = {f"h{index}": RAIN for index in range(17, 35)}
    # Rain through the whole of tomorrow, and a forecast that ends at 03:00.
    complete = {"hours": 35, "now": late, "daylight": NOVEMBER, **wet_tomorrow}
    short = {"hours": 14, "now": late, "daylight": NOVEMBER}
    assert line(**complete) == "No suitable time in forecast"
    assert line(**short) == "No time found · Partial forecast"
    assert "is suitable in the forecast" in explain_laundry(plan(**complete), now=late)
    assert "does not have the data to rule one out" in explain_laundry(
        plan(**short), now=late
    )
    # Before dawn, and in the afternoon when darkness is what is ahead.
    dawn, afternoon = NOW + 15 * HOUR, NOW + 2 * HOUR
    assert line(**{**complete, "now": dawn}) == "No suitable time in forecast"
    assert line(**{**complete, "now": afternoon}) == "No suitable time in forecast"
    # Rain in the same hour is the graver reason and stays.
    assert line(hours=35, now=late, daylight=NOVEMBER, h10=RAIN, **wet) == (
        "Rain this hour · 70%"
    )
    # Darkness hides a merely humid hour, with and without a later time.
    humid = {"h10": {"humidity": 90}}
    assert line(**complete, **humid) == "No suitable time in forecast"


def test_darkness_with_a_later_time_keeps_the_reason() -> None:
    late = NOW + 10 * HOUR
    given = {"hours": 35, "daylight": NOVEMBER}
    assert line(now=late, **given) == "Dark outside · Tomorrow 08:00"
    assert line(now=late, h10={"humidity": 90}, **given) == (
        "Dark outside · Tomorrow 08:00"
    )
    assert line(now=late, h10=RAIN, **given) == "Rain this hour · Tomorrow 08:00"
    humid = {f"h{index}": {"humidity": 70} for index in range(17, 35)}
    assert line(now=late, **given, **humid) == "Dark outside · OK tomorrow 08:00"


def test_by_day_the_reason_is_named_as_before() -> None:
    wet = {f"h{index}": RAIN for index in range(2, 35)}
    given = {"hours": 35, "daylight": NOVEMBER}
    assert line(**given) == "Dark at 17:00 · Tomorrow 08:00"
    assert line(now=NOW - HOUR / 6, **given) == "Dry for 4 hours · Start by 13:00"
    # A reason of its own is named even when no suitable time follows.
    assert line(**given, **wet) == "Rain at 15:00 · 70%"


@pytest.mark.parametrize(
    ("millimetres", "metric", "imperial"),
    [
        (0.0, "0 mm", "0 in"),
        (0.01, "<0.1 mm", "<0.01 in"),
        (0.04, "<0.1 mm", "<0.01 in"),
        (0.1, "0.1 mm", "<0.01 in"),
        (0.12, "0.1 mm", "<0.01 in"),
        (0.13, "0.1 mm", "0.01 in"),
        (0.254, "0.3 mm", "0.01 in"),
        (25.4, "25.4 mm", "1 in"),
    ],
)
def test_amount_that_is_not_none_is_never_shown_as_none(
    millimetres: float, metric: str, imperial: str
) -> None:
    for unit, expected in (("mm", metric), ("in", imperial)):
        explainer = Explainer(LaundryPlan(), NOW, ENGLISH, Units(precipitation=unit))
        assert explainer._amount(millimetres) == expected
    if millimetres >= 0.1:
        wet = {"precipitationProbability": None, "precipitationAmount": millimetres}
        assert line(hours=5, h2=wet, units=Units(precipitation="in")) == (
            f"Rain at 15:00 · {imperial}"
        )


@pytest.mark.parametrize(
    ("zone", "minutes"),
    [("Asia/Kolkata", 330), ("Asia/Kathmandu", 345), ("Europe/Brussels", 60)],
)
def test_plan_is_due_again_when_the_day_changes_at_the_location(
    zone: str, minutes: int
) -> None:
    midnight = datetime(2026, 11, 16, tzinfo=ZoneInfo(zone))
    weather = answer(
        [entry(index) for index in range(40)],
        daylight=[],
        zone=zone,
        offset=minutes * 60,
    )
    before = planned(weather, midnight - timedelta(minutes=1))
    at = planned(weather, midnight)
    assert before.next_change_at == midnight
    assert at.next_change_at is not None
    assert at != before
    assert "tomorrow" in summarize_laundry(before, now=midnight - HOUR / 60).lower()
    assert "tomorrow" not in summarize_laundry(at, now=midnight)


@pytest.mark.parametrize(
    ("values", "said"),
    [
        ({"humidity": 65.3}, "humidity 65.3%"),
        ({"humidity": 85.4}, "humidity 85.4%"),
        ({"temperature": 11.8, "dewPoint": 2}, "air at 11.8 °C"),
        ({"windSpeed": 1.97}, "little wind (1.97 m/s)"),
        ({"solarRadiation": 99.7}, "little sunshine (99.7 W/m²)"),
        ({"precipitationProbability": 39.6}, "39.6% chance"),
    ],
)
def test_no_value_is_shown_on_the_other_side_of_a_limit(
    values: dict[str, Any], said: str
) -> None:
    assert said in explain_laundry(plan(hours=9, every=values), now=NOW)
