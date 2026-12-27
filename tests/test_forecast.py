"""Tests for what the weather entity shows, without Home Assistant."""

from datetime import UTC, date, datetime, timedelta, tzinfo
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from custom_components.skyluma.context import (
    DEFAULT_POLICY,
    OutdoorData,
    Source,
    build_snapshot,
    weather_in_use,
)
from custom_components.skyluma.forecast import (
    WeatherView,
    build_weather_view,
    is_daytime,
    location_zone,
)
from custom_components.skyluma.models import Daylight, EnvironmentData, WeatherData

from .conftest import RECORDED_AT, load_fixture
from .weather_data import (
    HOUR,
    day_entry,
    environment_answer,
    stamp,
    sun_entry,
    weather_answer,
)

START = datetime(2026, 12, 26, 12, tzinfo=UTC)
NOW = START + timedelta(minutes=18)
ATHENS = ZoneInfo("Europe/Athens")
MINUTE = timedelta(minutes=1)
SECOND = timedelta(seconds=1)


def view(
    weather: dict[str, Any] | None,
    environment: dict[str, Any] | None = None,
    *,
    now: datetime = NOW,
    received: datetime = NOW,
    environment_received: datetime | None = None,
    zone: tzinfo | str | None = "named",
) -> WeatherView:
    """Return the view of `now` from answers that arrived at `received`."""
    outdoor = OutdoorData(
        weather=None if weather is None else WeatherData.from_api(weather),
        weather_received_at=None if weather is None else received,
        environment=(
            None if environment is None else EnvironmentData.from_api(environment)
        ),
        environment_received_at=(
            None if environment is None else environment_received or received
        ),
    )
    if zone == "named":
        zone = None if weather is None else ZoneInfo(weather["timezone"])
    assert not isinstance(zone, str)
    snapshot = build_snapshot(now=now, indoor={}, outdoor=outdoor)
    return build_weather_view(
        now=now, outdoor=outdoor, conditions=snapshot.outdoor, zone=zone
    )


# --- The location's time zone ---------------------------------------------


def test_the_named_zone_is_used_when_it_is_known() -> None:
    assert location_zone(ATHENS, 7200) is ATHENS
    assert location_zone(ATHENS, None) is ATHENS


@pytest.mark.parametrize("seconds", [0, 7200, -36000, 50400, 20700, -12600, 64800])
def test_the_offset_stands_in_for_a_zone_that_is_not_known(seconds: int) -> None:
    """Also an offset that is not a whole number of hours, as in Nepal."""
    zone = location_zone(None, seconds)
    assert zone is not None
    assert zone.utcoffset(None) == timedelta(seconds=seconds)


@pytest.mark.parametrize("seconds", [None, 64801, -64801, 10**12, -(10**12)])
def test_no_zone_without_a_usable_offset(seconds: int | None) -> None:
    assert location_zone(None, seconds) is None


# --- Day and night ----------------------------------------------------------


def sun(day: date, zone: ZoneInfo, *args: Any, **kwargs: Any) -> Daylight:
    found = Daylight.from_api(sun_entry(day, zone, *args, **kwargs))
    assert found is not None
    return found


DAY = date(2026, 12, 26)
# Sunrise 07:00 and sunset 17:00, Athens time.
ONE_DAY = (sun(DAY, ATHENS),)


@pytest.mark.parametrize(
    ("clock", "expected"),
    [
        ((0, 0, 0), False),
        ((6, 59, 59), False),
        ((7, 0, 0), True),
        ((12, 0, 0), True),
        ((16, 59, 59), True),
        ((17, 0, 0), False),
        ((23, 59, 59), False),
    ],
)
def test_day_begins_at_sunrise_and_ends_at_sunset(
    clock: tuple[int, int, int], expected: bool
) -> None:
    at = datetime(2026, 12, 26, *clock, tzinfo=ATHENS)
    assert is_daytime(at, ONE_DAY, ATHENS) is expected
    # The same moment, however it is written.
    assert is_daytime(at.astimezone(UTC), ONE_DAY, ATHENS) is expected


def test_a_day_without_sun_times_is_not_assumed_to_be_light() -> None:
    before = datetime(2026, 12, 25, 12, tzinfo=ATHENS)
    after = datetime(2026, 12, 27, 0, tzinfo=ATHENS)
    assert is_daytime(before, ONE_DAY, ATHENS) is None
    assert is_daytime(after, ONE_DAY, ATHENS) is None
    assert is_daytime(datetime(2026, 12, 26, 12, tzinfo=ATHENS), (), ATHENS) is None


