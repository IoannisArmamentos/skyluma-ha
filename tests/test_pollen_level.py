"""Tests for the pollen level of a day: one level from five, or none at all.

The level is the highest of alder, birch, grass, mugwort and ragweed. It is
only told when that is certain: from all five, or from a "very high" that
nothing can exceed. A level that is no level, and a level that is not there,
are told apart from each other and from a place without a pollen forecast.
"""

from typing import Any

from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.readings import Reading, ValueStatus

from .conftest import setup_integration
from .inventory import reading_id
from .test_readings import answers, read
from .test_weather import Server
from .weather_data import POLLEN, without_pollen

REQUIRED = ("alder", "birch", "grass", "mugwort", "ragweed")
REPORTED = ValueStatus.REPORTED
NOT_REPORTED = ValueStatus.NOT_REPORTED
INVALID = ValueStatus.INVALID
NOT_SUPPORTED = ValueStatus.NOT_SUPPORTED

# Every one of the five, none of them the highest there is.
COMPLETE = {
    "alder": "low",
    "birch": "high",
    "grass": "none",
    "mugwort": "low",
    "ragweed": "moderate",
}
ALL_NONE = dict.fromkeys(REQUIRED, "none")
# What can stand in the place of a level without being one.
NO_LEVELS = ["extreme", "", "HIGH", "very_high", " high", 3, 3.5, True, [], {"a": 1}]
# What can stand in the place of the levels of a day without being them.
NO_OBJECTS = ["high", 5, 2.5, True, [], ["high"]]


def levels_read(
    levels: Any, *, unsupported: bool = False, left_out: bool = False
) -> dict[str, Reading]:
    """Return the readings of answers whose every day has these levels."""
    weather, environment = answers()
    if unsupported:
        without_pollen(environment)
    for day in environment["daily"]:
        day["pollenLevel"] = levels
        if left_out:
            del day["pollenLevel"]
    return dict(read(weather, environment).values)


def told(reading: Reading) -> tuple[ValueStatus, Any]:
    return reading.status, reading.value


def expected_details(levels: dict[str, Any]) -> dict[str, str | None]:
    """Return what the level sensor says of each type: only what is a level."""
    known = {"none", "low", "moderate", "high", "very-high"}
    return {
        kind: (
            levels[kind].replace("-", "_")
            if isinstance(levels.get(kind), str) and levels[kind] in known
            else None
        )
        for kind in REQUIRED
    }


# --- All five ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("levels", "expected"),
    [
        (COMPLETE, "high"),
        (ALL_NONE, "none"),
        ({**ALL_NONE, "ragweed": "low"}, "low"),
        ({**ALL_NONE, "mugwort": "moderate"}, "moderate"),
        ({**COMPLETE, "grass": "very-high"}, "very_high"),
        (dict.fromkeys(REQUIRED, "very-high"), "very_high"),
    ],
)
def test_all_five_give_the_highest(levels: dict[str, Any], expected: str) -> None:
    reading = levels_read(levels)["pollen_level"]

    assert told(reading) == (REPORTED, expected)
    assert dict(reading.details) == expected_details(levels)


@pytest.mark.parametrize("unsupported", [False, True])
def test_all_five_are_told_whatever_the_answer_says_of_its_coverage(
    unsupported: bool,
) -> None:
    reading = levels_read(COMPLETE, unsupported=unsupported)["pollen_level"]

    assert told(reading) == (REPORTED, "high")


# --- Olive and types there may be one day ----------------------------------------


@pytest.mark.parametrize(
    "olive", ["very-high", "none", "extreme", 7, None, [], "left out"], ids=repr
)
@pytest.mark.parametrize("levels", [COMPLETE, ALL_NONE], ids=["mixed", "none"])
def test_olive_never_counts(levels: dict[str, Any], olive: Any) -> None:
    given = {**levels, "olive": olive}
    if olive == "left out":
        del given["olive"]

    readings = levels_read(given)

    assert told(readings["pollen_level"]) == told(levels_read(levels)["pollen_level"])
    assert "olive" not in dict(readings["pollen_level"].details)
    assert dict(readings["pollen_olive"].details) == {}
    assert told(readings["pollen_olive"]) == (REPORTED, POLLEN["olive"])


@pytest.mark.parametrize("level", ["very-high", "none", "extreme", 7, None], ids=repr)
def test_type_that_is_not_one_of_the_five_never_counts(level: Any) -> None:
    reading = levels_read({**COMPLETE, "cypress": level})["pollen_level"]

    assert told(reading) == (REPORTED, "high")
    assert "cypress" not in dict(reading.details)


