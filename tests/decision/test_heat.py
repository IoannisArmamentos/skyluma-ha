"""Tests for the heat outside, which holds advice to ventilate back."""

from dataclasses import replace
from datetime import timedelta
from itertools import product
from typing import Any

import pytest

from custom_components.skyluma.context import Measurement, Quantity, Reason, Status
from custom_components.skyluma.decision import (
    FAHRENHEIT,
    Airing,
    Decision,
    ReasonCode,
    VentilationThresholds,
    Verdict,
    evaluate_ventilation,
    explain,
    summarize_decision,
)

from .conftest import NOW, fresh, snapshot, unusable

VENTILATE = Verdict.VENTILATE
AVOID = Verdict.DO_NOT_VENTILATE
NO_ADVICE = Verdict.NO_RECOMMENDATION
FINE = Verdict.NO_ACTION_NEEDED
UNKNOWN = Verdict.INSUFFICIENT_DATA

FOR_PM25 = Airing(for_humidity=False)
FOR_HUMIDITY = Airing(for_humidity=True)
INTERRUPTED = Airing(for_humidity=False, interrupted=True)
SILENT = unusable(Quantity.TEMPERATURE, Status.MISSING, Reason.UNAVAILABLE)


def last_reading(value: float) -> Measurement:
    return Measurement(
        quantity=Quantity.TEMPERATURE,
        status=Status.STALE,
        source=SILENT.source,
        reason=Reason.TOO_OLD,
        value=value,
        measured_at=NOW - timedelta(minutes=50),
    )


def judge(
    outside: float,
    *,
    room: float | Measurement | None = None,
    last: float | None = None,
    airing: Airing | None = None,
    limit: float | None = 60,
    learned: float = 0.0,
    **given: Any,
) -> Decision:
    """Judge high indoor PM2.5 with clean, dry air outside unless told otherwise."""
    values: dict[str, Any] = {
        "indoor": 40,
        "outdoor": 8,
        "indoor_humidity": 50,
        "outdoor_humidity": 10,
    }
    return evaluate_ventilation(
        snapshot(
            temperature=outside,
            indoor_temperature=SILENT if room is None else room,
            **values | given,
        ),
        VentilationThresholds(
            indoor_humidity=limit, outdoor_temperature_adjustment=learned
        ),
        airing=airing,
        last_indoor_temperature=None if last is None else last_reading(last),
    )


# When it is too hot


@pytest.mark.parametrize(
    ("room", "outside", "begins", "goes_on"),
    [
        # From 30 °C, when 5 °C hotter; ends from 31 °C, when 6 °C hotter.
        (22, 29.9, True, True),
        (22, 30.0, False, True),
        (22, 30.9, False, True),
        (22, 31.0, False, False),
        (27, 31.9, True, True),
        (27, 32.0, False, True),
        (27, 32.9, False, True),
        (27, 33.0, False, False),
        # From 35 °C, when hotter at all; ends from 36 °C, when over 1 °C hotter.
        (34.8, 34.9, True, True),
        (34.8, 35.0, False, True),
        (35.0, 35.0, True, True),
        (34.8, 35.9, False, True),
        (34.8, 36.0, False, False),
        (35.0, 36.0, False, True),
        (35.0, 36.1, False, False),
        # What was reported, and what the review found.
        (25, 42, False, False),
        (36, 40, False, False),
        (39, 43, False, False),
        # It is cooler outside than in an overheated room.
        (39, 36, True, True),
        (45, 44, True, True),
    ],
)
def test_limits_with_a_present_reading(
    room: float, outside: float, begins: bool, goes_on: bool
) -> None:
    for airing, advised in ((None, begins), (FOR_PM25, goes_on)):
        verdict = judge(outside, room=room, airing=airing).verdict
        assert verdict is (VENTILATE if advised else NO_ADVICE)

        humid = judge(
            outside,
            room=room,
            indoor=8,
            indoor_humidity=70,
            airing=airing and FOR_HUMIDITY,
        )
        assert humid.verdict is (VENTILATE if advised else AVOID)


