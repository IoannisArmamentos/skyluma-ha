"""Tests for humidity as a second reason to ventilate."""

from dataclasses import replace
from datetime import UTC, datetime
from itertools import product
from typing import Any

import pytest

from custom_components.skyluma.context import Quantity, Reason, Source, Status
from custom_components.skyluma.decision import (
    FAHRENHEIT,
    Airing,
    Decision,
    ReasonCode,
    VentilationThresholds,
    Verdict,
    absolute_humidity,
    evaluate_ventilation,
    explain,
    summarize_decision,
)

from .conftest import snapshot, unusable

OLD_HUMIDITY = unusable(Quantity.HUMIDITY, Status.STALE, Reason.TOO_OLD, value=70.0)
OLD_TEMPERATURE = unusable(Quantity.TEMPERATURE, Status.STALE, Reason.TOO_OLD)
OLD_PM25 = unusable(Quantity.PM25, Status.STALE, Reason.TOO_OLD, value=8.0)
OLD_OUTDOOR_PM25 = unusable(
    Quantity.PM25, Status.STALE, Reason.TOO_OLD, Source.AIR_QUALITY_FORECAST
)
# 21 °C and 68 % is 12.4 g/m³, 14 °C and 60 % is 7.2.
HUMID: dict[str, Any] = {
    "indoor": 8,
    "outdoor": 8,
    "temperature": 14,
    "indoor_temperature": 21,
    "indoor_humidity": 68,
    "outdoor_humidity": 60,
}


def judge(
    *,
    limit: float | None = 60,
    continuing: bool = False,
    learned: float = 0.0,
    **given: Any,
) -> Decision:
    return evaluate_ventilation(
        snapshot(**HUMID | given),
        VentilationThresholds(
            indoor_humidity=limit, outdoor_temperature_adjustment=learned
        ),
        airing=Airing(for_humidity=True) if continuing else None,
    )


def outdoor_humidity_for(difference: float, *, inside: float = 68) -> float:
    """Return the humidity at 20 °C that leaves this difference to 21 °C inside."""
    wanted = absolute_humidity(21, inside) - difference
    return 100 * wanted / absolute_humidity(20, 100)


def test_drier_outdoor_air_is_recommended_against_humidity() -> None:
    decision = judge()

    assert decision.verdict is Verdict.VENTILATE
    assert decision.reasons == (
        ReasonCode.INDOOR_HUMIDITY_HIGH,
        ReasonCode.OUTDOOR_AIR_DRIER,
        ReasonCode.OUTDOOR_PM25_LOW,
        ReasonCode.OUTDOOR_TEMPERATURE_ACCEPTABLE,
    )
    assert decision.explanation == (
        "Ventilate briefly: indoor humidity is 68% (at or above 60), outdoor air "
        "holds 5.2 g/m³ less moisture (at least 2), outdoor PM2.5 is forecast at "
        "8 μg/m³ (at or below 15) and the outdoor temperature is estimated at "
        "14 °C (at least 12)."
    )
    assert summarize_decision(decision) == "High indoor humidity · 68%"


def test_more_humid_outdoor_air_is_advised_against() -> None:
    decision = judge(indoor_temperature=20, temperature=29)

    assert decision.verdict is Verdict.DO_NOT_VENTILATE
    assert decision.reasons == (
        ReasonCode.OUTDOOR_AIR_MORE_HUMID,
        ReasonCode.INDOOR_HUMIDITY_HIGH,
    )
    assert decision.explanation == (
        "Avoid ventilating because of humid outdoor air: indoor humidity is 68% "
        "(at or above 60) and outdoor air holds 5.5 g/m³ more moisture (at least 2)."
    )
    assert summarize_decision(decision) == "More humid outside than inside"


@pytest.mark.parametrize(
    ("difference", "why"),
    [
        (0.9, "outdoor air holds only 0.9 g/m³ less moisture (below 2)"),
        (0.06, "outdoor air holds only 0.1 g/m³ less moisture (below 2)"),
        # Never "only 0 g/m³ less".
        (0.04, "outdoor air holds about as much moisture"),
        (-0.9, "outdoor air holds no less moisture"),
    ],
)
def test_similar_outdoor_air_gives_no_recommendation(
    difference: float, why: str
) -> None:
    decision = judge(temperature=20, outdoor_humidity=outdoor_humidity_for(difference))

    assert decision.verdict is Verdict.NO_RECOMMENDATION
    assert decision.reasons == (
        ReasonCode.INDOOR_HUMIDITY_HIGH,
        ReasonCode.OUTDOOR_AIR_NOT_DRIER,
    )
    assert decision.explanation == (
        "No recommendation: indoor humidity is 68% (at or above 60), but "
        f"ventilating would hardly lower it, because {why}."
    )
    assert summarize_decision(decision) == "High indoor humidity · Not clearly drier"


