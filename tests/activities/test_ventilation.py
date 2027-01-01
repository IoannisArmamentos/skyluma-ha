"""The outdoor air for ventilating: rules, times, missing data, clocks and words."""

from datetime import UTC, datetime, timedelta
import re
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from custom_components.skyluma.activities import (
    Level,
    Units,
    VentilationPlan,
    explain_ventilation,
    plan_ventilation,
    read_forecast,
    summarize,
    summarize_ventilation,
    ventilation_on,
)
from custom_components.skyluma.context import (
    OutdoorData,
    Quantity,
    SensorReading,
    build_snapshot,
)
from custom_components.skyluma.decision import (
    VentilationThresholds,
    Verdict,
    evaluate_ventilation,
)
from custom_components.skyluma.models import EnvironmentData, WeatherData

from .data import BRUSSELS, HOUR, NOW, START, answer, entry, stamp

DEFAULTS = VentilationThresholds()
KOLKATA = ZoneInfo("Asia/Kolkata")


def data(
    now: datetime = NOW,
    *,
    start: datetime = START,
    hours: int = 48,
    skip: tuple[int, ...] = (),
    no_air: tuple[int, ...] = (),
    every: dict[str, Any] | None = None,
    zone: str | None = "Europe/Brussels",
    offset: int | None = None,
    weather_age: timedelta = timedelta(0),
    air_age: timedelta = timedelta(0),
    **changed: dict[str, Any],
) -> OutdoorData:
    """Return good air for ventilating; `h2={...}` changes the third hour."""
    values = [{**(every or {}), **changed.get(f"h{at}", {})} for at in range(hours)]
    air = ("pm25", "europeanAqiCategory", "usAqiCategory")
    environment = {
        "location": {"latitude": 50.88, "longitude": 4.7},
        "fetchedAt": stamp(now - air_age),
        "availability": {"airQuality": {"status": "available"}},
        "current": None,
        "hourly": [
            {
                "time": stamp(start + at * HOUR),
                "pm25": 5.0,
                "europeanAqiCategory": "good",
                "usAqiCategory": "good",
                **{key: value for key, value in values[at].items() if key in air},
            }
            for at in range(hours)
            if at not in no_air
        ],
    }
    weather = answer(
        [
            entry(
                at,
                start,
                **{key: value for key, value in values[at].items() if key not in air},
            )
            for at in range(hours)
            if at not in skip
        ],
        zone=zone,
        offset=offset,
    )
    return OutdoorData(
        weather=WeatherData.from_api(weather),
        weather_received_at=now - weather_age,
        environment=EnvironmentData.from_api(environment),
        environment_received_at=now - air_age,
    )


def reading(state: str, unit: str) -> SensorReading:
    return SensorReading(state=state, unit=unit, reported_at=NOW, changed_at=NOW)


def plan(
    now: datetime = NOW,
    *,
    thresholds: VentilationThresholds = DEFAULTS,
    local_zone: ZoneInfo = BRUSSELS,
    outdoor: OutdoorData | None = None,
    present: OutdoorData | None = None,
    **given: Any,
) -> VentilationPlan:
    outdoor = outdoor or data(now, **given)
    name = None if outdoor.weather is None else outdoor.weather.timezone
    forecast = read_forecast(
        now=now,
        outdoor=outdoor,
        zone=None if name is None else ZoneInfo(name),
        local_zone=local_zone,
    )
    return plan_ventilation(
        forecast,
        present=build_snapshot(now=now, indoor={}, outdoor=present or outdoor).outdoor,
        thresholds=thresholds,
    )


def line(now: datetime = NOW, *, units: Units | None = None, **given: Any) -> str:
    return summarize_ventilation(plan(now, **given), now=now, units=units)


def text(now: datetime = NOW, *, units: Units | None = None, **given: Any) -> str:
    return explain_ventilation(plan(now, **given), now=now, units=units)


