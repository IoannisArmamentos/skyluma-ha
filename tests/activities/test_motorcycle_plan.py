"""Starting a ride now, the suggested times, and what is due when."""

from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from custom_components.skyluma.activities import (
    Level,
    MotorcyclePlan,
    Plan,
    plan_laundry,
    plan_motorcycle,
    read_forecast,
    remember_precipitation,
    summarize,
)
from custom_components.skyluma.activities.activity import ForecastHours
from custom_components.skyluma.context import FreshnessPolicy, OutdoorData
from custom_components.skyluma.models import WeatherData

from .data import HOUR, NOW, START, answer, entry, sun
from .riding import COLD, DRY_BEFORE, LATE, RAIN, environment, line, ride, spell

MINUTE = timedelta(minutes=1)
STRONG = {"windGusts": 20}


def plan_of(motorcycle: MotorcyclePlan) -> Plan:
    assert motorcycle.plan is not None
    return motorcycle.plan


def level(now: datetime = NOW, **given: Any) -> Level:
    return plan_of(ride(now, **given)).start.level


def test_every_hour_the_ride_touches_counts() -> None:
    # 13:10: the hours from 13:00 and 14:00. Not the one from 15:00.
    assert len(plan_of(ride()).start.hours) == 2
    assert level(h1=RAIN) is Level.UNFAVOURABLE
    assert level(h2=RAIN) is Level.FAVOURABLE
    assert level(h0=COLD) is Level.LESS_FAVOURABLE
    assert level(h1=COLD) is Level.LESS_FAVOURABLE


def test_exactly_on_the_hour_one_hour_is_enough() -> None:
    assert level(START, h1=RAIN) is Level.FAVOURABLE
    # And it is looked at again at once: a moment later it is not.
    assert ride(START, h1=RAIN).next_change_at == START
    assert level(START + timedelta(microseconds=1), h1=RAIN) is Level.UNFAVOURABLE
    assert level(START + HOUR - timedelta(microseconds=1), h2=RAIN) is (
        Level.FAVOURABLE
    )


def test_known_obstacle_counts_before_missing_data() -> None:
    no_wind = {"windSpeed": None, "windGusts": None}
    assert level(h0=no_wind) is Level.UNKNOWN
    assert level(h0=no_wind, h1=RAIN) is Level.UNFAVOURABLE
    assert level(skip=(1,)) is Level.UNKNOWN
    assert plan_of(ride(skip=(1,))).start.reasons == ("forecast_incomplete",)
    assert level(skip=(1,), h0=STRONG) is Level.UNFAVOURABLE


def test_night_is_judged_by_its_weather_but_never_suggested() -> None:
    # 23:10 local time, dark.
    plan = plan_of(ride(LATE))
    assert plan.start.level is Level.LESS_FAVOURABLE
    assert plan.start.reasons == ("dark",)
    # No hour of the night is unfavourable, as the attribute says.
    assert plan.start.suitable_until == START + 48 * HOUR
    assert plan.earliest is not None
    assert plan.earliest.start == START + 17 * HOUR  # 06:00
    # The first favourable time is after sunrise.
    assert plan.earliest_favourable is not None
    assert plan.earliest_favourable.start == START + 19 * HOUR
    assert level(LATE, h11=STRONG) is Level.UNFAVOURABLE


def test_earliest_is_not_limited_to_the_three_best() -> None:
    plan = plan_of(
        ride(
            **spell(1, 5, RAIN),
            h0=COLD,
            h20=RAIN,
            h21=RAIN,
            h26=RAIN,
        )
    )
    assert len(plan.windows) == 3
    # The rest of this hour is too short; the first time follows the rain.
    assert plan.earliest is not None
    assert plan.earliest.start == START + 5 * HOUR
    assert plan.earliest not in plan.windows
    assert plan.earliest.level is Level.LESS_FAVOURABLE
    favourable = plan.earliest_favourable
    assert favourable is not None
    assert favourable.level is Level.FAVOURABLE
    assert plan.best is not None
    assert plan.best.level is Level.FAVOURABLE


def test_last_partial_hour_before_the_night_is_no_suggested_time() -> None:
    # 21:30 local: half an hour is left until 22:00.
    plan = plan_of(ride(START + 8 * HOUR + 30 * MINUTE))
    assert plan.earliest is not None
    assert plan.earliest.start == START + 17 * HOUR


