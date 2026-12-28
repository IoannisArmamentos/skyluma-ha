"""What is said about riding, and what is never said."""

from datetime import timedelta
from typing import Any

import pytest

from custom_components.skyluma.activities import (
    MOTORCYCLE_PHRASES,
    Units,
    explain_motorcycle,
    summarize_motorcycle,
)

from .data import HOUR, NOW, START
from .riding import COLD, DRY_BEFORE, LATE, RAIN, environment, line, ride, spell, text

US = Units(temperature="°F", wind_speed="mph", precipitation="in", distance="mi")
NO_RAIN_DATA = {"precipitationProbability": None, "precipitationAmount": None}


def test_favourable_names_the_gust_and_until_when() -> None:
    assert line() == "Dry, gusts 6 m/s · Until 17:00"
    assert line(h2=RAIN) == "Dry, gusts 6 m/s · Until 15:00"
    assert line(units=US) == "Dry, gusts 13 mph · Until 17:00"
    assert text().startswith(
        "Favourable weather for riding now: the next hour passes every check. "
        "Forecast wind up to 3 m/s, gusts up to 6 m/s. Best time in the "
        "forecast: tomorrow 08:00 to 17:00, favourable. Earlier: now until "
        "17:00, favourable."
    )


def test_strong_wind_is_never_called_light() -> None:
    """Both cases in which the application says "light wind"."""
    sixteen = {"every": {"windSpeed": 16, "windGusts": None}}
    assert line(**sixteen) == "Strong wind · 16 m/s"
    assert text(**sixteen).startswith(
        "Less favourable weather for riding now: wind 16 m/s. The gusts are "
        "not known and can be stronger. Best time"
    )
    assert text(**sixteen).endswith("Not checked: gusts.")

    just_below = {"every": {"windSpeed": 12, "windGusts": 13.9}}
    assert line(**just_below) == "Dry, gusts 13.9 m/s · Until 17:00"
    assert "Forecast wind up to 12 m/s, gusts up to 13.9 m/s." in text(**just_below)
    assert not any("light wind" in said for said in MOTORCYCLE_PHRASES["en"].values())


def test_gusts_that_are_not_known_are_said_to_be() -> None:
    given = {"h1": {"windSpeed": 12, "windGusts": None}}
    assert line(**given) == "Wind 12 m/s, gusts unknown · Until 17:00"
    said = text(**given)
    assert "as far as it could be checked" in said
    assert "passes every check" not in said
    assert (
        "Forecast wind up to 12 m/s. The gusts are not known and can be stronger."
        in said
    )


@pytest.mark.parametrize(
    ("given", "said", "sentence"),
    [
        (
            {"earlier": None},
            "Dry, recent rain unchecked",
            "precipitation in the hours before",
        ),
        ({"air_quality": None}, "Dry, air quality unchecked", "air quality"),
        (
            {"every": {"visibility": None}},
            "Dry, visibility unchecked",
            "visibility",
        ),
        ({"every": {"icon": None}}, "Dry, weather type unchecked", "the weather type"),
        (
            {"every": {"visibility": None}, "air_quality": None},
            "Dry, 2 unchecked",
            "visibility and air quality",
        ),
    ],
)
def test_checks_that_were_not_made_are_never_left_out(
    given: dict[str, Any], said: str, sentence: str
) -> None:
    assert line(**given) == f"{said} · Until 17:00"
    assert text(**given).startswith(
        "Favourable weather for riding now as far as it could be checked"
    )
    assert text(**given).endswith(f"Not checked: {sentence}.")


@pytest.mark.parametrize(
    "values",
    [{"precipitationAmount": 0.04}, {"precipitationProbability": 25}, {"icon": "61"}],
)
def test_a_trace_or_small_chance_of_rain_is_not_called_dry(
    values: dict[str, Any],
) -> None:
    assert line(h1=values) == "Low rain risk, gusts 6 m/s · Until 17:00"


def test_until_is_no_end_of_the_forecast_and_no_gap() -> None:
    # The forecast ends at 16:00, before anything changes.
    assert line(hours=3) == "Dry, gusts 6 m/s"
    assert line(skip=(3,)) == "Dry, gusts 6 m/s"
    assert line(h3={"windSpeed": None}) == "Dry, gusts 6 m/s"