@pytest.mark.parametrize(
    ("rise", "set_"), [(None, None), ((7, 0), None), (None, (17, 0))]
)
def test_half_known_sun_times_settle_nothing(
    rise: tuple[int, int] | None, set_: tuple[int, int] | None
) -> None:
    days = (sun(DAY, ATHENS, rise, set_),)
    for hour in (3, 12, 22):
        at = datetime(2026, 12, 26, hour, tzinfo=ATHENS)
        assert is_daytime(at, days, ATHENS) is None


def test_polar_day_and_polar_night() -> None:
    north = ZoneInfo("Arctic/Longyearbyen")
    night = (sun(date(2026, 12, 26), north, None, None, "polar-night"),)
    light = (sun(date(2026, 6, 26), north, None, None, "midnight-sun"),)
    for hour in (0, 12, 23):
        assert (
            is_daytime(datetime(2026, 12, 26, hour, tzinfo=north), night, north)
            is False
        )
        assert (
            is_daytime(datetime(2026, 6, 26, hour, tzinfo=north), light, north) is True
        )
    # The flag is for its own day only.
    assert is_daytime(datetime(2026, 12, 27, 12, tzinfo=north), night, north) is None


def test_without_a_time_zone_only_an_enclosing_day_settles_it() -> None:
    assert is_daytime(datetime(2026, 12, 26, 12, tzinfo=ATHENS), ONE_DAY, None) is True
    # Before sunrise or after sunset of which day? That cannot be told.
    assert is_daytime(datetime(2026, 12, 26, 3, tzinfo=ATHENS), ONE_DAY, None) is None
    assert is_daytime(datetime(2026, 12, 26, 20, tzinfo=ATHENS), ONE_DAY, None) is None


def test_a_sunset_after_midnight_still_belongs_to_its_day() -> None:
    """Near the polar circle in June the sun sets after midnight."""
    iceland = ZoneInfo("Atlantic/Reykjavik")
    days = (
        Daylight(
            date=date(2026, 6, 10),
            sunrise=datetime(2026, 6, 10, 3, 0, tzinfo=iceland),
            sunset=datetime(2026, 6, 11, 0, 30, tzinfo=iceland),
            polar=None,
        ),
        sun(date(2026, 6, 11), iceland, (2, 58), (23, 55)),
    )
    assert is_daytime(datetime(2026, 6, 11, 0, 10, tzinfo=iceland), days, iceland)
    assert not is_daytime(datetime(2026, 6, 11, 1, 0, tzinfo=iceland), days, iceland)


@pytest.mark.parametrize(
    ("zone_name", "day"),
    [
        # Clocks go forward, a 23-hour day, and back, a 25-hour day.
        ("Europe/Athens", date(2026, 3, 29)),
        ("Europe/Athens", date(2026, 10, 25)),
        ("America/Los_Angeles", date(2026, 3, 8)),
        ("America/Los_Angeles", date(2026, 11, 1)),
        # The southern hemisphere changes the other way round.
        ("Australia/Sydney", date(2026, 10, 4)),
        ("Australia/Sydney", date(2026, 4, 5)),
        # Offsets that are not whole hours.
        ("Asia/Kathmandu", date(2026, 12, 26)),
        ("Australia/Lord_Howe", date(2026, 4, 5)),
    ],
)
def test_day_and_night_on_the_days_the_clocks_change(zone_name: str, day: date) -> None:
    zone = ZoneInfo(zone_name)
    days = (sun(day, zone, (7, 0), (18, 0)),)
    start = datetime(day.year, day.month, day.day, tzinfo=zone).astimezone(UTC)
    end = datetime.combine(day + timedelta(days=1), datetime.min.time(), zone)
    sunrise, sunset = days[0].sunrise, days[0].sunset
    assert sunrise is not None
    assert sunset is not None
    moment = start
    # Every quarter of an hour of the local day, however long it is.
    while moment < end.astimezone(UTC):
        assert is_daytime(moment, days, zone) is (sunrise <= moment < sunset)
        moment += timedelta(minutes=15)
    assert (end.astimezone(UTC) - start) in (
        timedelta(hours=23),
        timedelta(hours=23, minutes=30),
        timedelta(hours=24),
        timedelta(hours=24, minutes=30),
        timedelta(hours=25),
    )
    # The first moment of the next day is no longer covered.
    assert is_daytime(end, days, zone) is None


# --- Whether there is a view at all, and what stands for the present --------


def test_no_view_without_a_weather_answer() -> None:
    assert view(None) == WeatherView()
    assert view(None, environment_answer(START)) == WeatherView()


def test_no_view_from_an_answer_of_the_future_or_older_than_six_hours() -> None:
    answer = weather_answer(START)
    assert not view(answer, received=NOW + 2 * MINUTE).available
    assert view(answer, received=NOW + MINUTE).available
    assert view(answer, now=NOW + 6 * HOUR).available
    assert not view(answer, now=NOW + 6 * HOUR + SECOND).available