def days(now: datetime = NOW, **given: Any) -> list[str | None]:
    """Return the lines about today and tomorrow."""
    ventilation = plan(now, **given)
    today = now.astimezone(ventilation.zone).date()
    return [
        ventilation_on(ventilation, day=today + timedelta(days=ahead), now=now)
        for ahead in (0, 1)
    ]


@pytest.mark.parametrize(
    ("values", "level", "reasons"),
    [
        ({}, Level.FAVOURABLE, []),
        # PM2.5 against the two limits of the user.
        ({"pm25": 15.0}, Level.FAVOURABLE, []),
        ({"pm25": 15.1}, Level.LESS_FAVOURABLE, ["pm25"]),
        ({"pm25": 24.9}, Level.LESS_FAVOURABLE, ["pm25"]),
        ({"pm25": 25.0}, Level.UNFAVOURABLE, ["pm25"]),
        # Cold is never worse than less favourable.
        ({"temperature": 12}, Level.FAVOURABLE, []),
        ({"temperature": 11.9}, Level.LESS_FAVOURABLE, ["cold_air"]),
        ({"temperature": -25}, Level.LESS_FAVOURABLE, ["cold_air"]),
        ({"temperature": 29.9}, Level.FAVOURABLE, []),
        ({"temperature": 30}, Level.LESS_FAVOURABLE, ["heat"]),
        ({"temperature": 35}, Level.UNFAVOURABLE, ["heat"]),
        # The indices hold ozone, nitrogen dioxide and PM10 as well.
        ({"europeanAqiCategory": "moderate"}, Level.FAVOURABLE, []),
        ({"europeanAqiCategory": "poor"}, Level.LESS_FAVOURABLE, ["air_quality"]),
        ({"europeanAqiCategory": "very-poor"}, Level.UNFAVOURABLE, ["air_quality"]),
        ({"usAqiCategory": "unhealthy"}, Level.LESS_FAVOURABLE, ["air_quality"]),
        ({"usAqiCategory": "hazardous"}, Level.UNFAVOURABLE, ["air_quality"]),
        ({"windGusts": 13.9}, Level.FAVOURABLE, []),
        ({"windGusts": 14}, Level.LESS_FAVOURABLE, ["gusts"]),
        ({"windGusts": 17}, Level.UNFAVOURABLE, ["gusts"]),
        ({"windSpeed": 17, "windGusts": None}, Level.UNFAVOURABLE, ["wind"]),
        ({"precipitationAmount": 1.9}, Level.FAVOURABLE, []),
        ({"precipitationAmount": 9}, Level.LESS_FAVOURABLE, ["rain"]),
        ({"icon": "95"}, Level.UNFAVOURABLE, ["thunderstorm"]),
        ({"icon": "50d", "conditionId": 711}, Level.LESS_FAVOURABLE, ["smoke"]),
        ({"icon": "50d", "conditionId": 762}, Level.UNFAVOURABLE, ["ash"]),
        # Without PM2.5 or a temperature nothing is favourable, and a known
        # obstacle stays visible.
        ({"pm25": None}, Level.UNKNOWN, ["missing_pm25"]),
        ({"temperature": None}, Level.UNKNOWN, ["missing_temperature"]),
        ({"pm25": None, "icon": "95"}, Level.UNFAVOURABLE, ["thunderstorm"]),
    ],
)
@pytest.mark.parametrize("at", ["h0", "h3"])
def test_rules(
    at: str, values: dict[str, Any], level: Level, reasons: list[str]
) -> None:
    """The present hour, judged by the snapshot, and a later one follow one rule."""
    found = plan(**{at: values}).plan
    assert found is not None
    hour = found.hours[int(at[1:])]
    assert hour.level is level
    assert [one for one in hour.reasons if one in reasons] == reasons
    if at == "h0":
        assert found.start.level is level