@pytest.mark.parametrize(
    ("outside", "airing", "verdict"),
    [
        (34.9, None, VENTILATE),
        (35.0, None, NO_ADVICE),
        (35.9, FOR_PM25, VENTILATE),
        (36.0, FOR_PM25, NO_ADVICE),
        (35.0, INTERRUPTED, NO_ADVICE),
        (34.9, INTERRUPTED, VENTILATE),
    ],
)
def test_limits_without_any_reading(
    outside: float, airing: Airing | None, verdict: Verdict
) -> None:
    assert judge(outside, airing=airing).verdict is verdict


@pytest.mark.parametrize(
    ("last", "outside", "airing", "verdict"),
    [
        # It restricts as a present one would.
        (25, 33, None, NO_ADVICE),
        (25, 30.9, FOR_PM25, VENTILATE),
        (25, 31.0, FOR_PM25, NO_ADVICE),
        (28.1, 33, None, VENTILATE),
        # It never lets advice begin from 35 °C on, however hot the room was.
        (32, 35, None, NO_ADVICE),
        (39, 35, None, NO_ADVICE),
        (39, 36, INTERRUPTED, NO_ADVICE),
        (39, 35.5, INTERRUPTED, NO_ADVICE),
        # Nor go on where it would have ended without a reading.
        (39, 35.9, FOR_PM25, VENTILATE),
        (39, 36.0, FOR_PM25, NO_ADVICE),
    ],
)
def test_limits_with_an_old_reading(
    last: float, outside: float, airing: Airing | None, verdict: Verdict
) -> None:
    assert judge(outside, last=last, airing=airing).verdict is verdict


def test_an_old_reading_is_never_more_permissive_than_none() -> None:
    temperatures = [value / 2 for value in range(40, 100)]
    for last, outside in product(temperatures, temperatures):
        for airing in (None, FOR_PM25, INTERRUPTED):
            if judge(outside, last=last, airing=airing).verdict is VENTILATE:
                assert judge(outside, airing=airing).verdict is VENTILATE


def aged(value: float, minutes: float = 15.1) -> Measurement:
    """Return a reading that still counts, but is not of the present."""
    measured_at = NOW - timedelta(minutes=minutes)
    return replace(fresh(Quantity.TEMPERATURE, value), measured_at=measured_at)


@pytest.mark.parametrize(
    ("minutes", "verdict"), [(0, VENTILATE), (15, VENTILATE), (15.1, NO_ADVICE)]
)
def test_only_a_present_reading_allows_advice_in_great_heat(
    minutes: float, verdict: Verdict
) -> None:
    assert judge(36, room=aged(39, minutes)).verdict is verdict


@pytest.mark.parametrize("minutes", [15.1, 60, 120])
def test_a_reading_that_still_counts_is_never_more_permissive_than_none(
    minutes: float,
) -> None:
    """It gives the very advice a remembered one gives."""
    temperatures = [value / 2 for value in range(50, 90)]
    for inside, outside in product(temperatures, temperatures):
        for airing in (None, FOR_PM25, INTERRUPTED):
            old = judge(outside, room=aged(inside, minutes), airing=airing)
            assert old.verdict is judge(outside, last=inside, airing=airing).verdict
            if old.verdict is VENTILATE:
                assert judge(outside, airing=airing).verdict is VENTILATE


def test_words_about_a_reading_that_is_not_of_the_present() -> None:
    unknown = judge(36, room=aged(39))
    assert "present temperature of the room is not known" in unknown.explanation
    assert "39" not in unknown.explanation

    cooler = judge(36, room=aged(25))
    assert "the room was at 25 °C at its last report" in cooler.explanation
    assert "hotter than the room" not in cooler.explanation


HUMID_ROOM = {"indoor": 8, "indoor_humidity": 70}