def test_drier_but_moderately_polluted_air_gives_no_recommendation() -> None:
    decision = judge(outdoor=15.1)

    assert decision.verdict is Verdict.NO_RECOMMENDATION
    assert decision.reasons == (
        ReasonCode.INDOOR_HUMIDITY_HIGH,
        ReasonCode.OUTDOOR_PM25_MODERATE,
    )
    assert decision.explanation.startswith(
        "No recommendation: indoor humidity is 68% (at or above 60), but outdoor "
        "PM2.5 is forecast at 15.1 μg/m³"
    )
    assert summarize_decision(decision) == "Outdoor PM2.5 · 15.1 μg/m³"


def test_neither_reason_calls_for_ventilation() -> None:
    decision = judge(indoor_humidity=48)

    assert decision.verdict is Verdict.NO_ACTION_NEEDED
    assert decision.reasons == (
        ReasonCode.INDOOR_PM25_ACCEPTABLE,
        ReasonCode.INDOOR_HUMIDITY_ACCEPTABLE,
    )
    assert decision.explanation == (
        "No need to ventilate: indoor PM2.5 is 8 μg/m³ (below 25) and indoor "
        "humidity is 48% (below 60)."
    )


@pytest.mark.parametrize(
    ("humidity", "verdict", "said"),
    [
        (59.9, Verdict.NO_ACTION_NEEDED, "59.9% (below 60)"),
        # Never "60% (below 60)".
        (59.97, Verdict.NO_ACTION_NEEDED, "59.97% (below 60)"),
        (60, Verdict.VENTILATE, "60% (at or above 60)"),
    ],
)
def test_humidity_limit(humidity: float, verdict: Verdict, said: str) -> None:
    decision = judge(indoor_humidity=humidity)

    assert decision.verdict is verdict
    assert f"indoor humidity is {said}" in decision.explanation


@pytest.mark.parametrize(
    ("difference", "continuing", "verdict"),
    [
        (2.0, False, Verdict.VENTILATE),
        (1.99, False, Verdict.NO_RECOMMENDATION),
        (1.99, True, Verdict.VENTILATE),
        (1.0, True, Verdict.VENTILATE),
        (0.99, True, Verdict.NO_RECOMMENDATION),
        (-1.99, False, Verdict.NO_RECOMMENDATION),
        (-2.0, False, Verdict.DO_NOT_VENTILATE),
        (-2.0, True, Verdict.DO_NOT_VENTILATE),
    ],
)
def test_moisture_limits(difference: float, continuing: bool, verdict: Verdict) -> None:
    decision = judge(
        temperature=20,
        outdoor_humidity=outdoor_humidity_for(difference),
        continuing=continuing,
    )

    assert decision.moisture_difference == pytest.approx(difference)
    assert decision.verdict is verdict


@pytest.mark.parametrize("limit", [40, 50, 60, 90])
def test_advice_ends_five_points_below_whatever_limit_is_set(limit: float) -> None:
    def verdict(humidity: float, *, continuing: bool) -> Verdict:
        return judge(
            limit=limit,
            indoor_humidity=humidity,
            outdoor_humidity=20,
            continuing=continuing,
        ).verdict

    assert verdict(limit, continuing=False) is Verdict.VENTILATE
    assert verdict(limit - 0.1, continuing=False) is Verdict.NO_ACTION_NEEDED
    assert verdict(limit - 5, continuing=True) is Verdict.VENTILATE
    assert verdict(limit - 5.1, continuing=True) is Verdict.NO_ACTION_NEEDED


def test_advice_that_goes_on_says_when_it_ends() -> None:
    decision = judge(indoor_humidity=57, continuing=True)

    assert decision.verdict is Verdict.VENTILATE
    assert (
        "indoor humidity is 57% (advice began at 60 and ends below 55)"
        in decision.explanation
    )
    assert summarize_decision(decision) == "Indoor humidity still raised · 57%"