def test_until_a_time_tomorrow_names_the_day() -> None:
    # No sun times: the night is not known to be dark.
    given: dict[str, Any] = {
        "members": {"daylight": []},
        "air_quality": environment(fetched=LATE),
        "h20": RAIN,
    }
    assert line(LATE, **given) == "Dry, daylight unchecked · Until tomorrow 09:00"
    # Midnight still ends today.
    midnight = {"members": {"daylight": []}, "h11": RAIN}
    assert line(NOW, **midnight).endswith(" · Until 00:00")


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        (spell(0, 2, COLD), "Cold · 7 °C · Better from 15:00"),
        ({"every": COLD}, "Cold · 7 °C"),
        (
            spell(0, 3, {"temperature": 2, "feelsLike": 0}),
            "Near freezing · 2 °C · Better at 16:00",
        ),
        ({"every": {"temperature": -2, "feelsLike": -6}}, "Freezing · -2 °C"),
        ({"every": {"feelsLike": 33}}, "Hot · 33 °C"),
        (
            {"every": {"temperature": -20, "feelsLike": -30}},
            "Extreme cold · -30 °C",
        ),
        (
            spell(0, 3, {"windGusts": 15}),
            "Strong gusts · 15 m/s · Better at 16:00",
        ),
        ({"every": {"windGusts": 19}}, "Strong gusts · 19 m/s"),
        (
            spell(0, 9, {"windGusts": 19}),
            "Strong gusts · 19 m/s · OK tomorrow 06:00",
        ),
        ({"h0": RAIN}, "Rain this hour · 2.4 mm · OK from 14:00"),
        ({"h1": RAIN}, "Rain at 14:00 · 2.4 mm · OK from 15:00"),
        # Too long for a phone with its value.
        (spell(0, 9, RAIN), "Rain this hour · OK tomorrow 06:00"),
        (
            {"h0": {"precipitationProbability": 45}},
            "Rain risk this hour · Better from 14:00",
        ),
        ({"every": {"precipitationProbability": 45}}, "Rain risk this hour · 45%"),
        ({"h1": {"icon": "95"}}, "Thunder at 14:00 · Good from 15:00"),
        ({"every": {"icon": "71"}}, "Snow this hour"),
        (
            {"h0": {"icon": "45", "visibility": None}},
            "Fog this hour · Better from 14:00",
        ),
        ({"every": {"visibility": 996}}, "Poor visibility · 990 m"),
        ({"every": {"visibility": 7}}, "Poor visibility · 7 m"),
        ({"h0": {"windSpeed": None}}, "Wind data missing · Good from 14:00"),
        ({"h0": NO_RAIN_DATA}, "Rain data missing · Good from 14:00"),
        ({"hours": 1}, "Partial forecast"),
    ],
)
def test_reason_value_and_time(given: dict[str, Any], expected: str) -> None:
    assert line(**given) == expected


def test_recent_rain_says_nothing_about_the_road() -> None:
    wet = {**DRY_BEFORE, START - HOUR: 1.2}
    assert line(earlier=wet) == "Recent rain · Better at 16:00"
    assert text(earlier=wet).startswith(
        "Less favourable weather for riding now: precipitation forecast for "
        "the hours before."
    )


def test_nothing_is_said_of_safety_or_the_road() -> None:
    for said in MOTORCYCLE_PHRASES["en"].values():
        for word in ("safe", "road", "surface", "icy", "warning"):
            assert word not in said.lower(), said


def test_dark_and_better_after_sunrise() -> None:
    evening = START + 5 * HOUR
    air = environment(fetched=evening)
    assert line(evening, air_quality=air) == "Dark outside · Better tomorrow 08:00"
    assert line(LATE) == "Dark outside · Better tomorrow 08:00"
    # Darkness is a drawback, no claim that there is no suitable time.
    assert line(evening, hours=8, air_quality=air) == "Dark outside"
    assert line(START + 3 * HOUR + timedelta(minutes=10)) == (
        "Dark at 17:00 · Better tomorrow 08:00"
    )


def test_poor_air() -> None:
    dirty = environment(h0={"europeanAqiCategory": "very-poor"})
    assert line(air_quality=dirty) == "Poor air quality · Good from 14:00"
    assert "air quality very poor (European index)" in text(air_quality=dirty)
    american = environment(h0={"usAqiCategory": "very-unhealthy"})
    assert "air quality very unhealthy (US index)" in text(air_quality=american)


def test_graver_reason_first_and_the_first_hour_before_a_later_one() -> None:
    storm = {"icon": "95", "windGusts": 20, **RAIN}
    assert line(every=storm) == "Thunder this hour"
    assert line(h0={"windGusts": 20}, h1={"icon": "95"}) == (
        "Strong gusts · 20 m/s · Good from 15:00"
    )
    # What is less favourable is not what makes it unfavourable.
    assert line(h0=COLD, h1={"windGusts": 20}) == (
        "Strong gusts at 14:00 · Good from 15:00"
    )


def test_every_unit() -> None:
    given = {"every": {"visibility": 60, "temperature": 5}, "units": US}
    assert "visibility <0.1 mi" in text(**given)
    assert "air at 41 °F" in text(**given)
    assert line(every={"visibility": 999}, units=US) == "Poor visibility · 0.6 mi"
    trace = {"precipitationProbability": None, "precipitationAmount": 0.1}
    assert line(every=trace, units=US) == "Rain this hour · <0.01 in"


def test_rain_data_that_is_missing_is_not_dry() -> None:
    said = text(h1=NO_RAIN_DATA)
    assert said.startswith(
        "Not enough data to judge the weather for riding now: precipitation "
        "data missing. This hour alone is favourable, but a ride of an hour "
        "reaches into the next."
    )
    assert "Dry" not in line(h1=NO_RAIN_DATA)


def test_no_highest_wind_is_named_when_an_hour_lacks_it() -> None:
    assert "Forecast wind" not in text(h0={"windSpeed": None})
    assert "Forecast wind" not in text(hours=1)


def test_no_suitable_time_or_none_that_is_known() -> None:
    windy = {"every": {"windGusts": 20}}
    assert (
        "No time of at least one hour between 06:00 and 22:00 is suitable in "
        "the forecast, which ends Tuesday at 13:00."
    ) in text(**windy)
    assert (
        "was found, but the forecast, which ends Tuesday at 13:00, does not "
        "have the data to rule one out."
    ) in text(**windy, h20={"windGusts": None, "windSpeed": None})
    assert line(**windy) == "Strong gusts · 20 m/s"


def test_no_forecast() -> None:
    old = ride(received=NOW - 7 * HOUR)
    assert summarize_motorcycle(old, now=NOW) == "No current forecast"
    assert explain_motorcycle(old, now=NOW) == (
        "No weather forecast is in use, so the weather for riding cannot be judged."
    )


def test_a_phrase_another_language_lacks_is_said_in_english() -> None:
    assert summarize_motorcycle(
        ride(), now=NOW, phrases={"brief_until": "Tot {time}"}
    ) == ("Dry, gusts 6 m/s · Tot 17:00")