def test_types_that_do_not_count_do_not_complete_the_five() -> None:
    levels = {"alder": "low", "olive": "low", "cypress": "low", "hazel": "none"}

    assert told(levels_read(levels)["pollen_level"]) == (NOT_REPORTED, None)


# --- A level that is not there ---------------------------------------------------


@pytest.mark.parametrize("missing", REQUIRED)
@pytest.mark.parametrize("how", ["null", "left out"])
def test_one_level_that_is_not_there_leaves_the_level_open(
    missing: str, how: str
) -> None:
    levels: dict[str, Any] = {**COMPLETE, missing: None}
    if how == "left out":
        del levels[missing]
    if missing == "birch":
        # Not the highest of the rest by chance: any one of them could be.
        levels["ragweed"] = "high"

    readings = levels_read(levels)

    assert told(readings["pollen_level"]) == (NOT_REPORTED, None)
    # What is known of each type is still told.
    assert dict(readings["pollen_level"].details) == expected_details(levels)
    for kind in REQUIRED:
        assert dict(readings[f"pollen_{kind}"].details) == {
            "level": expected_details(levels)[kind]
        }
        assert told(readings[f"pollen_{kind}"]) == (REPORTED, POLLEN[kind])


@pytest.mark.parametrize("known", REQUIRED)
@pytest.mark.parametrize("level", ["none", "low", "moderate", "high"])
def test_one_level_alone_is_not_the_level_of_the_day(known: str, level: str) -> None:
    reading = levels_read({known: level})["pollen_level"]

    # Least of all "none": four types are not known to have none.
    assert told(reading) == (NOT_REPORTED, None)
    assert dict(reading.details) == expected_details({known: level})


@pytest.mark.parametrize("known", range(5))
def test_none_is_never_told_from_fewer_than_five(known: int) -> None:
    levels = dict.fromkeys(REQUIRED[:known], "none")

    assert told(levels_read(levels)["pollen_level"]) == (NOT_REPORTED, None)


@pytest.mark.parametrize("levels", [None, {}, dict.fromkeys(REQUIRED)], ids=repr)
def test_no_level_at_all_is_not_reported(levels: Any) -> None:
    assert told(levels_read(levels)["pollen_level"]) == (NOT_REPORTED, None)


def test_levels_left_out_of_the_day_are_not_reported() -> None:
    assert told(levels_read(None, left_out=True)["pollen_level"]) == (
        NOT_REPORTED,
        None,
    )


# --- The highest there is --------------------------------------------------------


@pytest.mark.parametrize("highest", REQUIRED)
@pytest.mark.parametrize("others", [None, "left out", "extreme", 7, "low"], ids=repr)
def test_very_high_is_the_level_whatever_the_others_are(
    highest: str, others: Any
) -> None:
    levels: dict[str, Any] = dict.fromkeys(REQUIRED, others)
    if others == "left out":
        levels = {}
    levels[highest] = "very-high"

    reading = levels_read(levels)["pollen_level"]

    assert told(reading) == (REPORTED, "very_high")
    assert dict(reading.details) == expected_details(levels)


def test_very_high_is_told_where_the_answer_says_it_has_no_pollen() -> None:
    reading = levels_read({"grass": "very-high"}, unsupported=True)["pollen_level"]

    assert told(reading) == (REPORTED, "very_high")


# --- A level that is no level ----------------------------------------------------


@pytest.mark.parametrize("spoiled", REQUIRED)
@pytest.mark.parametrize("level", NO_LEVELS, ids=repr)
def test_one_level_that_is_none_makes_the_level_invalid(
    spoiled: str, level: Any
) -> None:
    levels = {**COMPLETE, spoiled: level}

    readings = levels_read(levels)

    assert told(readings["pollen_level"]) == (INVALID, None)
    assert dict(readings["pollen_level"].details) == expected_details(levels)
    # The grains of the hour are another member and are what they were.
    assert told(readings[f"pollen_{spoiled}"]) == (REPORTED, POLLEN[spoiled])
    assert dict(readings[f"pollen_{spoiled}"].details) == {"level": None}


@pytest.mark.parametrize("level", NO_LEVELS, ids=repr)
def test_invalid_comes_before_not_reported(level: Any) -> None:
    # One is no level, three are not there, one is known.
    levels = {"alder": level, "birch": "low", "grass": None}

    assert told(levels_read(levels)["pollen_level"]) == (INVALID, None)