def test_the_present_is_the_current_block_for_an_hour_then_the_forecast() -> None:
    answer = weather_answer(START)
    answer["current"].update(icon="61", feelsLike=1.0, windDirection=10)
    answer["hourly"][1].update(icon="71", feelsLike=2.0, windDirection=20)
    answer["hourly"][2].update(icon="45", feelsLike=3.0, windDirection=30)

    def present(after: timedelta) -> tuple[Any, ...]:
        current = view(answer, now=NOW + after).current
        assert current is not None
        return (
            current.condition,
            current.apparent_temperature,
            current.wind_bearing,
            current.temperature,
        )

    assert present(timedelta()) == ("rainy", 1.0, 10.0, 10.5)
    assert present(HOUR) == ("rainy", 1.0, 10.0, 10.5)
    # 13:18:42: the hour from 13:00 takes over.
    assert present(HOUR + SECOND) == ("snowy", 2.0, 20.0, 10.0)
    assert present(HOUR + 42 * MINUTE) == ("fog", 3.0, 30.0, 10.0)


@pytest.mark.parametrize("minutes", range(-5, 400, 7))
@pytest.mark.parametrize("with_current", [True, False])
def test_the_view_uses_the_reading_the_snapshot_uses(
    minutes: int, with_current: bool
) -> None:
    """One choice of what stands for the present, for sensors and weather."""
    answer = weather_answer(START, hours=4)
    if not with_current:
        answer["current"] = None
    data = WeatherData.from_api(answer)
    now = NOW + timedelta(minutes=minutes)
    outdoor = OutdoorData(weather=data, weather_received_at=NOW)
    temperature = build_snapshot(
        now=now, indoor={}, outdoor=outdoor
    ).outdoor.temperature

    in_use = weather_in_use(data, NOW, now=now, policy=DEFAULT_POLICY)

    if temperature.reason in ("too_old", "future_timestamp"):
        assert in_use is None
    elif temperature.reason == "period_not_covered":
        assert in_use is not None
        assert in_use.reading is None
    else:
        assert in_use is not None
        assert in_use.reading is not None
        assert in_use.is_current is (temperature.source is Source.WEATHER_CURRENT)
        assert in_use.reading.temperature == temperature.value
        assert in_use.reading_until == temperature.valid_until or (
            in_use.reading_until is not None
            and temperature.valid_until == in_use.expires_at
        )


def test_no_present_when_no_hour_covers_it_but_later_hours_remain() -> None:
    answer = weather_answer(START)
    answer["current"] = None
    del answer["hourly"][0:2]

    found = view(answer)

    assert found.available
    assert found.current is None
    assert found.hourly[0].time == START + 2 * HOUR
    assert len(found.hourly) == 46


def test_a_value_the_snapshot_refuses_is_not_shown() -> None:
    answer = weather_answer(START)
    answer["current"].update(temperature=None, humidity=140, pressure=10.0)

    current = view(answer).current

    assert current is not None
    assert (current.temperature, current.humidity, current.pressure) == (
        None,
        None,
        None,
    )
    assert current.wind_speed == 3.2


def test_the_sun_times_of_the_current_block_serve_when_the_list_has_none() -> None:
    answer = weather_answer(START)
    answer["current"]["icon"] = "0"
    answer["daylight"] = []

    def condition(now: datetime, **kwargs: Any) -> str | None:
        current = view(answer, now=now, received=now, **kwargs).current
        assert current is not None
        return current.condition

    # Sunrise 07:00 and sunset 17:00 in Athens: 05:00 and 15:00 UTC.
    assert condition(NOW) == "sunny"
    assert condition(START + 3 * HOUR) == "clear-night"
    # Without any zone only the enclosed time is settled.
    answer["utcOffsetSeconds"] = None
    assert condition(NOW, zone=None) == "sunny"
    assert condition(START + 3 * HOUR, zone=None) is None
    answer["current"]["sunrise"] = None
    assert condition(NOW) is None


# --- Hourly forecast ---------------------------------------------------------


def test_forty_eight_hours_and_nothing_of_the_later_ones() -> None:
    answer = weather_answer(START)

    hourly = view(answer).hourly

    assert len(hourly) == 48
    assert [hour.time for hour in hourly] == [START + n * HOUR for n in range(48)]
    assert all(hour.temperature == 10.0 for hour in hourly)


