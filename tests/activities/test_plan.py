"""Suggested times, starting now, and the hours of the day they are counted in."""

from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from custom_components.skyluma.activities import (
    HourVerdict,
    Level,
    Plan,
    summarize,
)
from custom_components.skyluma.activities.activity import NO_FORECAST
from custom_components.skyluma.activities.plan import Finding, plan_windows

from .data import BRUSSELS, HOUR, NOW, START, answer, entry, planned, stamp, sun

MINUTE = timedelta(minutes=1)
_LEVELS = {
    "F": Level.FAVOURABLE,
    "L": Level.LESS_FAVOURABLE,
    "U": Level.UNFAVOURABLE,
    "?": Level.UNKNOWN,
    # A favourable hour of the night.
    "N": Level.FAVOURABLE,
}
_FINDINGS = {
    "L": (Finding(kind="wind", level=Level.LESS_FAVOURABLE, value=9.5),),
    "U": (Finding(kind="wind", level=Level.UNFAVOURABLE, value=14.0),),
}


def rated(levels: str) -> list[HourVerdict]:
    """Return one rated hour per letter, from START on. A blank is a missing hour."""
    return [
        HourVerdict(
            time=START + index * HOUR,
            level=_LEVELS[letter],
            findings=_FINDINGS.get(letter, ()),
            unchecked=(),
            missing=("wind",) if letter == "?" else (),
            night=letter == "N",
            dry=True,
        )
        for index, letter in enumerate(levels)
        if letter != " "
    ]


def spans(plan: Plan, now: datetime = START) -> list[str]:
    return [
        f"{window.level} {(max(window.start, now) - START) / HOUR:g}"
        f"-{(window.end - START) / HOUR:g}"
        for window in plan.windows
    ]


def windows(levels: str, hours: float = 2, now: datetime = START) -> Plan:
    """Plan the hours that are not over at `now`."""
    return plan_windows(
        [hour for hour in rated(levels) if hour.time + HOUR > now],
        now=now,
        minimum=timedelta(hours=hours),
    )


# --- The cases of the SkyLuma web application's own tests -----------------------


def test_favourable_and_less_favourable_hours_make_one_window_rated_by_its_worst() -> (
    None
):
    plan = windows("FLFLFLFL")
    assert spans(plan) == ["less_favourable 0-8"]
    assert plan.best is not None
    assert [(finding.kind, finding.level) for finding in plan.best.findings] == [
        ("wind", Level.LESS_FAVOURABLE)
    ]


def test_favourable_stretch_inside_a_longer_window_is_offered_when_long_enough() -> (
    None
):
    plan = windows("FFFFLLFFF")
    assert spans(plan) == ["favourable 0-4", "less_favourable 0-9", "favourable 6-9"]
    assert plan.best == plan.windows[0]
    # With four hours as the minimum only the whole window is long enough.
    assert spans(windows("FFFFLLFFF", 4)) == ["favourable 0-4", "less_favourable 0-9"]


def test_unknown_or_unfavourable_hour_ends_a_window() -> None:
    assert spans(windows("FFF?FFFFF")) == ["favourable 0-3", "favourable 4-9"]
    assert spans(windows("FLFFUFFFF")) == [
        "less_favourable 0-4",
        "favourable 2-4",
        "favourable 5-9",
    ]


def test_missing_hour_and_hour_of_the_night_end_a_window() -> None:
    assert spans(windows("FFF FFF")) == ["favourable 0-3", "favourable 4-7"]
    assert spans(windows("FFFNNFFF")) == ["favourable 0-3", "favourable 5-8"]


def test_no_time_that_has_passed_and_a_window_under_way_counts_from_now() -> None:
    now = START + 10 * MINUTE
    plan = windows("FFFF", 1, now)
    assert plan.windows[0].start == START
    assert spans(plan, now) == [f"favourable {1 / 6:g}-4"]
    # Twenty minutes are left of it: shorter than the hour asked for.
    assert spans(windows("FFFFUUUU", 1, START + 3 * HOUR + 40 * MINUTE)) == []
    # Exactly as long as asked for is long enough.
    on_the_hour = START + 3 * HOUR
    assert spans(windows("FFFFUUUU", 1, on_the_hour), on_the_hour) == ["favourable 3-4"]