def test_the_limits_are_those_of_the_user() -> None:
    own = VentilationThresholds(
        outdoor_pm25_clean=5,
        outdoor_pm25_polluted=10,
        outdoor_temperature_min=8,
        outdoor_temperature_adjustment=2,
    )
    for values, level in (
        ({"pm25": 5, "temperature": 10}, Level.FAVOURABLE),
        ({"pm25": 6, "temperature": 10}, Level.LESS_FAVOURABLE),
        ({"pm25": 10, "temperature": 10}, Level.UNFAVOURABLE),
        # What feedback added counts as well.
        ({"pm25": 5, "temperature": 9.9}, Level.LESS_FAVOURABLE),
    ):
        found = plan(thresholds=own, h0=values, h3=values).plan
        assert found is not None
        assert [found.hours[at].level for at in (0, 3)] == [level, level]


@pytest.mark.parametrize("pm25", [5.0, 15.0, 15.1, 25.0, None])
@pytest.mark.parametrize("temperature", [-5, 11.9, 12, 29.9, 30, 35, None])
@pytest.mark.parametrize("room", [None, 15.0, 25.0])
def test_favourable_never_contradicts_the_recommendation(
    pm25: float | None, temperature: float | None, room: float | None
) -> None:
    """With high indoor PM2.5 a favourable hour always gives the advice to ventilate."""
    outdoor = data(h0={"pm25": pm25, "temperature": temperature})
    indoor = {Quantity.PM25: reading("80", "μg/m³")}
    if room is not None:
        indoor[Quantity.TEMPERATURE] = reading(str(room), "°C")
    decision = evaluate_ventilation(
        build_snapshot(now=NOW, indoor=indoor, outdoor=outdoor)
    )
    found = plan(outdoor=outdoor).plan
    assert found is not None
    if found.start.level is Level.FAVOURABLE:
        assert decision.verdict is Verdict.VENTILATE
    if decision.verdict in (Verdict.DO_NOT_VENTILATE, Verdict.INSUFFICIENT_DATA):
        assert found.start.level is not Level.FAVOURABLE


def test_only_the_present_hour_gives_the_state() -> None:
    """A window can be closed again, so what comes next does not matter now."""
    late = START + timedelta(minutes=55)
    assert line(late, h1={"icon": "95"}) == "Good outdoor air · Until 14:00"
    assert line(late, h0={"icon": "95"}) == "Thunder this hour · Good from 14:00"


@pytest.mark.parametrize(
    ("moment", "present_hour"),
    [
        (START + HOUR - timedelta(microseconds=1), START),
        (START + HOUR, START + HOUR),
        (START + HOUR + timedelta(microseconds=1), START + HOUR),
    ],
)
def test_an_hour_is_the_present_one_from_its_very_start(
    moment: datetime, present_hour: datetime
) -> None:
    """It is mild now, though every hour is forecast to be cold."""
    cold = {"temperature": 5.0}
    found = plan(moment, every=cold, present=data(moment)).plan
    assert found is not None
    assert found.start.current is not None
    assert found.start.current.time == present_hour
    assert found.start.level is Level.FAVOURABLE
    # The next hour is judged by its own forecast.
    assert found.start.suitable_until == present_hour + HOUR


def test_favourable_times_are_ranked_as_for_the_activities() -> None:
    cold = {"temperature": 5}
    changed = {f"h{at}": cold for at in (*range(3, 17), *range(21, 48))}
    found = summarize(plan(**changed))
    # Hour 0 is 13:00. Longer comes first, the earliest is named beside it.
    assert (found["best_start"], found["best_end"]) == (
        START + 17 * HOUR,
        START + 21 * HOUR,
    )
    assert (found["next_start"], found["next_end"]) == (START, START + 3 * HOUR)
    assert found["best_level"] == found["next_level"] == "favourable"
    assert found["suitable_until"] == START + 3 * HOUR


def test_a_cold_time_is_never_named_as_a_good_one() -> None:
    found = summarize(plan(every={"temperature": 5}))
    assert found["level"] == "less_favourable"
    for key in ("best_start", "best_level", "next_start", "next_level"):
        assert found[key] is None
    assert found["suitable_until"] is None
    said = " ".join([line(every={"temperature": 5}), text(every={"temperature": 5})])
    assert "Good" not in said
    assert "Best" not in said
    assert "ventilate now" not in said.lower()


