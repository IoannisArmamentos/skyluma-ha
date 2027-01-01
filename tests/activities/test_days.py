"""The line about one day: when to start then, for a message sent ahead."""

from datetime import UTC, date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from custom_components.skyluma.activities import (
    Level,
    MotorcyclePlan,
    Units,
    laundry_on,
    motorcycle_on,
    plan_motorcycle,
    read_forecast,
)
from custom_components.skyluma.activities.plan import windows_on
from custom_components.skyluma.context import OutdoorData
from custom_components.skyluma.models import WeatherData

from .data import BRUSSELS, HOUR, answer, entry, planned, stamp, sun
from .riding import environment

# 07:20 in Belgium; hour 0 of the forecast begins at 07:00.
MORNING = datetime(2026, 11, 15, 6, tzinfo=UTC)
NOW = MORNING + timedelta(minutes=20)
TODAY, TOMORROW = date(2026, 11, 15), date(2026, 11, 16)
RAIN = {"precipitationProbability": 80, "precipitationAmount": 2.4}
HUMID = {"humidity": 70}
LIGHT = [sun(TODAY + timedelta(days=ahead), "00:01", "23:00") for ahead in range(-1, 4)]


def hours(*ranges: tuple[int, int], **values: Any) -> dict[str, dict[str, Any]]:
    """Return changes for the hours of day `start` to `end` (24 and up: tomorrow)."""
    return {
        f"h{index - 7}": values for start, end in ranges for index in range(start, end)
    }


def forecast(
    start: datetime = MORNING,
    count: int = 48,
    zone: str = "Europe/Brussels",
    offset: int = 3600,
    **changed: dict[str, Any],
) -> dict[str, Any]:
    return answer(
        [entry(index, start, **changed.get(f"h{index}", {})) for index in range(count)],
        daylight=LIGHT,
        zone=zone,
        offset=offset,
    )


def laundry(
    day: date = TODAY, now: datetime = NOW, units: Units | None = None, **given: Any
) -> str | None:
    return laundry_on(planned(forecast(**given), now), day=day, now=now, units=units)


def riding_plan(now: datetime = NOW, air: bool = True, **given: Any) -> MotorcyclePlan:
    data = WeatherData.from_api(forecast(**given))
    assert data.timezone is not None
    covered = {
        f"h{index}": {"time": stamp(MORNING + index * HOUR)} for index in range(72)
    }
    known = {MORNING - back * HOUR: False for back in (1, 2, 3)}
    read = read_forecast(
        now=now,
        outdoor=OutdoorData(
            weather=data,
            weather_received_at=now,
            environment=environment(fetched=now, **covered) if air else None,
            environment_received_at=now if air else None,
        ),
        zone=ZoneInfo(data.timezone),
        local_zone=UTC,
    )
    return plan_motorcycle(read, earlier=known)


def riding(
    day: date = TODAY, now: datetime = NOW, units: Units | None = None, **given: Any
) -> str | None:
    units = units or Units(wind_speed="km/h")
    return motorcycle_on(riding_plan(now, **given), day=day, now=now, units=units)


# --- Laundry ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("wet", "expected"),
    [
        # Dry from 10:00 until 18:00.
        ([(7, 10), (18, 24)], "Start between 10:00 and 14:00 · Dry"),
        # Under way: what has passed is not named.
        ([(17, 24)], "Start by 13:00 · Dry"),
        # Exactly four hours, and an hour less.
        ([(7, 10), (14, 24)], "Start at 10:00 · Dry"),
        ([(7, 10), (13, 24)], None),
        ([(7, 24)], None),
    ],
)
def test_laundry_names_when_to_start(
    wet: list[tuple[int, int]], expected: str | None
) -> None:
    assert laundry(**hours(*wet, **RAIN)) == expected


def test_laundry_time_under_way_ends_when_too_little_is_left() -> None:
    wet = hours((17, 24), **RAIN)
    at = lambda hour, minute: MORNING + timedelta(hours=hour - 7, minutes=minute)  # noqa: E731
    assert laundry(now=at(12, 59), **wet) == "Start by 13:00 · Dry"
    assert laundry(now=at(13, 0), **wet) == "Start by 13:00 · Dry"
    assert laundry(now=at(13, 1), **wet) is None


