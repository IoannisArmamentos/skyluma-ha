"""The same forecasts, judged here and by the SkyLuma web application.

The fixture holds generated forecasts with what the application's own
activity engine answered for laundry with its default settings: every hour's
level, findings and gaps, and the suggested times. It was made by running
that engine, at the revision the fixture names, and is never made from the
code under test. Everything it holds must come out the same here.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from custom_components.skyluma.activities import Level

from .parity import ours, planned, theirs, weather_types

FIXTURE = Path(__file__).parent.parent / "fixtures" / "activities"
CASES: list[dict[str, Any]] = json.loads(
    (FIXTURE / "laundry_parity.json").read_text(encoding="utf-8")
)["cases"]


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["name"])
def test_plan_is_the_applications(case: dict[str, Any]) -> None:
    plan, now = planned(case)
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


@pytest.mark.parametrize("case", CASES, ids=lambda case: case["name"])
def test_starting_now_is_the_applications_time_under_way(case: dict[str, Any]) -> None:
    """A time the application offers from now on is what starting now is rated."""
    plan, now = planned(case)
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
    elif not case["expected"]["windows"]:
        # Nothing is offered at all, so nothing can be started now.
        assert plan.start.level in (Level.UNFAVOURABLE, Level.UNKNOWN)