@pytest.mark.parametrize(
    ("outside", "airing", "verdict"),
    [
        # Below 35 °C the reading counts for two hours, as any other.
        (34, None, VENTILATE),
        (34, FOR_HUMIDITY, VENTILATE),
        # From there on nothing begins or goes on without a present one.
        (35, None, AVOID),
        (35, FOR_HUMIDITY, AVOID),
    ],
)
def test_humidity_in_great_heat_needs_a_present_reading(
    outside: float, airing: Airing | None, verdict: Verdict
) -> None:
    old = judge(outside, room=aged(39), airing=airing, **HUMID_ROOM)
    assert old.verdict is verdict
    assert old.heat_unchecked(for_humidity=False) is (verdict is AVOID)
    present = judge(outside, room=39, airing=airing, **HUMID_ROOM)
    assert present.verdict is VENTILATE


@pytest.mark.parametrize(
    "given",
    [
        # What else is known speaks against ventilating as well.
        {"outdoor": 20},
        {"outdoor_humidity": 95},
        # The room is known to be much cooler.
        {"room": aged(25), "indoor_humidity": 90},
    ],
)
def test_advice_against_humidity_ends_in_the_heat_when_more_is_known(
    given: dict[str, Any],
) -> None:
    decision = judge(36, airing=FOR_HUMIDITY, **{"room": aged(39)} | HUMID_ROOM | given)
    assert decision.verdict is not VENTILATE
    assert not decision.heat_unchecked(for_humidity=False)


@pytest.mark.parametrize("airing", [FOR_PM25, FOR_HUMIDITY, INTERRUPTED])
@pytest.mark.parametrize(
    ("room", "outside", "verdict"),
    [
        # A present reading keeps the limits of advice that goes on.
        (35, 35.9, VENTILATE),
        (35, 36.0, VENTILATE),
        (35, 36.1, AVOID),
        (39, 36.0, VENTILATE),
        (aged(39, 15), 35.9, VENTILATE),
        # From 35 °C on an older one does not keep it going.
        (aged(39), 34.9, VENTILATE),
        (aged(39), 35.0, AVOID),
        (aged(39), 35.9, AVOID),
        (aged(39), 36.0, AVOID),
        (aged(39, 120), 35.5, AVOID),
        # Without one the humidity is not known.
        (SILENT, 34.9, Verdict.NO_ACTION_NEEDED),
        (SILENT, 35.5, Verdict.NO_ACTION_NEEDED),
    ],
)
def test_humidity_left_as_the_reason_when_pm25_falls(
    airing: Airing, room: float | Measurement, outside: float, verdict: Verdict
) -> None:
    decision = judge(outside, room=room, last=39, airing=airing, **HUMID_ROOM)

    assert decision.verdict is verdict
    # What only an old reading holds back is interrupted and not ended.
    assert decision.heat_unchecked(for_humidity=False) is (
        verdict is AVOID and isinstance(room, Measurement)
    )


def test_state_of_a_silent_sensor_counts_only_while_it_is_remembered() -> None:
    old = last_reading(25)

    assert judge(33, room=old, last=25).verdict is NO_ADVICE
    assert judge(33, room=old).verdict is VENTILATE
    assert "not known" in judge(36, room=old).explanation


def test_present_reading_takes_the_place_of_the_last_one() -> None:
    assert judge(36, room=39, last=25).verdict is VENTILATE
    assert judge(36, room=25, last=39).verdict is NO_ADVICE


@pytest.mark.parametrize(
    ("given", "unchecked"),
    [
        ({"outside": 36, "last": 39}, True),
        ({"outside": 36, "last": 25}, False),
        ({"outside": 36, "last": 39, "outdoor": 20}, False),
        ({"outside": 36}, False),
        ({"outside": 36, "room": 35}, False),
        ({"outside": 33, "last": 32}, False),
    ],
)
def test_only_a_silent_sensor_leaves_the_heat_unchecked(
    given: dict[str, Any], unchecked: bool
) -> None:
    assert judge(**given).heat_unchecked(for_humidity=False) is unchecked


# What comes first


