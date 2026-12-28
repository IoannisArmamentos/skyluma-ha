"""What the forecast says about laundry, in words."""

from datetime import UTC, date, datetime, timedelta
from typing import Any

import pytest

from custom_components.skyluma.activities import (
    HourVerdict,
    LaundryPlan,
    Level,
    Units,
    explain_laundry,
)
from custom_components.skyluma.activities.explanation import ENGLISH
from custom_components.skyluma.activities.plan import plan_windows

from .data import BRUSSELS, HOUR, NOW, START, answer, entry, planned, sun

LIGHT = [
    sun(date(2026, 11, 15), "00:00", "23:00"),
    sun(date(2026, 11, 16), "06:00", "23:00"),
]
US = Units(temperature="°F", wind_speed="mph", precipitation="in")


def said(
    hours: int = 30,
    now: datetime = NOW,
    units: Units | None = None,
    every: dict[str, Any] | None = None,
    **changed: dict[str, Any],
) -> str:
    """Return the sentences for hours that pass every rule, but for the changes."""
    weather = answer(
        [
            entry(index, **(every or {}), **changed.get(f"h{index}", {}))
            for index in range(hours)
        ],
        daylight=LIGHT,
    )
    return explain_laundry(planned(weather, now), now=now, units=units)


def test_favourable_now_with_a_longer_time_tomorrow() -> None:
    assert said() == (
        "Favourable for hanging laundry out now: the next 4 hours pass every "
        "check. Best time in the forecast: tomorrow 07:00 to 19:00, favourable. "
        "Earlier: now until 22:00 (start by 18:00), favourable."
    )


def test_favourable_hour_before_rain() -> None:
    rain = {"precipitationProbability": 60, "precipitationAmount": 0.4}
    assert said(h2=rain) == (
        "Unfavourable for hanging laundry out now: too wet (60% chance of "
        "precipitation, up to 0.4 mm per hour), from 15:00. This hour alone is "
        "favourable, but laundry needs 4 suitable hours in a row. Best time in "
        "the forecast: tomorrow 07:00 to 19:00, favourable. Earlier: today 16:00 "
        "to 22:00, favourable."
    )


def test_less_favourable_now_and_a_better_time_later() -> None:
    assert said(hours=9, h1={"humidity": 70}, h2={"humidity": 70}) == (
        "Less favourable for hanging laundry out now: humidity 70%, from 14:00. "
        "Best time in the forecast: today 16:00 to 22:00, favourable. Earlier: "
        "now until 22:00 (start by 18:00), less favourable."
    )


def test_missing_data_and_a_forecast_that_ends() -> None:
    assert said(hours=9, h1={"humidity": None}) == (
        "Not enough data to judge hanging laundry out now: humidity data "
        "missing. This hour alone is favourable, but laundry needs 4 suitable "
        "hours in a row. Best time in the forecast: today 15:00 to 22:00, "
        "favourable."
    )
    assert said(hours=3) == (
        "Not enough data to judge hanging laundry out now: the forecast does "
        "not cover all of the next 4 hours. This hour alone is favourable, but "
        "laundry needs 4 suitable hours in a row. No time of at least 4 hours "
        "between 06:00 and 22:00 was found, but the forecast, which ends today "
        "at 16:00, does not have the data to rule one out."
    )


def test_evening() -> None:
    assert said(now=NOW + 6 * HOUR) == (
        "Unfavourable for hanging laundry out now: outside the hours from "
        "06:00 to 22:00, from 22:00. This hour alone is favourable, but laundry "
        "needs 4 suitable hours in a row. Best time in the forecast: tomorrow "
        "07:00 to 19:00, favourable."
    )


def test_nothing_suitable_names_what_else_limits_the_coming_hours() -> None:
    damp = {"humidity": 92, "temperature": 4, "dewPoint": 3}
    assert said(every=damp) == (
        "Unfavourable for hanging laundry out now: humidity 92%. No time of at "
        "least 4 hours between 06:00 and 22:00 is suitable in the forecast, "
        "which ends tomorrow at 19:00. Main limits: humidity 92%; after dark; "
        "air at 4 °C, laundry dries slowly."
    )
    # What was said already is not said again.
    assert said(hours=9, every={"icon": "71", "temperature": -2, "dewPoint": -9}) == (
        "Unfavourable for hanging laundry out now: snow forecast; air at -2 °C, "
        "laundry would freeze. No time of at least 4 hours between 06:00 and "
        "22:00 is suitable in the forecast, which ends today at 22:00."
    )


