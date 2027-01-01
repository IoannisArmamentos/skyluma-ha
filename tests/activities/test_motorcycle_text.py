"""What is said about riding, and what is never said."""

from datetime import timedelta
from typing import Any

import pytest

from custom_components.skyluma.activities import (
    MOTORCYCLE_PHRASES,
    Level,
    Units,
    explain_motorcycle,
    summarize_motorcycle,
)

from .data import BRUSSELS, HOUR, NOW, START
from .riding import COLD, DRY_BEFORE, LATE, RAIN, environment, line, ride, spell, text

US = Units(temperature="°F", wind_speed="mph", precipitation="in", distance="ft")
NO_RAIN_DATA = {"precipitationProbability": None, "precipitationAmount": None}


def test_favourable_names_the_gust_and_until_when() -> None:
    assert line() == "Dry · Gusts 6 m/s · Start by 16:00"
    assert line(h2=RAIN) == "Dry · Gusts 6 m/s · Start by 14:00"
    assert line(units=US) == "Dry · Gusts 13 mph · Start by 16:00"
    assert text().startswith(
        "Favourable weather for riding now: the next hour passes every check. "
        "Forecast wind up to 3 m/s, gusts up to 6 m/s. Best time in the "
        "forecast: tomorrow 08:00 to 17:00, favourable. Earlier: now until "
        "17:00 (start by 16:00), favourable."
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
    assert line(**just_below) == "Dry · Gusts 13.9 m/s · Start by 16:00"
    assert "Forecast wind up to 12 m/s, gusts up to 13.9 m/s." in text(**just_below)
    assert not any("light wind" in said for said in MOTORCYCLE_PHRASES["en"].values())


def test_wind_that_counts_only_without_a_gust_is_named_as_the_wind() -> None:
    windy: dict[str, Any] = {"every": {"windSpeed": 13.9, "windGusts": None}}
    assert line(**windy) == "Gusts unknown · Wind 13.9 m/s"
    assert text(**windy).startswith(
        "Less favourable weather for riding now: wind 13.9 m/s with unknown "
        "gusts, which can be stronger. Best time"
    )
    # Next to the limit in the units of the sensors: 9 m/s is 32.4 km/h.
    nine: dict[str, Any] = {"every": {"windSpeed": 9, "windGusts": None}}
    assert line(**nine, units=KMH) == "Gusts unknown · Wind 32.4 km/h"
    # Where the time needs the room, the value is in the explanation alone.
    assert line(**spell(0, 3, {"windSpeed": 12, "windGusts": None})) == (
        "Gusts unknown · Better at 16:00"
    )


def test_gusts_that_are_not_known_are_said_to_be() -> None:
    given = {"h1": {"windSpeed": 8.9, "windGusts": None}}
    assert line(**given) == "Wind 8.9 m/s, gusts unknown · Start by 16:00"
    said = text(**given)
    assert "as far as it could be checked" in said
    assert "passes every check" not in said
    assert (
        "Forecast wind up to 8.9 m/s. The gusts are not known and can be stronger."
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
    assert line(**given) == f"{said} · Start by 16:00"
    assert text(**given).startswith(
        "Favourable weather for riding now as far as it could be checked"
    )
    assert text(**given).endswith(f"Not checked: {sentence}.")


@pytest.mark.parametrize(
    "values",
    [{"precipitationAmount": 0.04}, {"precipitationProbability": 25}, {"icon": "51"}],
)
def test_a_trace_or_small_chance_of_rain_is_not_called_dry(
    values: dict[str, Any],
) -> None:
    assert line(h1=values) == "Low rain risk · Start by 16:00"


@pytest.mark.parametrize(
    ("given", "last"),
    [
        # It is dark from 17:00, or wet from 15:00.
        ({}, "16:00"),
        ({"h2": RAIN}, "14:00"),
        # A later start is not known to be favourable.
        ({"hours": 3}, "15:00"),
        ({"h3": {"windSpeed": None}}, "15:00"),
    ],
)
def test_last_start_leaves_a_whole_favourable_ride(
    given: dict[str, Any], last: str
) -> None:
    assert line(**given).endswith(f" · Start by {last}")
    assert f"(start by {last}), favourable" in text(**given)
    # So it is: at that moment it is favourable, and a moment later not.
    hour, minute = map(int, last.split(":"))
    moment = NOW.astimezone(BRUSSELS).replace(hour=hour, minute=minute, second=0)
    again: dict[str, Any] = {"air_quality": environment(fetched=NOW + 2 * HOUR)}
    for wait, level in (
        (timedelta(0), Level.FAVOURABLE),
        (timedelta(minutes=1), None),
    ):
        plan = ride(moment + wait, **given, **again).plan
        assert plan is not None
        assert (plan.start.level is Level.FAVOURABLE) is (level is not None)


def test_last_start_the_next_day_or_at_midnight_names_the_day() -> None:
    # No sun times: the night is not known to be dark, and no time is
    # suggested at night, so the last start is a sentence of its own.
    given: dict[str, Any] = {
        "members": {"daylight": []},
        "air_quality": environment(fetched=LATE),
        "h20": RAIN,
    }
    assert line(LATE, **given) == ("Dry, daylight unchecked · Start by tomorrow 08:00")
    assert "Start by tomorrow 08:00 for an hour of favourable weather." in text(
        LATE, **given
    )
    midnight = {"members": {"daylight": []}, "h12": RAIN}
    assert line(NOW, **midnight).endswith(" · Start by tomorrow 00:00")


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
            "Strong gusts · Improves tomorrow 06:00",
        ),
        ({"h0": RAIN}, "Rain this hour · Improves from 14:00"),
        ({"h1": RAIN}, "Rain at 14:00 · Improves from 15:00"),
        (spell(0, 9, RAIN), "Rain this hour · Improves tomorrow 06:00"),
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
        ({"every": {"visibility": 996}}, "Poor visibility · 996 m"),
        ({"every": {"visibility": 7}}, "Poor visibility · 7 m"),
        ({"h0": {"windSpeed": None}}, "Wind data missing · Good from 14:00"),
        ({"h0": NO_RAIN_DATA}, "Rain data missing · Good from 14:00"),
        ({"hours": 1}, "Partial forecast"),
    ],
)
def test_reason_value_and_time(given: dict[str, Any], expected: str) -> None:
    assert line(**given) == expected