@pytest.mark.parametrize(
    "ends",
    [
        {"temperature": 20, "outdoor_humidity": outdoor_humidity_for(0.5, inside=57)},
        {"temperature": 29, "outdoor_humidity": 70},
        {"outdoor": 20},
    ],
)
def test_advice_that_ends_is_judged_like_any_other_situation(
    ends: dict[str, float],
) -> None:
    """The same readings give the same verdict at the next report."""
    given = {"indoor_humidity": 57} | ends

    ended = judge(continuing=True, **given)

    assert ended.verdict is Verdict.NO_ACTION_NEEDED
    assert ended == judge(continuing=False, **given)


# High indoor PM2.5 decides alone, whatever the humidity.


@pytest.mark.parametrize(
    ("given", "verdict"),
    [
        ({}, Verdict.VENTILATE),
        ({"temperature": 29}, Verdict.VENTILATE),
        ({"outdoor": 20}, Verdict.NO_RECOMMENDATION),
        ({"outdoor": 25}, Verdict.DO_NOT_VENTILATE),
        ({"indoor_humidity": 40}, Verdict.VENTILATE),
        ({"indoor_humidity": OLD_HUMIDITY}, Verdict.VENTILATE),
    ],
)
def test_high_indoor_pm25_is_judged_as_without_the_limit(
    given: dict[str, Any], verdict: Verdict
) -> None:
    decision = judge(indoor=40, **given)
    without = judge(indoor=40, limit=None, **given)

    assert decision.verdict is verdict
    assert (decision.reasons, decision.explanation) == (
        without.reasons,
        without.explanation,
    )


def test_pollution_and_cold_outside_come_first() -> None:
    assert judge(outdoor=25).reasons == (ReasonCode.OUTDOOR_PM25_HIGH,)
    cold = judge(temperature=5)
    assert cold.reasons == (ReasonCode.OUTDOOR_TEMPERATURE_TOO_LOW,)
    # The drier air is not kept from the user.
    assert cold.explanation.endswith(
        " Indoor humidity is high and outdoor air holds less moisture, but it is "
        "colder outside than your minimum."
    )
    assert "less moisture" not in judge(temperature=5, indoor_humidity=50).explanation
    assert summarize_decision(judge(outdoor=30, temperature=5)) == (
        "High outdoor PM2.5 · Too cold"
    )


def test_what_was_learned_from_too_cold_applies_to_humidity() -> None:
    assert judge(temperature=12.5).verdict is Verdict.VENTILATE
    learned = judge(temperature=12.5, learned=1.0)
    assert learned.verdict is Verdict.DO_NOT_VENTILATE
    # Also while the advice goes on.
    assert judge(temperature=12.5, learned=1.0, continuing=True) == learned


# Without the limit nothing changes.


def test_without_the_limit_humidity_changes_no_verdict() -> None:
    for indoor, outdoor, temperature, humidity in product(
        (None, OLD_PM25, 0, 24.9, 25, 40),
        (None, 8, 20, 55),
        (5, 18, 29),
        (10, 60, 99, OLD_HUMIDITY),
    ):
        given = {"indoor": indoor, "outdoor": outdoor, "temperature": temperature}
        with_sensors = judge(limit=None, indoor_humidity=humidity, **given)
        without = evaluate_ventilation(snapshot(**given))

        assert (with_sensors.verdict, with_sensors.reasons) == (
            without.verdict,
            without.reasons,
        )
        assert "humidity" not in with_sensors.explanation
        assert summarize_decision(with_sensors) == summarize_decision(without)


# Humidity that cannot be checked.


@pytest.mark.parametrize(
    ("missing", "code", "why"),
    [
        (
            {"indoor_humidity": OLD_HUMIDITY},
            ReasonCode.INDOOR_HUMIDITY_STALE,
            "indoor humidity is stale (the last value is too old)",
        ),
        (
            {"indoor_temperature": None},
            ReasonCode.INDOOR_TEMPERATURE_MISSING,
            "the indoor temperature is missing (no sensor is selected; choose one "
            "under Configure on the integration's page)",
        ),
        (
            {"outdoor_humidity": None},
            ReasonCode.OUTDOOR_HUMIDITY_MISSING,
            "outdoor humidity is missing (SkyLuma has not delivered it)",
        ),
    ],
)
def test_pm25_alone_decides_and_says_that_humidity_was_not_checked(
    missing: dict[str, Any], code: ReasonCode, why: str
) -> None:
    decision = judge(**missing)

    assert decision.verdict is Verdict.NO_ACTION_NEEDED
    assert decision.reasons == (ReasonCode.INDOOR_PM25_ACCEPTABLE, code)
    assert decision.explanation == (
        "No need to ventilate: indoor PM2.5 is 8 μg/m³ (below 25). "
        f"Indoor humidity was not checked: {why}."
    )
    assert summarize_decision(decision) == "Low indoor PM2.5 · Humidity not checked"