def test_what_limits_the_coming_hours_is_named_when_nothing_fits() -> None:
    plan = windows("UUUULU")
    assert plan.windows == ()
    assert plan.best is None
    assert [(finding.kind, finding.level, finding.value) for finding in plan.limiting]
    assert plan.limiting[0] == _FINDINGS["U"][0]


def test_missing_needed_data_is_named() -> None:
    plan = windows("????")
    assert (plan.hours_considered, plan.unknown_hours) == (4, 4)
    assert plan.missing == ("wind",)


def test_three_best_are_kept_favourable_first_then_longer_then_earlier() -> None:
    plan = windows("FFUFFFULLLLLUFFUFFFF")
    # Five hours that are less favourable rank below two that are favourable.
    assert spans(plan) == ["favourable 0-2", "favourable 3-6", "favourable 16-20"]
    assert plan.best is not None
    assert (plan.best.start, plan.best.end) == (START + 16 * HOUR, START + 20 * HOUR)
    # Of two alike the earlier one is the best.
    alike = windows("FFUFF")
    assert alike.best == alike.windows[0]


# --- Starting now ----------------------------------------------------------------

# Light until 23:00 UTC on the first day, and from 06:00 UTC on the second.
LIGHT = [
    sun(date(2026, 11, 15), "00:00", "23:00"),
    sun(date(2026, 11, 16), "06:00", "23:00"),
]
RAIN = {"precipitationProbability": 60, "precipitationAmount": 0.4}


def forecast(hours: int = 30, **changed: dict[str, Any]) -> dict[str, Any]:
    """Return hours in which every rule passes, but for the `changed` ones."""
    return answer(
        [entry(index, **changed.get(f"h{index}", {})) for index in range(hours)],
        daylight=LIGHT,
    )


def test_favourable_hour_before_rain_is_no_time_to_start() -> None:
    laundry = planned(forecast(h2=RAIN))
    assert laundry.plan is not None
    start = laundry.plan.start
    assert start.level is Level.UNFAVOURABLE
    assert start.reasons == ("rain",)
    assert start.current is not None
    assert start.current.level is Level.FAVOURABLE
    assert start.suitable_until == START + 2 * HOUR
    summary = summarize(laundry)
    assert (summary["level"], summary["current_conditions"]) == (
        "unfavourable",
        "favourable",
    )
    assert (summary["reasons"], summary["current_reasons"]) == (["rain"], [])
    # The time after the rain is suggested instead.
    assert (summary["next_start"], summary["next_end"]) == (
        START + 3 * HOUR,
        START + 9 * HOUR,
    )


@pytest.mark.parametrize(
    ("now", "level"),
    [
        # On the hour four hours are needed, and four there are.
        (START, Level.FAVOURABLE),
        (START + timedelta(seconds=1), Level.UNFAVOURABLE),
        (START + 59 * MINUTE, Level.UNFAVOURABLE),
    ],
)
def test_every_hour_drying_takes_counts_from_the_present_moment(
    now: datetime, level: Level
) -> None:
    laundry = planned(forecast(h4=RAIN), now)
    assert laundry.plan is not None
    assert laundry.plan.start.level is level
    assert laundry.plan.start.suitable_until == START + 4 * HOUR


def test_starting_now_is_as_good_as_the_worst_hour_it_takes() -> None:
    laundry = planned(forecast(h2={"humidity": 70}))
    assert laundry.plan is not None
    start = laundry.plan.start
    assert (start.level, start.reasons) == (Level.LESS_FAVOURABLE, ("humidity",))
    assert start.suitable_until == START + 9 * HOUR
    # Less favourable hours after those it takes do not count.
    later = planned(forecast(h6={"humidity": 70})).plan
    assert later is not None
    assert (later.start.level, later.start.reasons) == (Level.FAVOURABLE, ())