def test_an_isolated_wet_hour_stays_in_its_hour() -> None:
    """SkyLuma gives each hour its own total: nothing is moved here."""
    answer = weather_answer(START)
    wet = START + 5 * HOUR
    answer["hourly"][5].update(
        precipitationAmount=4.2, precipitationProbability=90, windGusts=21.0
    )

    hourly = {hour.time: hour for hour in view(answer).hourly}

    assert (
        hourly[wet].precipitation,
        hourly[wet].precipitation_probability,
        hourly[wet].wind_gusts,
    ) == (4.2, 90.0, 21.0)
    for neighbour in (wet - HOUR, wet + HOUR):
        assert (
            hourly[neighbour].precipitation,
            hourly[neighbour].precipitation_probability,
            hourly[neighbour].wind_gusts,
        ) == (0.0, 0.0, 6.0)


@pytest.mark.parametrize(
    ("after", "first", "amount"),
    [
        # 12:18: the wet hour from 12:00 is the present one.
        (timedelta(), 0, 3.0),
        (timedelta(minutes=41, seconds=59), 0, 3.0),
        # 13:00:00 sharp: it has ended, the dry hour from 13:00 is the present.
        (timedelta(minutes=42), 1, 0.0),
        (timedelta(minutes=42, seconds=1), 1, 0.0),
        (HOUR + timedelta(minutes=41, seconds=59), 1, 0.0),
        (HOUR + timedelta(minutes=42), 2, 1.5),
    ],
)
def test_a_wet_hour_followed_by_a_dry_one(
    after: timedelta, first: int, amount: float
) -> None:
    answer = weather_answer(START)
    answer["hourly"][0].update(precipitationAmount=3.0, precipitationProbability=95)
    answer["hourly"][2].update(precipitationAmount=1.5, precipitationProbability=60)
    now = NOW + after

    found = view(answer, now=now, received=NOW)

    assert found.hourly[0].time == START + first * HOUR
    assert found.hourly[0].precipitation == amount
    assert len(found.hourly) == 48 - first
    # The sensors' rules pick the same hour for the same moment.
    outdoor = OutdoorData(weather=WeatherData.from_api(answer), weather_received_at=NOW)
    measured = build_snapshot(now=now, indoor={}, outdoor=outdoor).outdoor
    assert measured.precipitation_amount.value == amount
    assert measured.precipitation_amount.measured_at == found.hourly[0].time