# Without an indoor PM2.5 sensor.


@pytest.mark.parametrize(
    ("given", "verdict"),
    [
        ({}, Verdict.VENTILATE),
        ({"indoor_humidity": 48}, Verdict.NO_ACTION_NEEDED),
        ({"temperature": 29}, Verdict.DO_NOT_VENTILATE),
        ({"outdoor": 20}, Verdict.NO_RECOMMENDATION),
        ({"outdoor": 30}, Verdict.DO_NOT_VENTILATE),
    ],
)
def test_humidity_decides_alone_and_says_that_pm25_is_not_measured(
    given: dict[str, Any], verdict: Verdict
) -> None:
    decision = judge(indoor=None, **given)

    assert decision.verdict is verdict
    assert decision.explanation.endswith(" Indoor PM2.5 is not measured.")
    assert "indoor_pm25" not in " ".join(decision.reasons)
    assert "indoor PM2.5" not in summarize_decision(decision)


def test_summary_of_a_room_judged_by_humidity_alone() -> None:
    assert summarize_decision(judge(indoor=None, indoor_humidity=25)) == (
        "Indoor humidity not high · 25%"
    )


@pytest.mark.parametrize(
    ("missing", "code", "summary"),
    [
        (
            {"indoor_humidity": OLD_HUMIDITY},
            ReasonCode.INDOOR_HUMIDITY_STALE,
            "Old indoor humidity data",
        ),
        (
            {"indoor_temperature": OLD_TEMPERATURE},
            ReasonCode.INDOOR_TEMPERATURE_STALE,
            "Old indoor temperature data",
        ),
        (
            {"indoor_temperature": None},
            ReasonCode.INDOOR_TEMPERATURE_MISSING,
            "No indoor temperature sensor",
        ),
        (
            {"outdoor_humidity": None},
            ReasonCode.OUTDOOR_HUMIDITY_MISSING,
            "No outdoor humidity data",
        ),
        (
            {"outdoor": OLD_OUTDOOR_PM25},
            ReasonCode.OUTDOOR_PM25_STALE,
            "Old outdoor PM2.5 data",
        ),
    ],
)
def test_humidity_alone_needs_all_its_inputs(
    missing: dict[str, Any], code: ReasonCode, summary: str
) -> None:
    decision = judge(indoor=None, **missing)

    assert decision.verdict is Verdict.INSUFFICIENT_DATA
    assert decision.reasons == (code,)
    assert summarize_decision(decision) == summary


def test_silent_pm25_sensor_is_not_the_same_as_none() -> None:
    decision = judge(indoor=OLD_PM25)

    assert decision.verdict is Verdict.INSUFFICIENT_DATA
    assert decision.reasons == (ReasonCode.INDOOR_PM25_STALE,)


# The rules know no place and no season. Each climate is a made-up situation.


@pytest.mark.parametrize(
    ("given", "minimum", "verdict"),
    [
        pytest.param(
            {"indoor_temperature": 24, "indoor_humidity": 65}
            | {"temperature": 30, "outdoor_humidity": 78},
            12,
            Verdict.DO_NOT_VENTILATE,
            id="tropical, cooled room",
        ),
        pytest.param(
            {"indoor_temperature": 29, "indoor_humidity": 80}
            | {"temperature": 27, "outdoor_humidity": 88},
            12,
            Verdict.NO_RECOMMENDATION,
            id="tropical, open house",
        ),
        pytest.param(
            {"indoor_temperature": 26, "indoor_humidity": 62}
            | {"temperature": 24, "outdoor_humidity": 20},
            12,
            Verdict.VENTILATE,
            id="desert evening",
        ),
        pytest.param(
            {"indoor_temperature": 21, "indoor_humidity": 62}
            | {"temperature": -10, "outdoor_humidity": 85},
            12,
            Verdict.DO_NOT_VENTILATE,
            id="cold winter, default minimum",
        ),
        pytest.param(
            {"indoor_temperature": 21, "indoor_humidity": 62}
            | {"temperature": -10, "outdoor_humidity": 85},
            -15,
            Verdict.VENTILATE,
            id="cold winter, minimum set for it",
        ),
        pytest.param(
            {"indoor_temperature": 25, "indoor_humidity": 65}
            | {"temperature": 16, "outdoor_humidity": 75},
            12,
            Verdict.VENTILATE,
            id="mild, after rain",
        ),
    ],
)
def test_climates(given: dict[str, float], minimum: float, verdict: Verdict) -> None:
    thresholds = VentilationThresholds(
        indoor_humidity=60, outdoor_temperature_min=minimum
    )
    situation = snapshot(**HUMID | given)
    verdicts = {
        evaluate_ventilation(
            replace(situation, created_at=datetime(2026, month, 15, tzinfo=UTC)),
            thresholds,
        ).verdict
        for month in (1, 7)
    }

    assert verdicts == {verdict}