def test_favourable_time_is_found_inside_a_less_favourable_one() -> None:
    """The earliest and the best time of the forecast do not name it."""
    changed = hours((7, 11), (17, 24), **HUMID)
    laundry_plan = planned(forecast(**changed), NOW)
    plan = laundry_plan.plan
    assert plan is not None
    assert plan.earliest is not None
    assert plan.earliest.level is Level.LESS_FAVOURABLE
    assert plan.best is not None
    assert plan.best.start.astimezone(BRUSSELS).date() == TOMORROW

    said = laundry_on(laundry_plan, day=TODAY, now=NOW)
    assert said == "Start between 11:00 and 13:00 · Dry"


def test_less_favourable_laundry_is_told_with_its_two_main_reasons() -> None:
    changed = hours((7, 24), humidity=70, windSpeed=1.0, solarRadiation=50)
    assert laundry(**changed) == "Start by 18:00 · Not ideal: humid, little wind"
    risk = hours((7, 24), precipitationProbability=30)
    assert laundry(**risk) == "Start by 18:00 · Not ideal: rain risk"
    smoke = hours((7, 24), icon="50d", conditionId=711)
    assert laundry(**smoke) == "Start by 18:00 · Not ideal: smoke"


def test_missing_checks_are_told_whatever_the_level() -> None:
    changed = hours((7, 24), solarRadiation=None)
    assert laundry(**changed) == "Start by 18:00 · Dry · Sun unchecked"
    changed = hours((7, 24), solarRadiation=None, dewPoint=None, humidity=70)
    assert laundry(**changed) == (
        "Start by 18:00 · Not ideal: humid · Dew point, sun unchecked"
    )
    # Only what is missing in the hours that are named.
    changed = hours((18, 24), solarRadiation=None, **RAIN)
    assert laundry(**changed) == "Start by 14:00 · Dry"


def test_missing_needed_data_is_no_good_time() -> None:
    assert laundry(**hours((7, 24), windSpeed=None)) is None
    changed = hours((7, 12), windSpeed=None)
    assert laundry(**changed) == "Start between 12:00 and 18:00 · Dry"


def test_a_trace_of_rain_is_not_called_dry() -> None:
    assert laundry(**hours((7, 24), precipitationAmount=0.05)) == (
        "Start by 18:00 · Low rain risk"
    )


# --- Riding -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("wet", "expected"),
    [
        ([(18, 24)], "Until 18:00 · Gusts up to 22 km/h"),
        # Rain counts for three hours after it.
        ([(7, 8), (18, 24)], "11:00–18:00 · Gusts up to 22 km/h"),  # noqa: RUF001
        (
            [(7, 8), (13, 14), (20, 24)],
            "11:00–13:00 and 17:00–20:00 · Gusts up to 22 km/h",  # noqa: RUF001
        ),
        ([(10, 11), (20, 24)], "Until 10:00, then 14:00–20:00 · Gusts up to 22 km/h"),  # noqa: RUF001
        ([(7, 24)], None),
    ],
)
def test_riding_names_up_to_two_times(
    wet: list[tuple[int, int]], expected: str | None
) -> None:
    assert riding(**hours(*wet, **RAIN)) == expected


def test_riding_is_silent_when_only_less_favourable() -> None:
    changed = hours((7, 24), temperature=7, feelsLike=5)
    plan = riding_plan(**changed).plan
    assert plan is not None
    windows = windows_on(plan, TODAY, now=NOW, zone=BRUSSELS)
    assert [window.level for window in windows] == [Level.LESS_FAVOURABLE]
    assert riding(**changed) is None


def test_riding_names_the_strongest_gust_of_its_hours_alone() -> None:
    changed = hours((7, 9), windGusts=20) | hours((15, 16), windGusts=11)
    assert riding(**changed) == "09:00–22:00 · Gusts up to 40 km/h"  # noqa: RUF001
    units = Units(wind_speed="mph", temperature="°F")
    assert riding(units=units, **changed) == "09:00–22:00 · Gusts up to 25 mph"  # noqa: RUF001