def test_values_in_the_units_asked_for_and_what_was_not_checked() -> None:
    windy = {
        "solarRadiation": None,
        "temperature": 3,
        "dewPoint": 2,
        "windSpeed": 12,
        "windGusts": 16,
    }
    assert said(hours=9, units=US, every=windy) == (
        "Less favourable for hanging laundry out now: air at 37 °F, laundry "
        "dries slowly; wind 27 mph; gusts 36 mph; air within 1.8 °F of the dew "
        "point. Best time in the forecast: now until 22:00 (start by 18:00), less "
        "favourable. Not checked: sunshine."
    )
    assert said(hours=9, units=US, every={"precipitationAmount": 2.5}).startswith(
        "Unfavourable for hanging laundry out now: too wet (up to 0.1 in per hour)."
    )
    assert "little wind (0.5 m/s)" in said(every={"windSpeed": 0.5})
    assert "little wind (1 mph)" in said(units=US, every={"windSpeed": 0.5})
    assert "little sunshine (40 W/m²)" in said(every={"solarRadiation": 40})
    assert said(hours=9, every={"precipitationProbability": 25}).startswith(
        "Less favourable for hanging laundry out now: 25% chance of precipitation."
    )


def test_several_checks_not_made_are_listed() -> None:
    bare = {"icon": None, "windGusts": None, "dewPoint": None}
    assert said(hours=9, every=bare).endswith(
        "Not checked: the weather type, gusts and dew point."
    )


@pytest.mark.parametrize(
    ("icon", "condition_id", "words"),
    [
        ("95", None, "thunderstorm forecast"),
        ("99", None, "thunderstorm with hail forecast"),
        ("67", None, "freezing rain forecast"),
        ("56", None, "freezing drizzle forecast"),
        ("86", None, "snow showers forecast"),
        ("13d", 611, "sleet forecast"),
        ("50d", 781, "tornado forecast"),
        ("50d", 762, "volcanic ash forecast"),
        ("50d", 771, "squalls forecast"),
        ("50d", 711, "smoke forecast"),
        ("50d", 751, "dust or sand forecast"),
    ],
)
def test_weather_types(icon: str, condition_id: int | None, words: str) -> None:
    text = said(hours=9, every={"icon": icon, "conditionId": condition_id})
    assert f"hanging laundry out now: {words}" in text


def test_no_forecast() -> None:
    assert explain_laundry(planned(None), now=NOW) == (
        "No weather forecast is in use, so drying laundry outside cannot be judged."
    )


def test_time_under_way_that_ends_on_another_day_names_it() -> None:
    hours = [
        HourVerdict(
            time=START + index * HOUR,
            level=Level.FAVOURABLE,
            findings=(),
            unchecked=(),
            missing=(),
            night=False,
            dry=True,
        )
        for index in range(60)
    ]
    plan = plan_windows(hours, now=NOW, minimum=timedelta(hours=4))
    laundry = LaundryPlan(plan=plan, zone=BRUSSELS)
    # 13:10 on Sunday, 15 November, to 01:00 on Wednesday.
    assert explain_laundry(laundry, now=NOW).endswith(
        "Best time in the forecast: now until Wednesday 01:00, favourable."
    )
    # A time that ends at midnight ends today.
    until_midnight = plan_windows(hours[:11], now=NOW, minimum=timedelta(hours=4))
    assert explain_laundry(
        LaundryPlan(plan=until_midnight, zone=BRUSSELS), now=NOW
    ).endswith(
        "Best time in the forecast: now until 00:00 (start by 20:00), favourable."
    )