def test_temperatures_in_fahrenheit() -> None:
    said = explain(judge(), temperature_unit=FAHRENHEIT)

    assert "holds 5.2 g/m³ less moisture" in said
    assert "estimated at 57.2 °F (at least 53.6)" in said


@pytest.mark.parametrize("continuing", [False, True])
@pytest.mark.parametrize("humidity", [57, 100])
def test_lines_fit_a_narrow_tile(humidity: float, continuing: bool) -> None:
    for indoor, outdoor, temperature in product((None, 8), (8, 20), (-10, 14, 20, 29)):
        said = summarize_decision(
            judge(
                indoor=indoor,
                outdoor=outdoor,
                temperature=temperature,
                indoor_humidity=humidity,
                continuing=continuing,
            )
        )
        assert len(said) <= 42


# When the air has recovered


@pytest.mark.parametrize(
    ("given", "from_pm25", "from_humidity"),
    [
        ({"indoor": 10}, False, False),
        ({"indoor": 40, "indoor_humidity": 50}, False, True),
        ({"indoor": 24.9, "indoor_humidity": 50}, True, True),
        # Between the limits to begin and to end only advice that began goes on.
        ({"indoor": 10, "indoor_humidity": 57}, True, False),
        # What is unknown has not recovered.
        ({"indoor": OLD_PM25, "indoor_humidity": 50}, False, True),
        ({"indoor": 10, "indoor_humidity": OLD_HUMIDITY}, False, False),
        ({"indoor": 10, "indoor_temperature": OLD_TEMPERATURE}, False, False),
        ({"indoor": 10, "outdoor_humidity": None}, False, False),
        # A room that is dry enough has, whatever else is unknown.
        ({"indoor": 10, "indoor_humidity": 54.9, "outdoor_humidity": None}, True, True),
        ({"indoor": 10, "indoor_humidity": 55, "outdoor_humidity": None}, True, False),
        (
            {"indoor": 10, "indoor_humidity": 59.9, "outdoor_humidity": None},
            True,
            False,
        ),
        ({"indoor": 10, "indoor_humidity": 60, "outdoor_humidity": None}, False, False),
        (
            {
                "indoor": 10,
                "indoor_humidity": 50,
                "indoor_temperature": OLD_TEMPERATURE,
            },
            True,
            True,
        ),
        # Without a limit or a sensor it needs there is no humidity to wait for.
        ({"indoor": 10, "limit": None}, True, False),
        ({"indoor": 10, "indoor_humidity": None}, True, False),
        ({"indoor": 10, "indoor_temperature": None}, True, False),
        # Without a sensor for PM2.5 humidity is the only reason there is.
        ({"indoor": None, "indoor_humidity": 50}, True, True),
        ({"indoor": None, "indoor_humidity": 68}, False, False),
        ({"indoor": None, "indoor_humidity": OLD_HUMIDITY}, False, False),
        # The outdoor data takes no part in whether PM2.5 has fallen.
        (
            {"indoor": 10, "outdoor": OLD_OUTDOOR_PM25, "indoor_humidity": 50},
            True,
            True,
        ),
    ],
)
def test_air_has_recovered_when_nothing_calls_for_ventilation(
    given: dict[str, Any], from_pm25: bool, from_humidity: bool
) -> None:
    decision = judge(**given)

    assert decision.has_recovered(for_humidity=False) is from_pm25
    assert decision.has_recovered(for_humidity=True) is from_humidity