def test_hour_without_needed_data_leaves_starting_now_unknown() -> None:
    laundry = planned(forecast(h1={"humidity": None}))
    assert laundry.plan is not None
    start = laundry.plan.start
    assert (start.level, start.reasons) == (Level.UNKNOWN, ("missing_humidity",))
    assert summarize(laundry)["current_conditions"] == "favourable"
    # A known obstacle in another hour it takes stays visible.
    both = planned(forecast(h1={"humidity": None}, h3=RAIN)).plan
    assert both is not None
    assert (both.start.level, both.start.reasons) == (Level.UNFAVOURABLE, ("rain",))


def test_forecast_that_ends_too_soon_leaves_starting_now_unknown() -> None:
    laundry = planned(forecast(hours=3))
    assert laundry.plan is not None
    start = laundry.plan.start
    assert (start.level, start.reasons) == (Level.UNKNOWN, ("forecast_incomplete",))
    assert start.suitable_until == START + 3 * HOUR
    summary = summarize(laundry)
    assert summary["forecast_until"] == START + 3 * HOUR
    assert summary["best_start"] is None
    assert summary["current_conditions"] == "favourable"


def test_forecast_that_does_not_cover_the_present_says_nothing() -> None:
    laundry = planned(forecast(hours=3), START + 5 * HOUR)
    assert laundry.plan is not None
    assert laundry.plan.hours == ()
    summary = summarize(laundry)
    assert (summary["level"], summary["reasons"]) == (
        "unknown",
        ["forecast_incomplete"],
    )
    assert summary["current_conditions"] == "unknown"
    assert summary["current_reasons"] == ["forecast_incomplete"]
    assert summary["forecast_until"] is None
    assert laundry.next_change_at is not None


def test_evening_is_too_late_to_start() -> None:
    # 19:10 at the location: the fourth hour from now begins at 22:00.
    laundry = planned(forecast(), NOW + 6 * HOUR)
    assert laundry.plan is not None
    start = laundry.plan.start
    assert (start.level, start.reasons) == (
        Level.UNFAVOURABLE,
        ("outside_suggested_hours",),
    )
    assert start.current is not None
    assert start.current.level is Level.FAVOURABLE
    assert start.suitable_until == START + 9 * HOUR


def test_dusk_within_the_hours_it_takes_is_the_reason() -> None:
    weather = answer([entry(index) for index in range(12)])
    laundry = planned(weather)
    assert laundry.plan is not None
    # The sun sets at 16:45 there. The hour from 16:00 is light at its
    # middle and counts as light; the one from 17:00 is the first dark one.
    assert laundry.plan.start.reasons == ("dark",)
    assert laundry.plan.start.suitable_until == START + 4 * HOUR
    assert [hour.level for hour in laundry.plan.hours[:6]] == [
        *[Level.FAVOURABLE] * 4,
        *[Level.UNFAVOURABLE] * 2,
    ]


# --- No forecast, an old one, a short one -------------------------------------------


def test_no_forecast_and_an_old_one_say_nothing() -> None:
    for laundry in (
        planned(None),
        planned(forecast(), received=NOW - timedelta(hours=6, seconds=1)),
    ):
        assert laundry.plan is None
        assert laundry.next_change_at is None
        summary = summarize(laundry)
        assert (summary["level"], summary["reasons"]) == ("unknown", [NO_FORECAST])
        assert summary["current_conditions"] == "unknown"
        assert summary["best_start"] is None
    # Six hours old to the second, it is still used.
    kept = planned(forecast(), received=NOW - timedelta(hours=6))
    assert kept.plan is not None


def test_next_change_is_the_next_hour_or_the_end_of_the_forecasts_use() -> None:
    assert planned(forecast()).next_change_at == START + HOUR
    just_after = START + HOUR + timedelta(microseconds=1)
    assert planned(forecast(), just_after).next_change_at == START + 2 * HOUR
    old = planned(forecast(), received=NOW - timedelta(hours=5, minutes=30))
    assert old.next_change_at == NOW + 30 * MINUTE