def test_attributes() -> None:
    summary = summarize(ride(h1=RAIN))
    assert summary == {
        "level": "unfavourable",
        "reasons": ["rain"],
        "current_conditions": "favourable",
        "current_reasons": [],
        "suitable_until": START + HOUR,
        "minimum_hours": 1,
        "best_start": START + 19 * HOUR,
        "best_end": START + 28 * HOUR,
        "best_level": "favourable",
        "next_start": START + 2 * HOUR,
        "next_end": START + 9 * HOUR,
        "next_level": "less_favourable",
        "forecast_until": START + 48 * HOUR,
        "not_checked": [],
    }


def test_no_forecast_or_one_that_is_too_old() -> None:
    for received in (NOW - 6 * HOUR - MINUTE, NOW + HOUR):
        old = ride(received=received)
        assert old.plan is None
        assert old.next_change_at is None
        assert summarize(old)["reasons"] == ["no_forecast"]
        assert summarize(old)["minimum_hours"] == 1
    # At six hours sharp it is used, and due again.
    last = ride(received=NOW - 6 * HOUR)
    assert last.plan is not None
    assert last.next_change_at == NOW


def test_air_quality_is_used_for_two_hours_and_is_not_needed() -> None:
    fresh = ride(NOW, air_quality=environment(fetched=NOW - 110 * MINUTE))
    assert fresh.uses_air_quality
    assert plan_of(fresh).start.unchecked == ()
    # Ten minutes on the answer is too old, before the next hour begins.
    assert fresh.next_change_at == NOW + 10 * MINUTE
    old = ride(NOW, air_quality=environment(fetched=NOW - 121 * MINUTE))
    assert not old.uses_air_quality
    assert plan_of(old).start.unchecked == ("air_quality",)
    assert plan_of(old).start.level is Level.FAVOURABLE
    assert plan_of(ride(air_quality=None)).start.unchecked == ("air_quality",)
    # Its hours are matched by time.
    later = environment(h1={"usAqiCategory": "hazardous"})
    assert level(air_quality=later) is Level.UNFAVOURABLE
    assert level(START, air_quality=later) is Level.FAVOURABLE


@pytest.mark.parametrize(
    ("clocks", "before"),
    [
        # The night of 25 October 2026, when 02:00 to 03:00 comes twice, and
        # the one of 28 March 2027, when it does not come.
        (datetime.fromisoformat("2026-10-25T01:00:00+00:00"), 3),
        (datetime.fromisoformat("2027-03-28T01:00:00+00:00"), 3),
    ],
)
def test_change_of_the_clocks(clocks: datetime, before: int) -> None:
    start = clocks - before * HOUR
    weather = answer(
        [entry(index, start) for index in range(24)],
        daylight=[sun(clocks.date(), "05:30", "17:00")],
    )
    planned = ride_of(weather, start + 10 * MINUTE)
    plan = plan_of(planned)
    assert len(plan.hours) == 24
    assert plan.earliest is not None
    local = plan.earliest.start.astimezone(ZoneInfo("Europe/Brussels"))
    assert (local.hour, local.minute) == (6, 0)


def ride_of(weather: dict[str, Any], now: datetime) -> MotorcyclePlan:
    """Plan a ride from a whole weather answer."""
    data = WeatherData.from_api(weather)
    forecast = read_forecast(
        now=now,
        outdoor=OutdoorData(weather=data, weather_received_at=now),
        zone=None if data.timezone is None else ZoneInfo(data.timezone),
        local_zone=ZoneInfo("UTC"),
    )
    return plan_motorcycle(forecast)


@pytest.mark.parametrize(
    ("zone", "offset"), [("Asia/Kolkata", 19800), ("Asia/Kathmandu", 20700)]
)
def test_day_changes_at_the_locations_midnight(zone: str, offset: int) -> None:
    midnight = datetime(2026, 11, 16, tzinfo=ZoneInfo(zone))
    members = {
        "daylight": [sun(date(2026, 11, 16), "01:00", "12:00")],
        "zone": zone,
        "offset": offset,
    }
    before = midnight - MINUTE
    assert ride(before, members=members).next_change_at == midnight
    assert "tomorrow" in line(before, members=members)
    assert "tomorrow" not in line(midnight, members=members)