@pytest.mark.parametrize(
    ("given", "verdict", "reasons"),
    [
        ({"indoor": None, "limit": None}, UNKNOWN, ["indoor_pm25_missing"]),
        ({"outdoor": None}, UNKNOWN, ["outdoor_pm25_missing"]),
        ({"outdoor": 25}, AVOID, ["outdoor_pm25_high"]),
        (
            {},
            NO_ADVICE,
            ["indoor_pm25_elevated", "outdoor_temperature_too_high"],
        ),
        (
            {"outdoor": 20},
            NO_ADVICE,
            [
                "indoor_pm25_elevated",
                "outdoor_temperature_too_high",
                "outdoor_pm25_moderate",
            ],
        ),
        # PM2.5 decides where both are high.
        (
            {"indoor_humidity": 70},
            NO_ADVICE,
            ["indoor_pm25_elevated", "outdoor_temperature_too_high"],
        ),
        (
            {"indoor": 8, "indoor_humidity": 70},
            AVOID,
            ["outdoor_temperature_too_high", "indoor_humidity_high"],
        ),
        (
            {"indoor": 8, "indoor_humidity": 70, "outdoor": 20},
            AVOID,
            ["outdoor_temperature_too_high", "indoor_humidity_high"],
        ),
        (
            {"indoor": 8, "indoor_humidity": 70, "outdoor_humidity": 60},
            AVOID,
            ["outdoor_air_more_humid", "indoor_humidity_high"],
        ),
        # Heat alone is no reason for anything.
        (
            {"indoor": 8},
            FINE,
            ["indoor_pm25_acceptable", "indoor_humidity_acceptable"],
        ),
        ({"indoor": 8, "limit": None}, FINE, ["indoor_pm25_acceptable"]),
        # Advice that goes on below the limit it began at just ends.
        (
            {"indoor": 8, "indoor_humidity": 57, "airing": FOR_HUMIDITY},
            FINE,
            ["indoor_pm25_acceptable", "indoor_humidity_acceptable"],
        ),
    ],
)
def test_precedence_at_42_degrees(
    given: dict[str, Any], verdict: Verdict, reasons: list[str]
) -> None:
    decision = judge(42, room=25, **given)

    assert decision.verdict is verdict
    assert list(decision.reasons) == reasons


def test_high_pm25_is_a_recommendation_of_its_own() -> None:
    """What has begun because of humidity does not make room for it."""
    assert judge(35.5, room=35, airing=FOR_HUMIDITY).verdict is NO_ADVICE
    assert judge(35.5, room=35, airing=FOR_PM25).verdict is VENTILATE


def test_old_temperature_takes_no_part_in_the_humidity() -> None:
    decision = judge(20, last=25, indoor=8, indoor_humidity=70)

    assert decision.verdict is FINE
    assert decision.humidity_unchecked
    assert decision.indoor_absolute_humidity is None
    assert judge(20, last=25, indoor=None, indoor_humidity=70).verdict is UNKNOWN


def test_minimum_above_the_heat_leaves_only_a_hotter_room() -> None:
    assert judge(35.5, room=30, learned=24).verdict is AVOID
    assert judge(37, room=30, learned=24).verdict is NO_ADVICE
    assert judge(37, room=39, learned=24).verdict is VENTILATE


@pytest.mark.parametrize(
    ("room", "humidity", "outside", "outdoor_humidity", "for_pm25", "for_humidity"),
    [
        # Mediterranean heatwave without cooling, afternoon and evening.
        (31, 62, 38, 20, NO_ADVICE, AVOID),
        (31, 62, 28, 45, VENTILATE, VENTILATE),
        # Hot and dry, with and without cooling, and after sunset.
        (25, 62, 45, 8, NO_ADVICE, AVOID),
        (38, 62, 45, 8, NO_ADVICE, AVOID),
        (38, 62, 34, 12, VENTILATE, VENTILATE),
        # Humid tropics, with cooling and with open windows.
        (25, 62, 32, 70, NO_ADVICE, AVOID),
        (30.5, 78, 32, 70, VENTILATE, NO_ADVICE),
        # Temperate summer day, winter, and a cool cellar on a hot dry day.
        (23, 62, 27, 40, VENTILATE, VENTILATE),
        (21, 62, 2, 85, AVOID, AVOID),
        (18, 75, 31, 20, NO_ADVICE, AVOID),
    ],
)
def test_homes_around_the_world(
    room: float,
    humidity: float,
    outside: float,
    outdoor_humidity: float,
    for_pm25: Verdict,
    for_humidity: Verdict,
) -> None:
    air = {"indoor_humidity": humidity, "outdoor_humidity": outdoor_humidity}

    assert judge(outside, room=room, **air).verdict is for_pm25
    assert judge(outside, room=room, indoor=8, **air).verdict is for_humidity