def test_riding_tells_what_is_not_known() -> None:
    changed = hours((7, 24), windGusts=None, windSpeed=8)
    assert riding(**changed) == "Until 22:00 · Wind up to 29 km/h, gusts unknown"
    assert riding(air=False, **hours((7, 24), visibility=None)) == (
        "Until 22:00 · Gusts up to 22 km/h · Visibility, air quality unchecked"
    )
    assert riding(**hours((7, 24), precipitationProbability=25)) == (
        "Until 22:00 · Low rain risk · Gusts up to 22 km/h"
    )


def test_nothing_says_that_a_road_or_a_ride_is_safe() -> None:
    said = [riding(**hours(wet, **RAIN)) for wet in ((7, 8), (12, 13), (20, 24))]
    for text in filter(None, said):
        assert not {"dry", "safe", "road"} & set(text.lower().split())


# --- Days ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("clock", "today", "tomorrow"),
    [
        ((7, 20), "Start by 14:00 · Dry", "Start between 08:00 and 18:00 · Dry"),
        ((13, 30), "Start by 14:00 · Dry", "Start between 08:00 and 18:00 · Dry"),
        ((20, 0), None, "Start between 08:00 and 18:00 · Dry"),
        ((23, 59), None, "Start between 08:00 and 18:00 · Dry"),
    ],
)
def test_today_and_tomorrow_at_any_time_of_the_day(
    clock: tuple[int, int], today: str | None, tomorrow: str
) -> None:
    changed = hours((18, 32), **RAIN)
    now = MORNING + timedelta(hours=clock[0] - 7, minutes=clock[1])
    assert laundry(TODAY, now, **changed) == today
    assert laundry(TOMORROW, now, **changed) == tomorrow


def test_no_forecast_has_no_times() -> None:
    assert laundry_on(planned(None), day=TODAY, now=NOW) is None
    assert motorcycle_on(MotorcyclePlan(), day=TODAY, now=NOW) is None
    late = NOW + timedelta(hours=6, minutes=1)
    old = planned(forecast(), late, received=NOW)
    assert laundry_on(old, day=TODAY, now=late) is None


@pytest.mark.parametrize(
    ("zone", "minutes", "expected"),
    [
        # Forecast hours of UTC begin at half or a quarter past there.
        ("Asia/Kolkata", 330, "Start between 06:30 and 18:30 · Dry"),
        ("Asia/Kathmandu", 345, "Start between 06:45 and 18:45 · Dry"),
        ("Pacific/Kiritimati", 840, "Start between 06:00 and 18:00 · Dry"),
        ("America/St_Johns", -210, "Start between 06:30 and 18:30 · Dry"),
    ],
)
def test_days_are_those_of_the_location(zone: str, minutes: int, expected: str) -> None:
    now = datetime(2026, 11, 15, 12, tzinfo=UTC)
    data = forecast(now, zone=zone, offset=minutes * 60)
    data["daylight"] = [
        {**sun(TODAY), "polar": "midnight-sun", "sunrise": None, "sunset": None}
        | {"date": (TODAY + timedelta(days=ahead)).isoformat()}
        for ahead in range(-1, 5)
    ]
    plan = planned(data, now)
    tomorrow = now.astimezone(ZoneInfo(zone)).date() + timedelta(days=1)
    assert laundry_on(plan, day=tomorrow, now=now) == expected


@pytest.mark.parametrize(
    ("change", "offset"), [(date(2027, 3, 28), 3600), (date(2027, 10, 31), 7200)]
)
def test_the_day_the_clocks_change(change: date, offset: int) -> None:
    now = datetime.combine(change, datetime.min.time(), BRUSSELS).astimezone(UTC)
    data = forecast(now, offset=offset)
    data["daylight"] = [
        sun(change + timedelta(days=ahead), "00:01", "23:00") for ahead in range(3)
    ]
    plan = planned(data, now)
    for ahead in (0, 1):
        said = laundry_on(plan, day=change + timedelta(days=ahead), now=now)
        assert said == "Start between 06:00 and 18:00 · Dry"