def test_hours_given_twice_or_out_of_order_are_read_once_in_order() -> None:
    hours = [entry(index) for index in range(6)]
    weather = answer(
        [hours[3], hours[0], *hours, entry(0, humidity=99)], daylight=LIGHT
    )
    laundry = planned(weather)
    assert laundry.plan is not None
    assert [hour.time for hour in laundry.plan.hours] == [
        START + index * HOUR for index in range(6)
    ]
    assert laundry.plan.start.level is Level.FAVOURABLE


def test_gap_in_the_forecast_ends_a_window() -> None:
    weather = answer([entry(index) for index in range(9) if index != 4], daylight=LIGHT)
    laundry = planned(weather, START)
    assert laundry.plan is not None
    assert [(window.start, window.end) for window in laundry.plan.windows] == [
        (START, START + 4 * HOUR),
        (START + 5 * HOUR, START + 9 * HOUR),
    ]
    late = planned(weather, START + MINUTE).plan
    assert late is not None
    assert late.start.reasons == ("forecast_incomplete",)


def test_provider_without_solar_radiation() -> None:
    weather = forecast()
    weather["capabilities"] = {"supportsSolarRadiation": False}
    for hour in weather["hourly"]:
        hour["solarRadiation"] = None
    laundry = planned(weather)
    assert laundry.plan is not None
    assert laundry.plan.start.level is Level.FAVOURABLE
    assert summarize(laundry)["not_checked"] == ["solar_radiation"]


# --- Days, nights and time zones ------------------------------------------------------


def night_hours(laundry_hours: tuple[HourVerdict, ...]) -> list[datetime]:
    return [hour.time for hour in laundry_hours if hour.night]


def bright(first: date, days: int) -> list[dict[str, Any]]:
    """Return daylight that leaves no hour dark, so that only the clock counts."""
    return [
        sun(first + timedelta(days=ahead), "00:00", "23:59") for ahead in range(days)
    ]


def test_night_follows_the_clock_when_it_is_set_back() -> None:
    # Brussels, 25 October 2026: 03:00 becomes 02:00 at 01:00 UTC.
    start = datetime(2026, 10, 24, 3, tzinfo=UTC)
    weather = answer(
        [entry(index, start) for index in range(49)],
        daylight=bright(date(2026, 10, 24), 3),
        offset=7200,
    )
    laundry = planned(weather, start)
    assert laundry.plan is not None
    night = night_hours(laundry.plan.hours)
    # 06:00 is 04:00 UTC on the 24th and 05:00 UTC on the 25th.
    assert night[0] == datetime(2026, 10, 24, 3, tzinfo=UTC)
    assert datetime(2026, 10, 24, 4, tzinfo=UTC) not in night
    assert datetime(2026, 10, 25, 4, tzinfo=UTC) in night
    assert datetime(2026, 10, 25, 5, tzinfo=UTC) not in night
    # 22:00 is 20:00 UTC on the 24th and 21:00 UTC on the 25th.
    assert datetime(2026, 10, 24, 20, tzinfo=UTC) in night
    assert datetime(2026, 10, 25, 20, tzinfo=UTC) not in night
    assert datetime(2026, 10, 25, 21, tzinfo=UTC) in night
    # The night of the change has nine hours, not eight; both days have
    # their sixteen hours from 06:00 to 22:00.
    assert [(window.start, window.end) for window in laundry.plan.windows] == [
        (datetime(2026, 10, 24, 4, tzinfo=UTC), datetime(2026, 10, 24, 20, tzinfo=UTC)),
        (datetime(2026, 10, 25, 5, tzinfo=UTC), datetime(2026, 10, 25, 21, tzinfo=UTC)),
    ]
    assert laundry.zone == BRUSSELS