# What is said


@pytest.mark.parametrize(
    ("given", "heat"),
    [
        (
            {"outside": 42, "room": 25},
            "the outdoor temperature is estimated at 42 °C, hotter than the room "
            "at 25 °C",
        ),
        (
            {"outside": 35.04, "room": 35},
            "the outdoor temperature is estimated at 35.04 °C, hotter than the "
            "room at 35 °C",
        ),
        (
            {"outside": 33, "last": 25},
            "the outdoor temperature is estimated at 33 °C, and the room was at "
            "25 °C at its last report",
        ),
        (
            {"outside": 36, "last": 39},
            "the outdoor temperature is estimated at 36 °C (at or above 35) and "
            "the present temperature of the room is not known",
        ),
        (
            {"outside": 36},
            "the outdoor temperature is estimated at 36 °C (at or above 35) and "
            "the present temperature of the room is not known",
        ),
    ],
)
def test_high_pm25_in_the_heat_names_both(given: dict[str, Any], heat: str) -> None:
    decision = judge(**given)

    assert decision.explanation == (
        "No recommendation: indoor PM2.5 is 40 μg/m³ (at or above 25), but "
        f"ventilating would let heat in, because {heat}. Reduce the source if you "
        "can, and use an extractor hood or an air cleaner if you have one."
    )
    assert summarize_decision(decision) == "Indoor PM2.5 40 μg/m³ · Hot outside"


def test_unknown_room_is_said_whatever_else_is_in_the_way() -> None:
    said = judge(36, last=39, outdoor=20).explanation

    assert "present temperature of the room is not known" in said
    assert "39" not in said


def test_moderate_air_is_named_beside_the_heat() -> None:
    said = judge(42, room=25, outdoor=20).explanation

    assert (
        "Outdoor PM2.5 is forecast at 20 μg/m³, above the limit for clean air (15)."
        in said
    )


def test_humidity_in_the_heat() -> None:
    decision = judge(42, room=25, indoor=8, indoor_humidity=65)

    assert decision.reason is ReasonCode.OUTDOOR_TEMPERATURE_TOO_HIGH
    assert decision.explanation == (
        "Avoid ventilating because of the heat outside: the outdoor temperature is "
        "estimated at 42 °C, hotter than the room at 25 °C. Indoor humidity is 65% "
        "(at or above 60)."
    )
    assert summarize_decision(decision) == "Too hot outside · 42 °C"


NOT_SELECTED = unusable(Quantity.TEMPERATURE, Status.MISSING, Reason.NOT_CONFIGURED)
UNREADABLE = unusable(Quantity.TEMPERATURE, Status.INVALID, Reason.NOT_NUMERIC)
OLD = unusable(Quantity.TEMPERATURE, Status.STALE, Reason.TOO_OLD, value=25.0)


@pytest.mark.parametrize(
    ("given", "why"),
    [
        ({"room": SILENT}, "is missing (the sensor is unavailable)"),
        ({"room": SILENT, "last": 32}, "is missing (the sensor is unavailable)"),
        ({"room": UNREADABLE}, "is invalid (the value is not a number)"),
        # What was remembered of it has expired.
        ({"room": OLD}, "is stale (the last value is too old)"),
        # Nothing to disclose: checked, not wanted, or not hot.
        ({"room": 32}, None),
        ({"room": last_reading(32), "last": 32}, None),
        ({"room": NOT_SELECTED}, None),
        ({"room": SILENT, "outside": 29.9}, None),
    ],
)
def test_advice_in_the_heat_discloses_an_unchecked_room(
    given: dict[str, Any], why: str | None
) -> None:
    decision = judge(**{"outside": 33, "airing": FOR_PM25, **given})

    assert decision.verdict is VENTILATE
    if why is None:
        assert summarize_decision(decision) == "High indoor PM2.5 · 40 μg/m³"
        assert "could not be checked" not in decision.explanation
        return
    assert summarize_decision(decision) == "Indoors: PM2.5 40 μg/m³ · Temp. unknown"
    assert decision.explanation.endswith(
        " Whether the room is much cooler than the heat outside could not be "
        f"checked: the indoor temperature {why}."
    )