def test_another_policy_decides_how_long_each_forecast_is_used() -> None:
    data = OutdoorData(
        weather=WeatherData.from_api(answer([entry(index) for index in range(6)])),
        weather_received_at=START,
        environment=environment(6),
        environment_received_at=START,
    )
    short = FreshnessPolicy(
        weather_forecast_max_age=40 * MINUTE, air_quality_max_age=20 * MINUTE
    )

    def read(minutes: int) -> ForecastHours | None:
        return read_forecast(
            now=START + minutes * MINUTE,
            outdoor=data,
            zone=None,
            local_zone=UTC,
            policy=short,
        )

    both = read(20)
    assert both is not None
    assert both.next_change_at == START + 40 * MINUTE
    assert both.next_change_with_air_quality == START + 20 * MINUTE
    assert plan_motorcycle(both).uses_air_quality
    # Laundry does not judge the air, and need not be planned again for it.
    assert plan_laundry(both).next_change_at == START + 40 * MINUTE
    weather_only = read(21)
    assert weather_only is not None
    assert not weather_only.air_quality
    assert weather_only.next_change_with_air_quality == START + 40 * MINUTE
    assert read(41) is None


def outdoor(first: int, amounts: list[float | None], received: datetime) -> OutdoorData:
    """Return an answer that begins with hour `first`."""
    return OutdoorData(
        weather=WeatherData.from_api(
            answer(
                [
                    entry(first + index, precipitationAmount=amount)
                    for index, amount in enumerate(amounts)
                ]
            )
        ),
        weather_received_at=received,
    )


def test_hours_that_a_new_answer_no_longer_has_are_remembered() -> None:
    first = outdoor(0, [0.5, 9.0], NOW)
    kept = remember_precipitation({}, now=NOW, outdoor=first)
    # Only what has begun: a later answer may say otherwise about the rest.
    assert kept == {START: True}

    later = NOW + HOUR
    second = outdoor(1, [0.0, 0.0], later)
    kept = remember_precipitation(kept, now=later, outdoor=second)
    assert kept == {START: True, START + HOUR: False}

    # Without a usable answer nothing is added, and what is known stays as
    # long as the rule looks back.
    stale = outdoor(1, [0.0, 7.0, 7.0], later - 7 * HOUR)
    kept = remember_precipitation(kept, now=later + HOUR, outdoor=stale)
    assert kept == {START: True, START + HOUR: False}
    assert remember_precipitation(
        kept, now=START + 4 * HOUR, outdoor=OutdoorData()
    ) == {START + HOUR: 0.0}
    assert (
        remember_precipitation(kept, now=START + 9 * HOUR, outdoor=OutdoorData()) == {}
    )


def test_snow_and_a_rain_code_without_rain_are_remembered_for_what_they_are() -> None:
    # The type alone says that it snows; a rain code without rain settles nothing.
    for icon, wet in (("71", True), ("66", True), ("65", None), ("3", False)):
        weather = WeatherData.from_api(answer([entry(0, icon=icon)]))
        seen = OutdoorData(weather=weather, weather_received_at=NOW)
        assert remember_precipitation({}, now=NOW, outdoor=seen) == {START: wet}


def test_remembered_rain_lowers_the_present() -> None:
    wet = {**DRY_BEFORE, START - 2 * HOUR: True}
    plan = plan_of(ride(earlier=wet))
    assert plan.start.level is Level.LESS_FAVOURABLE
    assert plan.start.reasons == ("recent_rain",)
    # An hour in the answer itself counts by the answer.
    assert level(earlier={**DRY_BEFORE, START: True}) is Level.FAVOURABLE


def test_hours_of_an_older_answer_need_no_memory() -> None:
    # Three hours into the answer it holds the hours before by itself.
    now = START + 3 * HOUR
    air = environment(fetched=now)
    plan = plan_of(ride(now, earlier=None, received=NOW, air_quality=air, h1=RAIN))
    assert plan.start.reasons == ("recent_rain",)
    assert plan.start.unchecked == ()


def test_same_answer_gives_the_same_plan_within_an_hour() -> None:
    # A plan holds no "now", so nothing is written between the changes.
    assert ride(NOW, received=NOW) == ride(NOW + 20 * MINUTE, received=NOW)


def test_an_answer_without_a_usable_hour() -> None:
    empty = ride(hours=0)
    assert plan_of(empty).start.reasons == ("forecast_incomplete",)
    assert summarize(empty)["forecast_until"] is None