def test_night_follows_the_clock_when_it_is_set_forward() -> None:
    # Brussels, 28 March 2027: 02:00 becomes 03:00 at 01:00 UTC.
    start = datetime(2027, 3, 27, 4, tzinfo=UTC)
    weather = answer(
        [entry(index, start) for index in range(49)],
        daylight=bright(date(2027, 3, 27), 3),
    )
    laundry = planned(weather, start)
    assert laundry.plan is not None
    assert [(window.start, window.end) for window in laundry.plan.windows] == [
        (datetime(2027, 3, 27, 5, tzinfo=UTC), datetime(2027, 3, 27, 21, tzinfo=UTC)),
        (datetime(2027, 3, 28, 4, tzinfo=UTC), datetime(2027, 3, 28, 20, tzinfo=UTC)),
    ]


def test_window_runs_across_midnight_utc_where_that_is_midday() -> None:
    # Auckland, 21 December 2026 (UTC+13): 08:00 there is 19:00 UTC the day before.
    start = datetime(2026, 12, 20, 19, tzinfo=UTC)
    weather = answer(
        [entry(index, start) for index in range(20)],
        daylight=[
            {
                "date": "2026-12-21",
                "sunrise": "2026-12-20T17:00:00Z",
                "sunset": "2026-12-21T08:00:00Z",
                "polar": None,
            }
        ],
        zone="Pacific/Auckland",
        offset=46800,
    )
    laundry = planned(weather, start)
    assert laundry.plan is not None
    # Until the sun sets at 21:00 there.
    assert [(window.start, window.end) for window in laundry.plan.windows] == [
        (start, datetime(2026, 12, 21, 8, tzinfo=UTC))
    ]
    assert laundry.plan.start.level is Level.FAVOURABLE


def test_hours_on_the_half_hour_are_counted_in_their_zone() -> None:
    # Kolkata (UTC+5:30): the forecast hours begin at half past in UTC.
    start = datetime(2026, 6, 20, 0, 30, tzinfo=UTC)
    weather = answer(
        [entry(index, start) for index in range(24)],
        daylight=bright(date(2026, 6, 20), 2),
        zone="Asia/Kolkata",
        offset=19800,
    )
    now = start + 20 * MINUTE
    laundry = planned(weather, now)
    assert laundry.plan is not None
    # 06:00 to 22:00 there is 00:30 to 16:30 UTC.
    assert [(window.start, window.end) for window in laundry.plan.windows] == [
        (start, datetime(2026, 6, 20, 16, 30, tzinfo=UTC))
    ]
    assert laundry.plan.start.current is not None
    assert laundry.plan.start.current.time == start
    assert laundry.next_change_at == start + HOUR


@pytest.mark.parametrize(
    ("zone", "offset", "first_night"),
    [
        # The answer's offset from UTC stands in for a zone it does not name.
        (None, 7200, 20),
        # Without either the zone of the installation tells the night.
        (None, None, 17),
    ],
)
def test_without_a_named_zone(
    zone: str | None, offset: int | None, first_night: int
) -> None:
    weather = answer(
        [entry(index) for index in range(12)], daylight=[], zone=zone, offset=offset
    )
    local = ZoneInfo("Asia/Karachi")
    laundry = planned(weather, local_zone=local)
    assert laundry.plan is not None
    assert night_hours(laundry.plan.hours)[0] == START.replace(hour=first_night)
    # Whether it is dark is not known then, and said to be unchecked.
    assert "daylight" in laundry.plan.unchecked


def test_polar_day_and_polar_night() -> None:
    def polar(kind: str) -> list[dict[str, Any]]:
        return [
            {"date": day, "sunrise": None, "sunset": None, "polar": kind}
            for day in ("2026-11-15", "2026-11-16")
        ]

    day = planned(answer([entry(i) for i in range(30)], daylight=polar("midnight-sun")))
    assert day.plan is not None
    # Light all night, and still no time is suggested between 22:00 and 06:00.
    assert [(window.start, window.end) for window in day.plan.windows] == [
        (START, START + 9 * HOUR),
        (START + 17 * HOUR, START + 30 * HOUR),
    ]
    night = planned(
        answer([entry(i) for i in range(30)], daylight=polar("polar-night"))
    )
    assert night.plan is not None
    assert night.plan.windows == ()
    assert {hour.level for hour in night.plan.hours} == {Level.UNFAVOURABLE}
    assert night.plan.limiting[0].kind == "dark"