def test_disclosure_begins_at_30_degrees() -> None:
    assert "unknown" in summarize_decision(judge(30))
    assert "unknown" in summarize_decision(judge(34.9))
    # From 35 °C there is no advice to qualify.
    assert summarize_decision(judge(35)) == "Indoor PM2.5 40 μg/m³ · Hot outside"


def test_heat_in_fahrenheit() -> None:
    decision = judge(42, room=25)
    unknown = judge(36)

    assert "at 107.6 °F, hotter than the room at 77 °F" in explain(
        decision, temperature_unit=FAHRENHEIT
    )
    assert "at 96.8 °F (at or above 95)" in explain(
        unknown, temperature_unit=FAHRENHEIT
    )
    humid = judge(42, room=25, indoor=8, indoor_humidity=65)
    assert (
        summarize_decision(humid, temperature_unit=FAHRENHEIT)
        == "Too hot outside · 107.6 °F"
    )


def test_lines_fit_a_narrow_tile() -> None:
    for indoor, humidity in ((8, 100), (1000, 50)):
        decision = judge(42.4, room=25, indoor=indoor, indoor_humidity=humidity)
        assert len(summarize_decision(decision, temperature_unit=FAHRENHEIT)) <= 42
    assert len(summarize_decision(judge(33, indoor=1000))) <= 42


@pytest.mark.parametrize(
    ("given", "waits"),
    [
        ({}, True),
        ({"for_humidity": False}, False),
        # Low enough to end the advice, or too little drier outside.
        ({"indoor_humidity": 54.9}, False),
        ({"outdoor_humidity": 60}, False),
        ({"outdoor": 20}, False),
        # A room that is known, or was much cooler.
        ({"age": 5}, False),
        ({"inside": 29.5}, False),
    ],
)
def test_advice_against_humidity_waits_for_the_room_below_its_limit_too(
    given: dict[str, Any], waits: bool
) -> None:
    values = {"for_humidity": True, "age": 20, "inside": 35, "indoor_humidity": 56}
    values |= given
    for_humidity, age, inside = (
        values.pop(name) for name in ("for_humidity", "age", "inside")
    )
    room = replace(
        fresh(Quantity.TEMPERATURE, inside), measured_at=NOW - timedelta(minutes=age)
    )
    decision = judge(35.5, room=room, **{"indoor": 10} | values)

    assert decision.verdict is FINE
    assert decision.heat_unchecked(for_humidity=for_humidity) is waits


@pytest.mark.parametrize("reason", [FOR_PM25, FOR_HUMIDITY])
@pytest.mark.parametrize(
    ("room", "waits"),
    # 5 °C ends no advice that goes on; 6 °C does, whatever a new reading says.
    [(30.6, True), (30.5, True), (30.4, True), (29.51, True), (29.5, False)],
)
def test_advice_waits_for_the_room_up_to_the_limit_at_which_it_ends(
    reason: Airing, room: float, waits: bool
) -> None:
    given = {"indoor": 10, "indoor_humidity": 70} if reason.for_humidity else {}
    decision = judge(
        35.5, room=aged(room), airing=replace(reason, interrupted=True), **given
    )

    assert decision.verdict is not VENTILATE
    assert decision.heat_unchecked(for_humidity=reason.for_humidity) is waits
    # A new reading brings back what waited for it, and starts nothing.
    present = judge(35.5, room=room, airing=reason, **given)
    assert (present.verdict is VENTILATE) is waits
    assert judge(35.5, room=room, **given).verdict is not VENTILATE
