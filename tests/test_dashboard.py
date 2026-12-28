"""The views of docs/dashboard.md: which advice is shown when, and in which colour."""

from collections import Counter
import io
from pathlib import Path
import re
from typing import Any

from homeassistant.util import yaml as yaml_util
import pytest

from custom_components.skyluma.activities import Level
from custom_components.skyluma.adaptation import FeedbackStatus
from custom_components.skyluma.decision import Verdict

from .inventory import ACTIVITY_ENTITY_IDS, EARLIER_ENTITY_IDS, ENABLED_READINGS

PAGE = Path(__file__).parents[1] / "docs" / "dashboard.md"
RECOMMENDATION = "sensor.skyluma_home_ventilation_recommendation"
LAUNDRY = "sensor.skyluma_home_laundry_drying"
RIDING = "sensor.skyluma_home_motorcycle_riding"
FEEDBACK = "sensor.skyluma_home_feedback"
TOO_COLD = "button.skyluma_home_too_cold"
GREEN, RED, AMBER = "#2e9e4f", "#db4437", "#d98200"
BLUE, GREY = "#0288d1", "#8a8a8a"


def views() -> list[dict[str, Any]]:
    """Return the main view and the details as they are pasted."""
    blocks = re.findall(r"```yaml\n(.*?)```", PAGE.read_text(), re.DOTALL)
    return [yaml_util.parse_yaml(io.StringIO(block)) for block in blocks]


def tiles(view: dict[str, Any], entity_id: str) -> list[dict[str, Any]]:
    """Return the tiles of an entity."""
    return [
        card
        for section in view["sections"]
        for card in section["cards"]
        if card["type"] == "tile" and card["entity"] == entity_id
    ]


def states(tile: dict[str, Any]) -> list[str]:
    """Return the states the tile is shown in."""
    (condition,) = tile["visibility"]
    shown = condition["state"]
    return [shown] if isinstance(shown, str) else list(shown)


@pytest.mark.parametrize(
    ("entity_id", "colours"),
    [
        (
            RECOMMENDATION,
            {
                Verdict.VENTILATE: GREEN,
                Verdict.DO_NOT_VENTILATE: RED,
                Verdict.NO_RECOMMENDATION: AMBER,
                Verdict.NO_ACTION_NEEDED: BLUE,
                Verdict.INSUFFICIENT_DATA: GREY,
                "unknown": GREY,
                "unavailable": GREY,
            },
        ),
        *(
            (
                activity,
                {
                    Level.FAVOURABLE: GREEN,
                    Level.UNFAVOURABLE: RED,
                    Level.LESS_FAVOURABLE: AMBER,
                    Level.UNKNOWN: GREY,
                    "unavailable": GREY,
                },
            )
            for activity in (LAUNDRY, RIDING)
        ),
    ],
)
def test_every_state_of_an_advice_has_one_tile(
    entity_id: str, colours: dict[str, str]
) -> None:
    main, details = views()
    shown = tiles(main, entity_id)

    assert Counter(state for tile in shown for state in states(tile)) == Counter(
        dict.fromkeys(colours, 1)
    )
    for tile in shown:
        assert {colours[state] for state in states(tile)} == {tile["color"]}
        assert tile["state_content"] == "summary"
        assert tile["tap_action"]["navigation_path"] == details["path"]


def test_too_cold_is_offered_only_while_it_can_be_rated() -> None:
    for view in views():
        (now,) = tiles(view, TOO_COLD)
        (earlier,) = tiles(view, FEEDBACK)
        assert states(now) == [FeedbackStatus.ACTIVE]
        assert states(earlier) == [FeedbackStatus.PREVIOUS]
        # About an earlier recommendation, and it says so.
        assert earlier["name"] == "Last time was too cold"
        for tile in (now, earlier):
            assert tile["visibility"][0]["entity"] == FEEDBACK
            assert tile["tap_action"]["perform_action"] == "button.press"
            assert tile["tap_action"]["target"] == {"entity_id": TOO_COLD}


def test_explanations_and_limits_are_only_in_the_details() -> None:
    main, details = (str(view) for view in views())
    for word in ("explanation", "threshold", "ratings_needed", "recommended_at"):
        assert word not in main
        assert word in details


def test_details_leave_what_the_heat_can_change_to_the_explanation() -> None:
    """It names the heat outside, and a room that could not be checked."""
    _, details = (str(view) for view in views())

    assert "'do_not_ventilate':" in details
    assert "'no_recommendation':" not in details
    assert "'ventilate':" not in details


def test_only_entities_that_are_enabled_from_the_start() -> None:
    enabled = (
        EARLIER_ENTITY_IDS
        | ACTIVITY_ENTITY_IDS
        | {f"sensor.skyluma_home_{name}" for name in ENABLED_READINGS.values()}
    )
    named = set(
        re.findall(r"\b(?:sensor|button|weather)\.skyluma_home\w*", str(views()))
    )
    assert named <= enabled
    assert len(named) == 20
    assert "The views name twenty entities" in PAGE.read_text()


def test_details_say_that_riding_is_judged_by_the_weather_only() -> None:
    main, details = (str(view) for view in views())
    assert "Weather only: the state of the road" in details
    assert "Weather only" not in main
    for view in (main, details):
        assert "safe" not in view.lower()