@pytest.mark.parametrize("level", NO_LEVELS, ids=repr)
def test_every_level_that_is_none_is_invalid_and_not_left_out(level: Any) -> None:
    reading = levels_read(dict.fromkeys(REQUIRED, level))["pollen_level"]

    assert told(reading) == (INVALID, None)
    assert dict(reading.details) == dict.fromkeys(REQUIRED)


@pytest.mark.parametrize("levels", NO_OBJECTS, ids=repr)
@pytest.mark.parametrize("unsupported", [False, True])
def test_levels_that_are_no_object_are_invalid(levels: Any, unsupported: bool) -> None:
    readings = levels_read(levels, unsupported=unsupported)

    assert told(readings["pollen_level"]) == (INVALID, None)
    assert dict(readings["pollen_level"].details) == dict.fromkeys(REQUIRED)
    for kind in REQUIRED:
        assert dict(readings[f"pollen_{kind}"].details) == {"level": None}


# --- A place without a pollen forecast -------------------------------------------


@pytest.mark.parametrize("levels", [None, {}, dict.fromkeys(REQUIRED)], ids=repr)
def test_no_level_where_the_answer_has_no_pollen_is_not_supported(levels: Any) -> None:
    reading = levels_read(levels, unsupported=True)["pollen_level"]

    assert told(reading) == (NOT_SUPPORTED, None)
    assert reading.usable


def test_levels_left_out_where_the_answer_has_no_pollen_are_not_supported() -> None:
    reading = levels_read(None, unsupported=True, left_out=True)["pollen_level"]

    assert told(reading) == (NOT_SUPPORTED, None)


@pytest.mark.parametrize("level", ["none", "low", "moderate", "high"])
def test_some_levels_where_the_answer_has_no_pollen_are_not_reported(
    level: str,
) -> None:
    # There is data after all, so this is no place without any; but it is
    # not enough to tell the level of the day.
    reading = levels_read({"birch": level}, unsupported=True)["pollen_level"]

    assert told(reading) == (NOT_REPORTED, None)
    assert dict(reading.details) == expected_details({"birch": level})


@pytest.mark.parametrize("level", NO_LEVELS, ids=repr)
def test_level_that_is_none_where_the_answer_has_no_pollen_is_invalid(
    level: Any,
) -> None:
    reading = levels_read({"birch": level}, unsupported=True)["pollen_level"]

    assert told(reading) == (INVALID, None)


# --- In Home Assistant -----------------------------------------------------------


@pytest.fixture
def server(aioclient_mock: AiohttpClientMocker) -> Server:
    """Return a server with full answers from 12:00."""
    return Server(aioclient_mock)


@pytest.mark.usefixtures("recorded_time", "entity_registry_enabled_by_default")
@pytest.mark.parametrize(
    ("levels", "state", "status"),
    [
        (COMPLETE, "high", "reported"),
        (ALL_NONE, "none", "reported"),
        ({**COMPLETE, "grass": None}, STATE_UNKNOWN, "not_reported"),
        ({"grass": "none"}, STATE_UNKNOWN, "not_reported"),
        ({**COMPLETE, "grass": "extreme"}, STATE_UNKNOWN, "invalid"),
        ({**COMPLETE, "grass": 4}, STATE_UNKNOWN, "invalid"),
        ("high", STATE_UNKNOWN, "invalid"),
        ({"grass": "very-high", "birch": "extreme"}, "very_high", "reported"),
    ],
    ids=repr,
)
async def test_level_sensor_tells_the_cases_apart(
    hass: HomeAssistant,
    server: Server,
    mock_config_entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
    levels: Any,
    state: str,
    status: str,
) -> None:
    assert server.environment is not None
    for day in server.environment["daily"]:
        day["pollenLevel"] = levels
    server.serve()

    await setup_integration(hass, mock_config_entry)

    level = hass.states.get(reading_id("pollen_level"))
    assert level is not None
    assert (level.state, level.attributes["value_status"]) == (state, status)
    expected = expected_details(levels if isinstance(levels, dict) else {})
    assert {kind: level.attributes[kind] for kind in REQUIRED} == expected
    # The grains of each type are told as before, whatever its level is.
    birch = hass.states.get(reading_id("pollen_birch"))
    assert birch is not None
    assert (birch.state, birch.attributes["value_status"]) == ("120.0", "reported")
    assert birch.attributes["level"] == expected["birch"]
    # A level is nothing the service is judged by.
    status_sensor = hass.states.get("sensor.skyluma_home_service_status")
    assert status_sensor is not None
    assert status_sensor.state == "operational"
    assert "ERROR" not in caplog.text
    assert "Traceback" not in caplog.text