def test_cold_is_explained_with_both_temperatures() -> None:
    cold = {"temperature": 8}
    assert line(every=cold) == "8 °C, below 12 °C minimum"
    assert "8 °C outside, below your minimum of 12 °C." in text(every=cold)
    learned = VentilationThresholds(outdoor_temperature_adjustment=2)
    assert (
        "8 °C outside, below your minimum of 14 °C, raised from 12 °C by your feedback."
    ) in text(every=cold, thresholds=learned)
    assert line(every=cold, thresholds=learned) == "8 °C, below 14 °C minimum"
    fahrenheit = Units(temperature="°F")
    assert line(every=cold, units=fahrenheit) == "46 °F, below 54 °F minimum"
    # Never "12 °C, below 12 °C".
    assert line(every={"temperature": 11.96}) == "11.96 °C, below 12 °C minimum"


def test_a_day_without_a_good_time_has_its_least_cold_two_hours() -> None:
    changed = {
        f"h{at}": {"temperature": degrees}
        for at, degrees in ((2, 8), (3, 9), (4, 9), (5, 7), (24, 10), (25, 10))
    }
    dash = "\N{EN DASH}"
    assert days(every={"temperature": 3}, **changed) == [
        f"Less favourable 16:00{dash}18:00 · 9 °C, below 12 °C minimum",
        f"Less favourable 13:00{dash}15:00 · 10 °C, below 12 °C minimum",
    ]


def test_fewer_drawbacks_come_before_milder_air() -> None:
    mild_but_dirty = {"temperature": 11, "pm25": 20.0}
    today, _ = days(every={"temperature": 4}, h2=mild_but_dirty, h3=mild_but_dirty)
    # Both hours under way are as cold as the rest, so the first ones do.
    assert today == "Less favourable until 15:00 · 4 °C, below 12 °C minimum"


def test_in_the_heat_the_coolest_hours_are_named() -> None:
    today, _ = days(
        every={"temperature": 34}, h6={"temperature": 31}, h7={"temperature": 30.5}
    )
    assert today == ("Less favourable 19:00\N{EN DASH}21:00 · Hot, 31 °C")


def test_a_single_hour_is_named_when_there_are_no_two() -> None:
    today, tomorrow = days(every={"pm25": 60.0}, h4={"pm25": 20.0})
    assert today == ("Less favourable 17:00\N{EN DASH}18:00 · Outdoor PM2.5 20 μg/m³")
    assert tomorrow is None


def test_no_time_at_all() -> None:
    polluted = {"pm25": 60.0}
    assert days(every=polluted) == [None, None]
    assert line(every=polluted) == "Outdoor PM2.5 60 μg/m³"
    assert "No favourable time between 06:00 and 22:00 in the forecast" in text(
        every=polluted
    )


def test_one_favourable_hour_is_enough_for_a_day() -> None:
    today, tomorrow = days(every={"temperature": 5}, h4={}, h30={"temperature": 13})
    # An empty change leaves the cold in place.
    assert today is not None
    assert today.startswith("Less favourable")
    assert tomorrow == "Favourable 19:00\N{EN DASH}20:00"


def test_two_times_of_a_day() -> None:
    today, _ = days(h2={"pm25": 30.0}, h3={"pm25": 30.0})
    assert today == "Favourable until 15:00, then 17:00\N{EN DASH}22:00"


@pytest.mark.parametrize(
    "given",
    [
        {"every": {"pm25": None}},
        {"air_age": timedelta(hours=2, seconds=1)},
        {"no_air": tuple(range(48))},
    ],
    ids=["no value", "too old", "no hours"],
)
def test_without_pm25_nothing_is_suggested(given: dict[str, Any]) -> None:
    found = plan(**given).plan
    assert found is not None
    assert found.start.level is Level.UNKNOWN
    assert found.start.reasons == ("missing_pm25",)
    assert days(**given) == [None, None]
    assert line(**given) == "Outdoor PM2.5 data missing"
    assert "does not have the data to rule one out" in text(**given)