def test_time_the_clock_shows_twice_is_named_with_its_zone() -> None:
    # Brussels, 25 October 2026: 02:00 to 03:00 happens at 00:00 UTC, in
    # summer time, and again at 01:00 UTC.
    start = datetime(2026, 10, 24, 20, tzinfo=UTC)
    hours = [
        HourVerdict(
            time=start + index * HOUR,
            level=Level.FAVOURABLE,
            findings=(),
            unchecked=(),
            missing=(),
            night=False,
            dry=True,
        )
        for index in range(5)
    ]
    now = start - HOUR
    first = plan_windows(hours[:4], now=now, minimum=timedelta(hours=4))
    assert explain_laundry(LaundryPlan(plan=first, zone=BRUSSELS), now=now).endswith(
        "Best time in the forecast: today 22:00 to 02:00 CEST, favourable."
    )
    second = plan_windows(hours, now=now, minimum=timedelta(hours=4))
    assert explain_laundry(LaundryPlan(plan=second, zone=BRUSSELS), now=now).endswith(
        "Best time in the forecast: today 22:00 to 02:00 CET, favourable."
    )


def test_phrase_missing_from_a_catalogue_is_the_english_one() -> None:
    weather = answer([entry(index) for index in range(9)], daylight=LIGHT)
    text = explain_laundry(
        planned(weather), now=NOW, phrases={"level_favourable": "gunstig"}
    )
    assert text.endswith(
        "Best time in the forecast: now until 22:00 (start by 18:00), gunstig."
    )
    assert all(isinstance(phrase, str) for phrase in ENGLISH.values())


def test_favourable_does_not_claim_checks_that_were_not_made() -> None:
    assert said(hours=9, every={"solarRadiation": None}) == (
        "Favourable for hanging laundry out now as far as it could be checked: "
        "none of the checks made for the next 4 hours speaks against it. Best "
        "time in the forecast: now until 22:00 (start by 18:00), favourable. Not "
        "checked: sunshine."
    )
    bare = {"icon": None, "windGusts": None, "dewPoint": None, "solarRadiation": None}
    assert said(hours=9, every=bare) == (
        "Favourable for hanging laundry out now as far as it could be checked: "
        "none of the checks made for the next 4 hours speaks against it. Best "
        "time in the forecast: now until 22:00 (start by 18:00), favourable. Not "
        "checked: the weather type, gusts, dew point and sunshine."
    )


def test_favourable_names_every_check_only_when_every_check_was_made() -> None:
    # The gap is in a later hour, which starting now does not take.
    text = said(hours=9, h7={"solarRadiation": None})
    assert text == (
        "Favourable for hanging laundry out now: the next 4 hours pass every "
        "check. Best time in the forecast: now until 22:00 (start by 18:00), "
        "favourable. Not checked: sunshine."
    )


def test_unknown_daylight_is_a_check_that_was_not_made() -> None:
    weather = answer([entry(index) for index in range(9)], daylight=[])
    assert explain_laundry(planned(weather), now=NOW) == (
        "Favourable for hanging laundry out now as far as it could be checked: "
        "none of the checks made for the next 4 hours speaks against it. Best "
        "time in the forecast: now until 22:00 (start by 18:00), favourable. Not "
        "checked: daylight."
    )


def test_gap_in_the_forecast_is_not_called_its_end() -> None:
    weather = answer(
        [entry(index) for index in range(30) if index != 2], daylight=LIGHT
    )
    assert explain_laundry(planned(weather), now=NOW) == (
        "Not enough data to judge hanging laundry out now: the forecast does "
        "not cover all of the next 4 hours. This hour alone is favourable, but "
        "laundry needs 4 suitable hours in a row. Best time in the forecast: "
        "tomorrow 07:00 to 19:00, favourable. Earlier: today 16:00 to 22:00, "
        "favourable."
    )
    # The same words fit a forecast that ends too soon.
    assert said(hours=3).startswith(
        "Not enough data to judge hanging laundry out now: the forecast does "
        "not cover all of the next 4 hours."
    )


def test_earlier_time_that_is_not_among_the_three_best_is_named() -> None:
    wet = {"precipitationAmount": 1.0}
    changed = {f"h{index}": {"humidity": 70} for index in range(9)}
    # Tomorrow from 07:00: one wet hour at 12:00 and another at 17:00.
    text = said(hours=49, h23=wet, h28=wet, **changed)
    assert text == (
        "Less favourable for hanging laundry out now: humidity 70%. Best time "
        "in the forecast: Tuesday 06:00 to 14:00, favourable. First favourable "
        "time: tomorrow 07:00 to 12:00. Earlier: now "
        "until 22:00 (start by 18:00), less favourable. Not checked: daylight."
    )