def test_recent_rain_says_nothing_about_the_road() -> None:
    wet = {**DRY_BEFORE, START - HOUR: True}
    assert line(earlier=wet) == "Recent rain · Better at 16:00"
    assert text(earlier=wet).startswith(
        "Less favourable weather for riding now: precipitation forecast for "
        "the hours before."
    )


def test_ice_is_only_ever_possible() -> None:
    given: dict[str, Any] = {
        "earlier": {**DRY_BEFORE, START - HOUR: True},
        "every": {"temperature": 1, "feelsLike": -3},
    }
    # Three hours later the rain counts no more: still near freezing.
    assert line(**given) == "Ice possible · 1 °C · Improves from 16:00"
    assert text(**given).startswith(
        "Unfavourable weather for riding now: ice is possible: air at 1 °C "
        "with precipitation forecast now or in the three hours before."
    )


def test_rain_code_without_rain_is_named() -> None:
    assert line(h0={"icon": "65"}).startswith("Rain uncertain")
    assert "the weather type is rain, but hardly any is forecast" in text(
        h0={"icon": "65"}
    )


def test_nothing_is_said_of_safety_or_the_road() -> None:
    for said in MOTORCYCLE_PHRASES["en"].values():
        for word in ("safe", "road", "surface", "icy", "warning", "rideable"):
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


def test_gravest_reason_first_whichever_hour_it_is_in() -> None:
    storm = {"icon": "95", "windGusts": 20, **RAIN}
    assert line(every=storm) == "Thunder this hour"
    assert line(h0={"windGusts": 20}, h1={"icon": "95"}) == (
        "Thunder at 14:00 · Good from 15:00"
    )
    # What is less favourable is not what makes it unfavourable.
    assert line(h0=COLD, h1={"windGusts": 20}) == (
        "Strong gusts at 14:00 · Good from 15:00"
    )
    # Of one kind the worst value, which the first hour need not have.
    assert line(every={"windGusts": 18}, h1={"windGusts": 25}) == (
        "Strong gusts · 25 m/s"
    )
    # Among drawbacks what can take the grip comes before the cold.
    assert line(every={"temperature": 2, "visibility": 800}) == ("Near freezing · 2 °C")


def test_unfavourable_now_and_only_less_so_later_is_no_promise() -> None:
    icy_later = {
        **spell(0, 3, {"windGusts": 19}),
        **spell(3, 48, {"temperature": 1, "feelsLike": -2}),
    }
    assert line(**icy_later) == "Strong gusts · Improves from 16:00"
    # Unknown now: there is nothing to improve on, and nothing good to name.
    unknown = {**spell(1, 48, COLD), "h0": {"windSpeed": None}}
    assert line(**unknown) == "Wind data missing"


KMH = Units(wind_speed="km/h")