def test_stamp_round_trip() -> None:
    assert stamp(START) == "2026-11-15T12:00:00Z"


def test_earliest_time_is_kept_when_three_better_ones_displace_it() -> None:
    # A less favourable afternoon today; tomorrow and the day after hold
    # three favourable times, which take all three places.
    damp = {"humidity": 70}
    wet = {"precipitationAmount": 1.0}
    start = datetime(2026, 6, 20, 10, tzinfo=UTC)  # 12:00 in Brussels
    hours = []
    for index in range(49):
        local = (start + index * HOUR).astimezone(BRUSSELS)
        if local.date() == date(2026, 6, 20):
            changed = damp
        elif local.date() == date(2026, 6, 21) and local.hour == 13:
            changed = wet
        else:
            changed = {}
        hours.append(entry(index, start, **changed))
    weather = answer(hours, daylight=bright(date(2026, 6, 19), 5), offset=7200)
    laundry = planned(weather, start)
    assert laundry.plan is not None
    plan = laundry.plan
    assert [window.level for window in plan.windows] == [Level.FAVOURABLE] * 3
    assert all(
        window.start.astimezone(BRUSSELS).date() > date(2026, 6, 20)
        for window in plan.windows
    )
    assert plan.earliest is not None
    assert (plan.earliest.start, plan.earliest.end, plan.earliest.level) == (
        start,
        datetime(2026, 6, 20, 20, tzinfo=UTC),
        Level.LESS_FAVOURABLE,
    )
    summary = summarize(laundry)
    assert (summary["next_start"], summary["next_end"], summary["next_level"]) == (
        start,
        datetime(2026, 6, 20, 20, tzinfo=UTC),
        "less_favourable",
    )
    # The best one is still the application's.
    assert plan.best is not None
    assert summary["best_start"] == plan.best.start
    assert summary["best_level"] == "favourable"
    assert plan.start.level is Level.LESS_FAVOURABLE


def test_of_two_times_that_start_together_the_better_one_is_the_earliest() -> None:
    plan = windows("FFFFLLFFF")
    assert plan.earliest == plan.windows[0]
    assert plan.earliest is not None
    assert plan.earliest.level is Level.FAVOURABLE
    assert windows("UUUU").earliest is None


def test_exactly_on_the_hour_the_plan_is_due_again_at_once() -> None:
    # 14:00:00.000000 at the location: favourable until 18:00, rain after.
    laundry = planned(forecast(h4=RAIN), START)
    assert laundry.plan is not None
    assert laundry.plan.start.level is Level.FAVOURABLE
    # A moment later five hours count, the wet one among them: the plan
    # made on the hour says so by being due at once, not at 15:00.
    assert laundry.next_change_at == START
    after = planned(forecast(h4=RAIN), START + timedelta(microseconds=1))
    assert after.plan is not None
    assert after.plan.start.level is Level.UNFAVOURABLE
    assert after.plan.windows[0].start == START + 5 * HOUR
    assert after.next_change_at == START + HOUR


def test_at_the_last_moment_of_the_forecasts_use_the_plan_is_due_at_once() -> None:
    kept = planned(forecast(), received=NOW - timedelta(hours=6))
    assert kept.plan is not None
    assert kept.next_change_at == NOW


def test_exactly_four_hours_are_offered_only_at_their_very_start() -> None:
    weather = forecast(h4=RAIN)
    on_the_hour = planned(weather, START).plan
    assert on_the_hour is not None
    first = on_the_hour.windows[0]
    assert (first.start, first.end) == (START, START + 4 * HOUR)
    late = planned(weather, START + timedelta(seconds=1)).plan
    assert late is not None
    assert all(window.start > START for window in late.windows)
    assert late.start.level is Level.UNFAVOURABLE