def test_old_weather_is_no_forecast() -> None:
    for age, there in ((timedelta(hours=6), True), (timedelta(hours=6.01), False)):
        # The air quality is fresh all the while.
        found = plan(weather_age=age)
        assert (found.plan is not None) is there
    assert line(weather_age=timedelta(hours=7)) == "No current forecast"
    assert "No weather forecast is in use" in text(weather_age=timedelta(hours=7))
    assert days(weather_age=timedelta(hours=7)) == [None, None]
    assert summarize(plan(weather_age=timedelta(hours=7)))["reasons"] == ["no_forecast"]


def test_no_data_at_all() -> None:
    found = plan(outdoor=OutdoorData())
    assert found.plan is None
    assert found.next_change_at is None
    assert summarize(found)["level"] == "unknown"


@pytest.mark.parametrize("gap", ["skip", "no_air"])
def test_a_gap_is_never_bridged(gap: str) -> None:
    """A missing hour, of the weather or of the air, ends a time."""
    given: dict[str, Any] = {gap: (3,)}
    today, _ = days(**given)
    assert today == "Favourable until 16:00, then 17:00\N{EN DASH}22:00"
    assert summarize(plan(**given))["suitable_until"] == START + 3 * HOUR
    # Nor is it in a less favourable period.
    today, _ = days(
        every={"temperature": 5}, h2={"temperature": 9}, h4={"temperature": 9}, **given
    )
    assert today is not None
    assert "16:00" not in today or "until" in today


@pytest.mark.parametrize("gap", ["skip", "no_air"])
def test_a_gap_can_hide_a_good_time(gap: str) -> None:
    whole = text(every={"temperature": 5})
    assert "No favourable time between 06:00 and 22:00 in the forecast" in whole
    given: dict[str, Any] = {gap: (4,)}
    assert "does not have the data to rule one out" in text(
        every={"temperature": 5}, **given
    )


def test_a_forecast_that_begins_later() -> None:
    found = plan(skip=(0, 1)).plan
    assert found is not None
    assert found.start.level is Level.UNKNOWN
    assert found.start.reasons == ("forecast_incomplete",)
    assert line(skip=(0, 1)) == "Partial forecast · Good from 15:00"


COLD: dict[str, Any] = {"temperature": 5.0}
RULED_OUT = "No favourable time between 06:00 and 22:00 in the forecast"
NOT_RULED_OUT = "does not have the data to rule one out"


@pytest.mark.parametrize(
    ("gap", "hours"),
    [
        *((gap, hours) for gap in ("skip", "no_air") for hours in ((0,), (0, 1), (1,))),
        # Without its weather the last hour is no gap: the forecast ends there.
        ("no_air", (47,)),
    ],
)
def test_no_time_is_ruled_out_where_data_is_missing(
    gap: str, hours: tuple[int, ...]
) -> None:
    """Also when it is missing before the first hour there is, or at the end."""
    given: dict[str, Any] = {gap: hours}
    said = text(every=COLD, **given)
    assert NOT_RULED_OUT in said
    assert RULED_OUT not in said


def test_hours_of_the_night_that_are_missing_hide_nothing() -> None:
    # From 02:00 to 04:00.
    said = text(every=COLD, skip=(13, 14))
    assert RULED_OUT in said
    assert NOT_RULED_OUT not in said


def test_a_missing_present_hour_is_said_in_words() -> None:
    said = text(every=COLD, skip=(0, 1))
    assert said.startswith(
        "Not enough data to judge the outdoor conditions this hour: the forecast "
        "does not cover it."
    )
    assert "1 hours" not in said