@pytest.mark.parametrize(
    ("values", "metric", "imperial"),
    [
        # Gusts, at 14 m/s (50.4 km/h, 31.3 mph) and 17 m/s (61.2, 38.0).
        ({"windGusts": 13.96}, "Gusts 50 km/h", "Gusts 31 mph"),
        ({"windGusts": 14}, "gusts · 50.4 km/h", "gusts · 31.32 mph"),
        ({"windGusts": 16.95}, "gusts · 61 km/h", "gusts · 38 mph"),
        ({"windGusts": 17}, "gusts · 61.2 km/h", "gusts · 38.03 mph"),
        # Air, below 8 °C (46.4 °F) and at 3 °C (37.4 °F).
        ({"temperature": 7.9}, "Cold · 7.9 °C", "Cold · 46 °F"),
        ({"temperature": 3.1}, "Cold · 3.1 °C", "Cold · 38 °F"),
        ({"temperature": 3}, "freezing · 3 °C", "freezing · 37 °F"),
        ({"feelsLike": 30.1}, "Hot · 30.1 °C", "Hot · 86.2 °F"),
        ({"feelsLike": -27.9, "temperature": 9}, "Gusts 22", "Gusts 13"),
        ({"feelsLike": -28, "temperature": 9}, "cold · -28 °C", "cold · -18.4 °F"),
        # Precipitation, at 2 mm (0.079 in) and a chance of 30 %.
        ({"precipitationAmount": 1.97}, "hour · 1.97 mm", "hour · 0.078 in"),
        ({"precipitationAmount": 2}, "hour · 2 mm", "hour · 0.08 in"),
        # Visibility, below 1000 m (3281 ft) and 100 m (328 ft).
        ({"visibility": 996}, "visibility · 996 m", "visibility · 3270 ft"),
        ({"visibility": 104}, "visibility · 100 m", "visibility · 340 ft"),
        ({"visibility": 99}, "visibility · 99 m", "visibility · 320 ft"),
    ],
)
def test_no_value_is_shown_on_the_other_side_of_a_limit(
    values: dict[str, Any], metric: str, imperial: str
) -> None:
    dark = {"every": values, "hours": 2}
    assert metric.lower() in line(**dark, units=KMH).lower()
    assert imperial.lower() in line(**dark, units=US).lower()


def test_small_amounts_are_not_none() -> None:
    trace = {"precipitationProbability": None, "precipitationAmount": 0.1}
    assert line(every=trace, units=US) == "Rain this hour · <0.01 in"


def test_least_amount_that_counts_is_named_with_the_chance() -> None:
    likely = {"precipitationProbability": 80}
    counts = {"every": {**likely, "precipitationAmount": 0.1}}
    assert line(**counts) == "Rain this hour · 0.1 mm"
    assert "80% chance of precipitation, up to 0.1 mm per hour." in text(**counts)

    less = {"every": {**likely, "precipitationAmount": 0.09}}
    assert line(**less) == "Rain risk this hour · 80%"
    assert "80% chance of precipitation." in text(**less)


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
        ride(), now=NOW, phrases={"brief_start_by": "Vertrek voor {time}"}
    ) == ("Dry · Gusts 6 m/s · Vertrek voor 16:00")


def test_greek_line_keeps_the_gusts_after_what_matters_more() -> None:
    """A narrow tile cuts off the end, which is then the gusts alone."""

    def greek(units: Units | None = None, **given: Any) -> str:
        return summarize_motorcycle(
            ride(**given), now=NOW, phrases=MOTORCYCLE_PHRASES["el"], units=units
        )

    start = "Χωρίς βροχή · Εκκίνηση το αργότερο: 16:00"
    assert greek() == f"{start} · Ριπές 6 m/s"
    assert greek(units=KMH) == f"{start} · Ριπές 22 km/h"
    assert greek(units=US) == f"{start} · Ριπές 13 mph"
    # What is not known comes before both.
    assert greek(every={"visibility": None}, units=KMH) == (
        "Χωρίς βροχή · Άγνωστη ορατότητα · Εκκίνηση το αργότερο: 16:00 · Ριπές 22 km/h"
    )
    # And gusts that are not known are not left out.
    assert greek(every={"windSpeed": 3, "windGusts": None}) == (
        "Άνεμος 3 m/s, άγνωστες ριπές · Εκκίνηση το αργότερο: 16:00"
    )
    assert greek(every={"windGusts": 19}) == "Δυνατές ριπές · 19 m/s"


@pytest.mark.parametrize("without", ["visibility", "icon"])
def test_english_line_names_the_gusts_only_where_all_is_known(without: str) -> None:
    assert "Gusts" in line()
    assert "Gusts" not in line(every={without: None})
