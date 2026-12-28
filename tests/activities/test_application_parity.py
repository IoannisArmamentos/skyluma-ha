"""The same forecasts, judged here and by the SkyLuma web application.

The fixtures hold generated forecasts with what the application's own
activity engine answered for an activity with its default settings: every hour's
level, findings and gaps, and the suggested times. They were made by running
that engine, at the revision each names, and are never made from the
code under test. Everything they hold must come out the same here.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from custom_components.skyluma.activities import Level

from .parity import ours, planned, theirs, weather_types

FIXTURE = Path(__file__).parent.parent / "fixtures" / "activities"


def cases(activity: str) -> list[dict[str, Any]]:
    """Return the cases of an activity."""
    held = json.loads((FIXTURE / f"{activity}_parity.json").read_text("utf-8"))
    found: list[dict[str, Any]] = held["cases"]
    return found


CASES = cases("laundry")
RIDES = cases("motorcycle")
BOTH = [
    pytest.param(activity, case, id=f"{activity}-{case['name']}")
    for activity, held in (("laundry", CASES), ("motorcycle", RIDES))
    for case in held
]


@pytest.mark.parametrize(("activity", "case"), BOTH)
def test_plan_is_the_applications(activity: str, case: dict[str, Any]) -> None:
    plan, now = planned(case, activity)
    mine, their = ours(plan, now), theirs(case["expected"])
    for part, expected in their.items():
        assert mine[part] == expected, part
    assert weather_types(case, case["expected"]) == []


def test_fixture_reaches_every_rule() -> None:
    hours = [hour for case in CASES for hour in case["expected"]["hours"]]
    assert {hour["level"] for hour in hours} == {
        "favourable",
        "less-favourable",
        "unfavourable",
        "unknown",
    }
    assert {finding["kind"] for hour in hours for finding in hour["findings"]} == {
        "ash",
        "calm",
        "cold-air",
        "dark",
        "dust",
        "freezing-air",
        "freezing-precipitation",
        "gusts",
        "humidity",
        "low-sun",
        "near-dew",
        "rain",
        "smoke",
        "snow",
        "squall",
        "thunderstorm",
        "tornado",
        "wind",
    }
    assert {name for hour in hours for name in hour["unchecked"]} == {
        "condition",
        "gusts",
        "dew-point",
        "radiation",
        "daylight",
    }
    assert {name for hour in hours for name in hour["missing"]} == {
        "temperature",
        "precipitation",
        "wind",
        "humidity",
    }
    windows = [window for case in CASES for window in case["expected"]["windows"]]
    assert {window["level"] for window in windows} == {
        "favourable",
        "less-favourable",
    }
    assert any(case["expected"]["limiting"] for case in CASES)


def test_riding_fixture_reaches_every_rule() -> None:
    hours = [hour for case in RIDES for hour in case["expected"]["hours"]]
    found = {
        (finding["kind"], finding["level"])
        for hour in hours
        for finding in hour["findings"]
    }
    both = {"air", "gusts", "rain", "visibility"}
    less = {"cold-air", "dark", "dust", "fog", "heat", "ice", "smoke", "squall"}
    grave = {"ash", "freezing-precipitation", "frostbite", "snow", "thunderstorm"}
    assert found == {
        *((kind, "unfavourable") for kind in {*both, *grave, "tornado"}),
        *((kind, "less-favourable") for kind in {*both, *less, "wet-road"}),
    }
    assert {name for hour in hours for name in hour["unchecked"]} == {
        "condition",
        "gusts",
        "visibility",
        "air",
        "recent-rain",
        "daylight",
    }
    assert {name for hour in hours for name in hour["missing"]} == {
        "temperature",
        "precipitation",
        "wind",
    }


def test_riding_fixture_leaves_out_the_one_rule_that_differs() -> None:
    """No sustained wind reaches a limit that the gust of its hour does not."""
    for case in RIDES:
        for hour in case["weather"]["hourly"]:
            wind, gusts = hour["windSpeed"], hour["windGusts"]
            assert wind is None or wind < 14 or (gusts is not None and gusts >= wind)


@pytest.mark.parametrize(("activity", "case"), BOTH)
def test_starting_now_is_the_applications_time_under_way(
    activity: str, case: dict[str, Any]
) -> None:
    """A time the application offers from now on is what starting now is rated."""
    plan, now = planned(case, activity)
    under_way = [
        window
        for window in theirs(case["expected"])["windows"]
        if window is not None and window["start"] == now
    ]
    if under_way:
        best = min(
            (Level(window["level"]) for window in under_way),
            key=[Level.FAVOURABLE, Level.LESS_FAVOURABLE].index,
        )
        assert plan.start.level is best
    elif activity == "laundry" and not case["expected"]["windows"]:
        # Nothing is offered at all, so nothing can be started now.
        assert plan.start.level in (Level.UNFAVOURABLE, Level.UNKNOWN)