@pytest.mark.parametrize("minutes", [1, 20, 59])
@pytest.mark.parametrize("gap", [None, 4])
def test_the_rest_of_a_favourable_hour_is_not_denied(
    minutes: int, gap: int | None
) -> None:
    """Too short to be suggested, but favourable until it ends."""
    now = START + timedelta(minutes=minutes)
    given: dict[str, Any] = {
        "every": COLD,
        "h0": {"temperature": 18.0},
        "skip": () if gap is None else (gap,),
    }
    assert line(now, **given) == "Good outdoor air · Until 14:00"
    said = text(now, **given)
    assert said.startswith("Outdoor conditions are favourable for ventilating this")
    assert "No favourable time" not in said
    assert "No later favourable time between 06:00 and 22:00" in said
    assert (NOT_RULED_OUT in said) is (gap is not None)
    # Nor is a colder time offered for a day that is favourable right now.
    today, tomorrow = days(now, **given)
    assert today is None
    assert tomorrow is not None
    assert tomorrow.startswith("Less favourable")
    found = summarize(plan(now, **given))
    assert found["best_start"] is found["next_start"] is None
    assert found["suitable_until"] == START + HOUR


def test_a_whole_favourable_hour_is_suggested() -> None:
    given: dict[str, Any] = {"every": COLD, "h0": {"temperature": 18.0}}
    assert days(START, **given)[0] == "Favourable until 14:00"
    assert "Best outdoor conditions" in text(START, **given)


def test_optional_checks_that_were_not_made_are_named() -> None:
    missing = {
        "europeanAqiCategory": None,
        "usAqiCategory": None,
        "windGusts": None,
        "precipitationAmount": None,
        "icon": None,
    }
    assert summarize(plan(every=missing))["not_checked"] == [
        "air_quality",
        "condition",
        "gusts",
        "precipitation",
    ]
    said = text(every=missing)
    assert "as far as they could be checked" in said
    assert (
        "Not checked: air quality, the weather type, gusts and precipitation." in said
    )
    assert line(every=missing) == (
        "Good outdoor air, 4 unchecked · Throughout the forecast"
    )
    one = {"windGusts": None}
    assert line(every=one).startswith("Good outdoor air, gusts unchecked")
    assert str(days(every=one)[0]).endswith("Gusts unchecked")


def test_the_night_is_rated_and_not_suggested() -> None:
    night = START + timedelta(hours=11, minutes=10)
    found = plan(night).plan
    assert found is not None
    assert found.start.level is Level.FAVOURABLE
    assert days(night) == [
        "Favourable 06:00\N{EN DASH}22:00",
        "Favourable 06:00\N{EN DASH}13:00",
    ]


@pytest.mark.parametrize(
    ("zone", "start", "expected"),
    [
        # Hours of UTC begin at half past in India.
        (
            "Asia/Kolkata",
            datetime(2026, 11, 15, 2, tzinfo=UTC),
            ["Favourable until 21:30", "Favourable 06:30\N{EN DASH}21:30"],
        ),
        # In summer on the other side of the date line.
        (
            "Pacific/Auckland",
            datetime(2026, 11, 15, 12, tzinfo=UTC),
            [
                "Favourable 06:00\N{EN DASH}22:00",
                "Favourable 06:00\N{EN DASH}22:00",
            ],
        ),
        (
            "America/Los_Angeles",
            datetime(2026, 11, 15, 20, tzinfo=UTC),
            ["Favourable until 22:00", "Favourable 06:00\N{EN DASH}22:00"],
        ),
    ],
)
def test_the_hours_are_those_of_the_location(
    zone: str, start: datetime, expected: list[str]
) -> None:
    """Whatever the zone of Home Assistant is."""
    now = start + timedelta(minutes=10)
    assert days(now, start=start, zone=zone, local_zone=BRUSSELS) == expected


def test_without_a_named_zone_the_offset_counts_then_home_assistants() -> None:
    now = START + timedelta(minutes=10)
    assert days(zone=None, offset=-8 * 3600)[0] == "Favourable 06:00\N{EN DASH}22:00"
    assert plan(now, zone=None, offset=None, local_zone=KOLKATA).zone is KOLKATA