def test_hours_out_of_order_twice_or_with_gaps() -> None:
    answer = weather_answer(START, hours=6)
    hours = answer["hourly"]
    hours[3]["temperature"] = 33.0
    # Twice the same hour: the first one counts. Then a gap, and no order.
    answer["hourly"] = [
        hours[5],
        hours[3],
        {**hours[3], "temperature": -33.0},
        hours[0],
        hours[1],
    ]

    hourly = view(answer).hourly

    assert [(hour.time - START) // HOUR for hour in hourly] == [0, 1, 3, 5]
    assert hourly[2].temperature == 33.0


def test_an_hour_without_a_usable_temperature_is_left_out() -> None:
    answer = weather_answer(START, hours=5)
    answer["hourly"][1]["temperature"] = None
    answer["hourly"][2]["temperature"] = 999.0
    answer["hourly"][3]["temperature"] = float("nan")

    hourly = view(answer).hourly

    assert [(hour.time - START) // HOUR for hour in hourly] == [0, 4]


def test_values_that_cannot_be_are_unknown_not_shown() -> None:
    answer = weather_answer(START, hours=2)
    answer["hourly"][0].update(
        humidity=101,
        pressure=5000,
        windSpeed=-1,
        windGusts=500,
        precipitationProbability=101,
        precipitationAmount=-0.1,
        feelsLike="cold",
        dewPoint=float("inf"),
        windDirection=361,
        icon=61,
    )

    hour = view(answer).hourly[0]

    assert (
        hour.humidity,
        hour.pressure,
        hour.wind_speed,
        hour.wind_gusts,
        hour.precipitation_probability,
        hour.precipitation,
        hour.apparent_temperature,
        hour.dew_point,
        hour.wind_bearing,
        hour.condition,
    ) == (None,) * 10
    assert hour.temperature == 10.0


def test_a_legitimate_zero_is_a_value() -> None:
    answer = weather_answer(START, hours=1)
    answer["hourly"][0].update(
        temperature=0,
        feelsLike=0,
        dewPoint=0,
        humidity=0,
        windSpeed=0,
        windGusts=0,
        windDirection=0,
        precipitationAmount=0,
        precipitationProbability=0,
        visibility=0,
    )
    answer["current"] = None
    environment = environment_answer(START, hours=1)
    environment["hourly"][0]["uvIndex"] = 0
    environment["current"]["uvIndex"] = 0

    found = view(answer, environment)

    hour = found.hourly[0]
    assert (
        hour.temperature,
        hour.apparent_temperature,
        hour.dew_point,
        hour.humidity,
        hour.wind_speed,
        hour.wind_gusts,
        hour.wind_bearing,
        hour.precipitation,
        hour.precipitation_probability,
        hour.uv_index,
    ) == (0.0,) * 10
    assert found.current is not None
    assert (found.current.visibility, found.current.uv_index) == (0.0, 0.0)


def test_hourly_condition_follows_the_sun_at_the_location() -> None:
    answer = weather_answer(START, hours=24)
    for hour in answer["hourly"]:
        hour["icon"] = "1"

    hourly = view(answer).hourly

    # Sunset 17:00 Athens time is 15:00 UTC; sunrise 07:00 is 05:00 UTC.
    assert [hour.condition for hour in hourly] == (
        ["sunny"] * 3 + ["clear-night"] * 14 + ["sunny"] * 7
    )


# --- Daily forecast ------------------------------------------------------------


def test_seven_days_at_noon_of_their_date_at_the_location() -> None:
    found = view(weather_answer(START)).daily

    assert [day.date for day in found] == [
        date(2026, 12, 26) + timedelta(days=n) for n in range(7)
    ]
    # Noon in Athens is 10:00 UTC in winter.
    assert [day.time for day in found] == [
        datetime(2026, 12, 26, 10, tzinfo=UTC) + timedelta(days=n) for n in range(7)
    ]
    assert (found[0].temperature_max, found[0].temperature_min) == (12.0, 5.0)
    assert (found[0].wind_speed, found[0].wind_gusts) == (5.0, 11.0)
    assert (found[0].precipitation, found[0].precipitation_probability) == (0.0, 10.0)


@pytest.mark.parametrize(
    ("zone_name", "start", "today", "noon"),
    [
        # A day ahead of UTC, and most of a day behind.
        (
            "Pacific/Kiritimati",
            datetime(2026, 12, 26, 12, tzinfo=UTC),
            date(2026, 12, 27),
            datetime(2026, 12, 26, 22, tzinfo=UTC),
        ),
        (
            "Pacific/Honolulu",
            datetime(2026, 12, 26, 4, tzinfo=UTC),
            date(2026, 12, 25),
            datetime(2026, 12, 25, 22, tzinfo=UTC),
        ),
        (
            "Asia/Kathmandu",
            datetime(2026, 12, 26, 20, tzinfo=UTC),
            date(2026, 12, 27),
            datetime(2026, 12, 27, 6, 15, tzinfo=UTC),
        ),
        (
            "Australia/Sydney",
            datetime(2026, 12, 26, 12, tzinfo=UTC),
            date(2026, 12, 26),
            datetime(2026, 12, 26, 1, tzinfo=UTC),
        ),
    ],
)
def test_days_are_those_of_the_location_not_of_utc(
    zone_name: str, start: datetime, today: date, noon: datetime
) -> None:
    answer = weather_answer(start, zone=zone_name)
    # A day that has passed there may still be in a cached answer.
    answer["daily"].insert(0, day_entry(today - timedelta(days=1)))

    found = view(answer, now=start, received=start).daily

    assert found[0].date == today
    assert found[0].time == noon
    assert len(found) == 7
    # Read back in the location's zone, each is noon of its own date.
    zone = ZoneInfo(zone_name)
    for day in found:
        local = day.time.astimezone(zone)
        assert (local.date(), local.hour, local.minute) == (day.date, 12, 0)


@pytest.mark.parametrize(
    ("zone_name", "first", "utc_hours"),
    [
        # Clocks go back on 25 October: noon moves from 09:00 to 10:00 UTC.
        ("Europe/Athens", date(2026, 10, 24), [9, 10, 10]),
        # Clocks go forward on 29 March: from 10:00 to 09:00 UTC.
        ("Europe/Athens", date(2026, 3, 28), [10, 9, 9]),
        ("America/Los_Angeles", date(2026, 10, 31), [19, 20, 20]),
        ("America/Los_Angeles", date(2026, 3, 7), [20, 19, 19]),
    ],
)
def test_days_around_a_change_of_the_clocks_keep_their_dates(
    zone_name: str, first: date, utc_hours: list[int]
) -> None:
    zone = ZoneInfo(zone_name)
    start = datetime(first.year, first.month, first.day, 8, tzinfo=zone)
    answer = weather_answer(start, zone=zone_name, days=3)

    found = view(answer, now=start, received=start).daily

    assert [day.date for day in found] == [first + timedelta(days=n) for n in range(3)]
    assert [day.time.hour for day in found] == utc_hours
    assert [day.time.astimezone(zone).date() for day in found] == [
        day.date for day in found
    ]


def test_today_stays_until_midnight_at_the_location() -> None:
    answer = weather_answer(START)
    # Midnight in Athens is 22:00 UTC.
    midnight = datetime(2026, 12, 26, 22, tzinfo=UTC)

    before = view(answer, now=midnight - SECOND, received=midnight - 5 * HOUR)
    after = view(answer, now=midnight, received=midnight - 5 * HOUR)

    assert before.daily[0].date == date(2026, 12, 26)
    assert len(before.daily) == 7
    assert after.daily[0].date == date(2026, 12, 27)
    assert len(after.daily) == 6


def test_days_missing_twice_or_incomplete() -> None:
    answer = weather_answer(START)
    days = answer["daily"]
    days[1]["minTemperature"] = None
    days[2]["maxTemperature"] = 500
    days[4]["date"] = "next Tuesday"
    del days[5]["date"]
    answer["daily"] = [
        days[6],
        days[3],
        {**days[3], "maxTemperature": -40.0},
        "tomorrow",
        None,
        *days[:3],
        days[4],
        days[5],
    ]

    found = view(answer).daily

    assert [(day.date - date(2026, 12, 26)).days for day in found] == [0, 3, 6]
    assert found[1].temperature_max == 12.0


def test_the_offset_draws_the_days_when_the_zone_is_not_known() -> None:
    answer = weather_answer(START)
    answer["timezone"] = "Mars/Olympus_Mons"

    found = view(answer, zone=None)

    assert found.daily[0].time == datetime(2026, 12, 26, 10, tzinfo=UTC)
    assert len(found.daily) == 7


@pytest.mark.parametrize("offset", [None, "7200", 7200.0, 10**9, True])
def test_no_daily_forecast_without_any_time_zone(offset: Any) -> None:
    """When a day begins there cannot be told, so no day is shown."""
    answer = weather_answer(START)
    answer["timezone"] = None
    answer["utcOffsetSeconds"] = offset

    found = view(answer, zone=None)

    assert found.daily == ()
    assert len(found.hourly) == 48
    assert found.current is not None


def test_a_clear_day_is_sunny_unless_the_sun_never_rises() -> None:
    answer = weather_answer(START, days=3)
    for day in answer["daily"]:
        day["icon"] = "0"
    answer["daily"][1]["polar"] = "polar-night"
    answer["daily"][2]["polar"] = "midnight-sun"

    assert [day.condition for day in view(answer).daily] == [
        "sunny",
        "clear-night",
        "sunny",
    ]


def test_daily_values_that_cannot_be_are_unknown() -> None:
    answer = weather_answer(START, days=1)
    answer["daily"][0].update(
        precipitationSum=-1,
        precipitationProbability=250,
        windSpeedMax="strong",
        windGustsMax=None,
        icon="1000",
    )

    day = view(answer).daily[0]

    assert (
        day.precipitation,
        day.precipitation_probability,
        day.wind_speed,
        day.wind_gusts,
        day.condition,
    ) == (None,) * 5


# --- UV index from the air-quality answer --------------------------------------


def test_uv_index_joins_by_hour_and_by_date() -> None:
    found = view(weather_answer(START), environment_answer(START))

    assert found.has_uv
    assert found.current is not None
    assert found.current.uv_index == 1.0
    assert [hour.uv_index for hour in found.hourly[:3]] == [1.0, 1.1, 1.2]
    assert [day.uv_index for day in found.daily] == [
        3.0,
        4.0,
        5.0,
        6.0,
        7.0,
        None,
        None,
    ]


def test_uv_index_is_matched_by_time_never_by_position() -> None:
    """The air-quality hours start later and one is missing."""
    environment = environment_answer(START + 2 * HOUR, hours=6)
    del environment["hourly"][1]
    environment["current"] = None
    environment["daily"] = [
        {"date": "2026-12-28", "uvIndexMax": 2.5},
        {"date": "2026-12-25", "uvIndexMax": 9.9},
    ]

    found = view(weather_answer(START, hours=10), environment)

    assert [hour.uv_index for hour in found.hourly] == [
        None,
        None,
        1.0,
        None,
        1.2,
        1.3,
        1.4,
        1.5,
        None,
        None,
    ]
    assert found.current is not None
    assert found.current.uv_index is None
    assert [day.uv_index for day in found.daily][:4] == [None, None, 2.5, None]


def test_uv_hours_that_do_not_start_with_the_weather_hours_are_not_joined() -> None:
    environment = environment_answer(START + timedelta(minutes=30))

    found = view(weather_answer(START), environment)

    assert all(hour.uv_index is None for hour in found.hourly)
    # No hour of it covers 12:18 either.
    assert found.current is not None
    assert found.current.uv_index is None


@pytest.mark.parametrize(
    ("zone_name", "offset", "joined"),
    [
        ("Europe/Athens", 7200, True),
        # The same days under another name.
        ("Europe/Helsinki", 7200, True),
        ("Europe/Athens", None, True),
        (None, 7200, True),
        # Days drawn elsewhere, or nobody says where.
        ("Europe/London", 0, False),
        (None, None, False),
        ("", "7200", False),
    ],
)
def test_daily_uv_index_needs_days_drawn_alike(
    zone_name: str | None, offset: Any, joined: bool
) -> None:
    environment = environment_answer(START)
    environment["timezone"], environment["utcOffsetSeconds"] = zone_name, offset

    found = view(weather_answer(START), environment)

    assert (found.daily[0].uv_index == 3.0) is joined
    # The hours are instants and need no such agreement.
    assert found.hourly[0].uv_index == 1.0


def test_uv_index_goes_when_the_air_quality_answer_is_two_hours_old() -> None:
    weather, environment = weather_answer(START), environment_answer(START)
    environment["fetchedAt"] = stamp(NOW)

    def at(after: timedelta) -> WeatherView:
        return view(
            weather,
            environment,
            now=NOW + after,
            received=NOW + after,
            environment_received=NOW,
        )

    fresh, stale = at(2 * HOUR), at(2 * HOUR + SECOND)

    assert fresh.has_uv
    assert fresh.current is not None
    assert fresh.current.uv_index == 1.2
    assert not stale.has_uv
    assert stale.current is not None
    assert stale.current.uv_index is None
    assert all(hour.uv_index is None for hour in stale.hourly)
    assert all(day.uv_index is None for day in stale.daily)
    # The weather itself is as usable as before.
    assert stale.current.temperature == 10.5
    assert len(stale.hourly) == 46


def test_uv_index_from_an_old_server_cache_or_the_future_is_not_used() -> None:
    weather = weather_answer(START)
    old = environment_answer(START)
    old["fetchedAt"] = stamp(NOW - 2 * HOUR - SECOND)
    ahead = environment_answer(START)
    ahead["fetchedAt"] = stamp(NOW + 2 * MINUTE)

    assert not view(weather, old).has_uv
    assert not view(weather, ahead, environment_received=NOW + 2 * MINUTE).has_uv


@pytest.mark.parametrize("value", [None, -0.1, 31, "3", True, float("nan"), [3]])
def test_uv_index_that_cannot_be_is_unknown(value: Any) -> None:
    environment = environment_answer(START, hours=2)
    for hour in (environment["current"], *environment["hourly"]):
        hour["uvIndex"] = value
    environment["daily"] = [{"date": "2026-12-26", "uvIndexMax": value}]

    found = view(weather_answer(START), environment)

    assert not found.has_uv
    assert found.daily[0].uv_index is None


def test_weather_does_not_need_the_air_quality_answer() -> None:
    weather = weather_answer(START)
    with_uv = view(weather, environment_answer(START))
    without = view(weather)

    assert not without.has_uv
    assert without.current is not None
    assert with_uv.current is not None
    assert without.current.temperature == with_uv.current.temperature == 10.5
    assert [hour.time for hour in without.hourly] == [
        hour.time for hour in with_uv.hourly
    ]
    assert [day.date for day in without.daily] == [day.date for day in with_uv.daily]


# --- When the view changes by itself ---------------------------------------------


def test_the_view_changes_at_the_end_of_the_present_hour() -> None:
    found = view(weather_answer(START))

    assert found.next_change_at == START + HOUR


@pytest.mark.parametrize(
    ("now", "received", "expected"),
    [
        # Sunset at 15:00 UTC, right on an hour here: the hour ends first.
        (START + 2 * HOUR + 59 * MINUTE, None, START + 3 * HOUR),
        # Midnight at the location, 22:00 UTC, is the end of an hour too.
        (START + 9 * HOUR + 30 * MINUTE, START + 5 * HOUR, START + 10 * HOUR),
    ],
)
def test_the_view_changes_at_hours_sun_times_and_midnight(
    now: datetime, received: datetime | None, expected: datetime
) -> None:
    found = view(weather_answer(START), now=now, received=received or now)

    assert found.next_change_at == expected


def test_the_view_changes_when_the_sun_sets_or_a_day_begins() -> None:
    """Times that are not on the hour, as real sun times and odd zones are."""
    answer = weather_answer(START, zone="Asia/Kathmandu")
    zone = ZoneInfo("Asia/Kathmandu")
    answer["daylight"][0] = sun_entry(date(2026, 12, 26), zone, (6, 52), (18, 7))
    # 12:18 UTC is 18:03 in Kathmandu.
    sunset = datetime(2026, 12, 26, 18, 7, tzinfo=zone)
    midnight = datetime(2026, 12, 27, 0, 0, tzinfo=zone)

    assert view(answer).next_change_at == sunset
    # 18:14 UTC is 23:59 there: the day ends at 18:15 UTC.
    late = view(answer, now=START + 6 * HOUR + 14 * MINUTE, received=START + 3 * HOUR)
    assert late.next_change_at == midnight == datetime(2026, 12, 26, 18, 15, tzinfo=UTC)


def test_the_view_changes_when_either_answer_gets_too_old() -> None:
    weather = weather_answer(START, hours=1)
    weather["daylight"] = []
    weather["current"]["sunrise"] = None
    environment = environment_answer(START, hours=1)
    environment["current"] = None
    environment["fetchedAt"] = stamp(NOW)

    # The one hour of both ends first.
    assert view(weather, environment).next_change_at == START + HOUR
    # Then the current conditions stop standing for the present.
    after = view(weather, environment, now=NOW + 50 * MINUTE, received=NOW)
    assert after.next_change_at == NOW + HOUR
    # Then the air quality is two hours old, and the weather six.
    later = view(weather, environment, now=NOW + 90 * MINUTE, received=NOW)
    assert later.next_change_at == NOW + 2 * HOUR
    last = view(weather, environment, now=NOW + 3 * HOUR, received=NOW)
    assert last.next_change_at == NOW + 6 * HOUR


def test_nothing_is_planned_when_nothing_can_change() -> None:
    assert view(None).next_change_at is None


# --- An OpenWeather-backed server ----------------------------------------------------


def test_view_of_an_openweather_backed_server() -> None:
    """The answer the backend's mapper makes of its recorded OpenWeather answer."""
    answer = load_fixture("weather_openweather.json")
    now = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)

    found = view(answer, now=now, received=now)

    assert found.provider == "openweather"
    current = found.current
    assert current is not None
    assert (current.condition, current.temperature, current.wind_bearing) == (
        "rainy",
        18.5,
        270.0,
    )
    # No condition IDs in the recording: the pictures stand in, and an hour
    # without one has no condition. Its hours begin on the half hour.
    assert [
        (hour.time.strftime("%H:%M"), hour.condition, hour.precipitation)
        for hour in found.hourly
    ] == [
        ("08:30", "rainy", 0.4),
        ("09:30", "snowy", 0.8),
        ("10:30", None, 0.0),
        ("11:30", None, 0.0),
        ("12:30", None, None),
    ]
    assert found.hourly[4].precipitation_probability is None
    # 1 November 2026: the clocks went back that night in Los Angeles, so
    # its noon is 20:00 UTC, and the day counts from the offset in use.
    (day,) = found.daily
    assert (day.date, day.time) == (
        date(2026, 11, 1),
        datetime(2026, 11, 1, 20, tzinfo=UTC),
    )
    assert (day.condition, day.temperature_max, day.temperature_min) == (
        "rainy",
        22.0,
        13.0,
    )
    # OpenWeather has no daily maxima of the wind, and here no totals.
    assert (day.wind_speed, day.wind_gusts, day.precipitation) == (None, None, None)


def test_openweather_condition_ids_are_used_when_they_are_sent() -> None:
    answer = load_fixture("weather_openweather.json")
    answer["current"].update(conditionId=511, icon="13d")
    answer["hourly"][0].update(conditionId=800, icon="01n")
    answer["hourly"][2].update(conditionId=800, icon=None)
    answer["hourly"][3].update(conditionId=999)
    answer["daily"][0].update(conditionId=800, icon="01n")
    now = datetime(2026, 11, 1, 8, 45, tzinfo=UTC)

    found = view(answer, now=now, received=now)

    assert found.current is not None
    # Freezing rain, though it is drawn with the snow picture.
    assert found.current.condition == "rainy"
    # The picture's night mark counts for an hour; where it is missing,
    # sunrise at 08:00 UTC says the hour from 10:30 is in daylight.
    assert [hour.condition for hour in found.hourly[:4]] == [
        "clear-night",
        "snowy",
        "sunny",
        None,
    ]
    assert found.daily[0].condition == "sunny"


def test_view_of_the_recorded_open_meteo_answer() -> None:
    found = view(
        load_fixture("weather.json"),
        load_fixture("environment.json"),
        now=RECORDED_AT,
        received=RECORDED_AT,
    )

    assert found.provider == "openmeteo"
    current = found.current
    assert current is not None
    assert (
        current.condition,
        current.temperature,
        current.apparent_temperature,
        current.wind_bearing,
        current.uv_index,
    ) == ("rainy", 11.3, 9.2, 14.0, 0.35)
    # Dew point and visibility exist per hour only, so they are those of
    # the hour from 12:00.
    assert (current.dew_point, current.visibility) == (7.7, 2740.0)
    assert len(found.hourly) == 3
    assert (found.hourly[0].precipitation, found.hourly[0].dew_point) == (1.5, 7.7)
    (day,) = found.daily
    assert (day.date, day.time, day.uv_index) == (
        date(2026, 12, 26),
        datetime(2026, 12, 26, 10, tzinfo=UTC),
        0.75,
    )