@pytest.mark.parametrize(
    ("zone", "first", "last"),
    [
        ("Asia/Kolkata", "06:30", "21:30"),
        ("Asia/Kathmandu", "06:45", "21:45"),
        ("Australia/Adelaide", "06:30", "21:30"),
        ("America/St_Johns", "06:30", "21:30"),
        ("Asia/Dubai", "06:00", "22:00"),
    ],
)
def test_an_hour_must_lie_wholly_within_the_day(
    zone: str, first: str, last: str
) -> None:
    """Also where hours of the forecast begin at half past or a quarter to."""
    found = plan(zone=zone)
    assert found.plan is not None
    local = ZoneInfo(zone)
    windows = found.plan.windows
    assert windows
    for window in windows:
        start, end = window.start.astimezone(local), window.end.astimezone(local)
        assert start.date() == end.date()
        assert f"{end:%H:%M}" <= last <= "22:00"
        assert window.end - max(window.start, NOW) >= HOUR
        assert window.start <= NOW or f"{start:%H:%M}" >= first >= "06:00"
    assert days(zone=zone)[1] == f"Favourable {first}\N{EN DASH}{last}"
    # The least bad time of a cold day keeps to the same hours. The mildest
    # ones are just before the night.
    mild = {
        f"h{at}": {"temperature": 11.0}
        for at in range(48)
        if (START + at * HOUR).astimezone(local).hour in (21, 22, 23)
    }
    for said in filter(None, days(zone=zone, every={"temperature": 5.0}, **mild)):
        assert said.startswith("Less favourable")
        assert max(re.findall(r"\d\d:\d\d", said)) <= last


def test_the_last_hours_of_the_day_give_no_time_after_ten() -> None:
    """At 21:40 in Kolkata the hour from 21:30 is rated, and not suggested."""
    now = datetime(2026, 11, 15, 16, 10, tzinfo=UTC)
    given: dict[str, Any] = {"start": now.replace(minute=0), "zone": "Asia/Kolkata"}
    found = plan(now, **given).plan
    assert found is not None
    assert found.start.level is Level.FAVOURABLE
    assert days(now, **given)[0] is None


@pytest.mark.parametrize(
    ("start", "until", "morning"),
    [
        # The clocks go back in the night to 25 October 2026.
        (datetime(2026, 10, 24, 12, tzinfo=UTC), "02:00 CET", 17),
        # And forward in the night to 28 March 2027.
        (datetime(2027, 3, 27, 13, tzinfo=UTC), "04:00", 15),
    ],
    ids=["back", "forward"],
)
def test_a_change_of_the_clocks(start: datetime, until: str, morning: int) -> None:
    """Times are hours of the clock, and lengths are hours that pass."""
    now = start + timedelta(minutes=10)
    dash = "\N{EN DASH}"
    assert days(now, start=start) == [
        "Favourable until 22:00",
        f"Favourable 06:00{dash}22:00",
    ]
    found = summarize(plan(now, start=start))
    assert found["best_end"] - found["best_start"] == 16 * HOUR
    assert found["best_start"] == start + morning * HOUR
    # The hour after the change is polluted: named by the clock on the wall.
    assert line(now, start=start, h13={"pm25": 90.0}) == (
        f"Good outdoor air · Until tomorrow {until}"
    )


def test_the_plan_is_due_again_when_the_air_quality_is_too_old() -> None:
    late = START + timedelta(minutes=30)
    found = plan(late, air_age=timedelta(minutes=110))
    assert found.next_change_at == late + timedelta(minutes=10)
    assert found.uses_air_quality
    assert plan().next_change_at == START + HOUR


def test_it_says_what_it_is_about() -> None:
    for given in ({}, {"every": {"pm25": 60.0}}, {"every": {"pm25": None}}):
        assert text(**given).endswith(
            "This is about the outdoor air only, not about whether your rooms need "
            "ventilating."
        )
