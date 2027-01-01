"""Tests for the ventilation rules."""

from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from custom_components.skyluma.context import (
    Measurement,
    OutdoorData,
    Quantity,
    Reason,
    SensorReading,
    Source,
    Status,
    build_snapshot,
)
from custom_components.skyluma.decision import (
    Decision,
    ReasonCode,
    VentilationThresholds,
    Verdict,
    absolute_humidity,
    evaluate_ventilation,
)
from custom_components.skyluma.models import EnvironmentData, WeatherData

from .conftest import NOW, fresh, snapshot, unusable


def test_t1_ventilation_is_recommended_with_its_reasons() -> None:
    """T1: indoor 40 μg/m³, outdoor 8 μg/m³, 18 °C."""
    decision = evaluate_ventilation(snapshot(indoor=40, outdoor=8, temperature=18))

    assert decision.verdict is Verdict.VENTILATE
    assert decision.reasons == (
        ReasonCode.INDOOR_PM25_ELEVATED,
        ReasonCode.OUTDOOR_PM25_LOW,
        ReasonCode.OUTDOOR_TEMPERATURE_ACCEPTABLE,
    )
    assert decision.explanation == (
        "Ventilate briefly: indoor PM2.5 is 40 μg/m³ (at or above 25), "
        "outdoor PM2.5 is forecast at 8 μg/m³ (at or below 15) and "
        "the outdoor temperature is estimated at 18 °C (at least 12)."
    )


def test_t2_ventilation_is_advised_against_because_of_outdoor_pollution() -> None:
    """T2: indoor 40 μg/m³, outdoor 55 μg/m³, at a mild 18 °C."""
    decision = evaluate_ventilation(snapshot(indoor=40, outdoor=55, temperature=18))

    assert decision.verdict is Verdict.DO_NOT_VENTILATE
    assert decision.reasons == (ReasonCode.OUTDOOR_PM25_HIGH,)
    assert decision.explanation == (
        "Avoid ventilating because of outdoor air pollution: "
        "outdoor PM2.5 is forecast at 55 μg/m³ (at or above 25)."
    )


def test_t3_ventilation_is_advised_against_because_of_low_temperature() -> None:
    """T3: indoor 40 μg/m³, outdoor 8 μg/m³, 5 °C."""
    decision = evaluate_ventilation(snapshot(indoor=40, outdoor=8, temperature=5))

    assert decision.verdict is Verdict.DO_NOT_VENTILATE
    assert decision.reasons == (ReasonCode.OUTDOOR_TEMPERATURE_TOO_LOW,)
    assert decision.explanation == (
        "Avoid ventilating because of the low outdoor temperature: "
        "the outdoor temperature is estimated at 5 °C (below 12)."
    )


@pytest.mark.parametrize(
    ("outdoor", "code", "detail"),
    [
        (
            unusable(
                Quantity.PM25,
                Status.MISSING,
                Reason.NO_DATA,
                Source.AIR_QUALITY_FORECAST,
            ),
            ReasonCode.OUTDOOR_PM25_MISSING,
            "outdoor PM2.5 is missing (SkyLuma has not delivered it)",
        ),
        (
            unusable(
                Quantity.PM25,
                Status.MISSING,
                Reason.VALUE_NOT_REPORTED,
                Source.AIR_QUALITY_FORECAST,
            ),
            ReasonCode.OUTDOOR_PM25_MISSING,
            "outdoor PM2.5 is missing (SkyLuma reports no value)",
        ),
        (
            unusable(
                Quantity.PM25,
                Status.STALE,
                Reason.TOO_OLD,
                Source.AIR_QUALITY_FORECAST,
            ),
            ReasonCode.OUTDOOR_PM25_STALE,
            "outdoor PM2.5 is stale (the last value is too old)",
        ),
    ],
)
def test_t5_unavailable_or_stale_outdoor_pm25_gives_an_insufficient_data_notice(
    outdoor: Measurement, code: ReasonCode, detail: str
) -> None:
    """T5: outdoor PM2.5 unavailable or stale, everything else as in T1."""
    decision = evaluate_ventilation(
        snapshot(indoor=40, outdoor=outdoor, temperature=18)
    )

    assert decision.verdict is Verdict.INSUFFICIENT_DATA
    assert decision.reasons == (code,)
    assert decision.explanation == f"Not enough data for a recommendation: {detail}."


def test_t6_decision_follows_outdoor_pm25_from_8_to_55() -> None:
    """T6 at engine level: the same home, re-evaluated after the outdoor change."""
    before = evaluate_ventilation(snapshot(indoor=40, outdoor=8, temperature=18))
    after = evaluate_ventilation(snapshot(indoor=40, outdoor=55, temperature=18))

    assert before.verdict is Verdict.VENTILATE
    assert after.verdict is Verdict.DO_NOT_VENTILATE
    assert after.reason is ReasonCode.OUTDOOR_PM25_HIGH


@pytest.mark.parametrize(
    ("indoor", "outdoor", "temperature", "verdict", "reason"),
    [
        # Indoor PM2.5: 25 is elevated.
        (24.9, 8, 18, Verdict.NO_ACTION_NEEDED, ReasonCode.INDOOR_PM25_ACCEPTABLE),
        (25, 8, 18, Verdict.VENTILATE, ReasonCode.INDOOR_PM25_ELEVATED),
        (25.1, 8, 18, Verdict.VENTILATE, ReasonCode.INDOOR_PM25_ELEVATED),
        # Outdoor PM2.5: 15 is still clean, 25 is polluted.
        (40, 14.9, 18, Verdict.VENTILATE, ReasonCode.INDOOR_PM25_ELEVATED),
        (40, 15, 18, Verdict.VENTILATE, ReasonCode.INDOOR_PM25_ELEVATED),
        (40, 15.1, 18, Verdict.NO_RECOMMENDATION, ReasonCode.INDOOR_PM25_ELEVATED),
        (40, 24.9, 18, Verdict.NO_RECOMMENDATION, ReasonCode.INDOOR_PM25_ELEVATED),
        (40, 25, 18, Verdict.DO_NOT_VENTILATE, ReasonCode.OUTDOOR_PM25_HIGH),
        (40, 25.1, 18, Verdict.DO_NOT_VENTILATE, ReasonCode.OUTDOOR_PM25_HIGH),
        # Outdoor temperature: 12 °C is acceptable.
        (40, 8, 11.9, Verdict.DO_NOT_VENTILATE, ReasonCode.OUTDOOR_TEMPERATURE_TOO_LOW),
        (40, 8, 12, Verdict.VENTILATE, ReasonCode.INDOOR_PM25_ELEVATED),
        (40, 8, 12.1, Verdict.VENTILATE, ReasonCode.INDOOR_PM25_ELEVATED),
        (40, 8, -5, Verdict.DO_NOT_VENTILATE, ReasonCode.OUTDOOR_TEMPERATURE_TOO_LOW),
    ],
)
def test_threshold_boundaries(
    indoor: float,
    outdoor: float,
    temperature: float,
    verdict: Verdict,
    reason: ReasonCode,
) -> None:
    decision = evaluate_ventilation(
        snapshot(indoor=indoor, outdoor=outdoor, temperature=temperature)
    )

    assert (decision.verdict, decision.reason) == (verdict, reason)


def test_zero_is_a_value_and_not_a_missing_one() -> None:
    clean_inside = evaluate_ventilation(snapshot(indoor=0.0, outdoor=0.0))
    assert clean_inside.verdict is Verdict.NO_ACTION_NEEDED
    assert clean_inside.explanation == (
        "No need to ventilate: indoor PM2.5 is 0 μg/m³ (below 25)."
    )

    clean_outside = evaluate_ventilation(snapshot(outdoor=0.0))
    assert clean_outside.verdict is Verdict.VENTILATE
    assert "outdoor PM2.5 is forecast at 0 μg/m³" in clean_outside.explanation

    freezing = evaluate_ventilation(snapshot(temperature=0.0))
    assert freezing.verdict is Verdict.DO_NOT_VENTILATE
    assert "estimated at 0 °C (below 12)" in freezing.explanation


def test_pollution_and_cold_together_name_both_with_pollution_first() -> None:
    decision = evaluate_ventilation(snapshot(indoor=40, outdoor=55, temperature=5))

    assert decision.verdict is Verdict.DO_NOT_VENTILATE
    assert decision.reasons == (
        ReasonCode.OUTDOOR_PM25_HIGH,
        ReasonCode.OUTDOOR_TEMPERATURE_TOO_LOW,
    )
    assert decision.explanation == (
        "Avoid ventilating because of outdoor air pollution and the low outdoor "
        "temperature: outdoor PM2.5 is forecast at 55 μg/m³ (at or above 25) and "
        "the outdoor temperature is estimated at 5 °C (below 12)."
    )


@pytest.mark.parametrize(
    ("outdoor", "temperature", "reason"),
    [
        (55, 18, ReasonCode.OUTDOOR_PM25_HIGH),
        (8, 5, ReasonCode.OUTDOOR_TEMPERATURE_TOO_LOW),
    ],
)
def test_advice_against_ventilating_does_not_depend_on_how_clean_indoor_air_is(
    outdoor: float, temperature: float, reason: ReasonCode
) -> None:
    """With clean indoor air the advice stands; it is not "no action needed"."""
    decision = evaluate_ventilation(
        snapshot(indoor=10, outdoor=outdoor, temperature=temperature)
    )

    assert (decision.verdict, decision.reasons) == (Verdict.DO_NOT_VENTILATE, (reason,))


STALE_INDOOR = unusable(Quantity.PM25, Status.STALE, Reason.TOO_OLD, value=40.0)
INVALID_INDOOR = unusable(Quantity.PM25, Status.INVALID, Reason.NOT_NUMERIC)
STALE_OUTDOOR = unusable(
    Quantity.PM25, Status.STALE, Reason.TOO_OLD, Source.AIR_QUALITY_FORECAST, 55.0
)
STALE_TEMPERATURE = unusable(
    Quantity.TEMPERATURE, Status.STALE, Reason.TOO_OLD, Source.WEATHER_FORECAST, 5.0
)


@pytest.mark.parametrize(
    ("indoor", "outdoor", "temperature", "reasons"),
    [
        # Cold outside, but the indoor reading cannot be used.
        (None, 8, 5, (ReasonCode.INDOOR_PM25_MISSING,)),
        (STALE_INDOOR, 8, 5, (ReasonCode.INDOOR_PM25_STALE,)),
        (INVALID_INDOOR, 8, 5, (ReasonCode.INDOOR_PM25_INVALID,)),
        # Polluted outside, but the indoor reading cannot be used.
        (None, 55, 18, (ReasonCode.INDOOR_PM25_MISSING,)),
        (STALE_INDOOR, 55, 18, (ReasonCode.INDOOR_PM25_STALE,)),
        # Cold and polluted outside.
        (None, 55, 5, (ReasonCode.INDOOR_PM25_MISSING,)),
        # Cold outside, but outdoor PM2.5 cannot be used.
        (40, None, 5, (ReasonCode.OUTDOOR_PM25_MISSING,)),
        (40, STALE_OUTDOOR, 5, (ReasonCode.OUTDOOR_PM25_STALE,)),
        # Polluted outside, but the temperature cannot be used.
        (40, 55, None, (ReasonCode.OUTDOOR_TEMPERATURE_MISSING,)),
        (40, 55, STALE_TEMPERATURE, (ReasonCode.OUTDOOR_TEMPERATURE_STALE,)),
        # Two inputs unusable, the third unfavourable.
        (
            None,
            None,
            5,
            (ReasonCode.INDOOR_PM25_MISSING, ReasonCode.OUTDOOR_PM25_MISSING),
        ),
        (
            STALE_INDOOR,
            55,
            None,
            (ReasonCode.INDOOR_PM25_STALE, ReasonCode.OUTDOOR_TEMPERATURE_MISSING),
        ),
    ],
)
def test_unusable_input_gives_insufficient_data_despite_unfavourable_outdoor_air(
    indoor: float | Measurement | None,
    outdoor: float | Measurement | None,
    temperature: float | Measurement | None,
    reasons: tuple[ReasonCode, ...],
) -> None:
    """No verdict is given while a critical input is missing, stale or invalid."""
    decision = evaluate_ventilation(
        snapshot(indoor=indoor, outdoor=outdoor, temperature=temperature)
    )

    assert decision.verdict is Verdict.INSUFFICIENT_DATA
    assert decision.reasons == reasons
    assert decision.explanation.startswith("Not enough data for a recommendation: ")
    assert "Avoid ventilating" not in decision.explanation


def test_explanation_names_the_unusable_input_when_it_is_cold_outside() -> None:
    decision = evaluate_ventilation(snapshot(indoor=None, outdoor=8, temperature=5))

    assert decision.explanation == (
        "Not enough data for a recommendation: "
        "indoor PM2.5 is missing (no sensor is selected; "
        "choose one under Configure on the integration's page)."
    )


def test_clean_indoor_air_needs_no_action_whatever_the_moderate_outdoor_air() -> None:
    decision = evaluate_ventilation(snapshot(indoor=10, outdoor=20, temperature=18))

    assert decision.verdict is Verdict.NO_ACTION_NEEDED
    assert decision.explanation == (
        "No need to ventilate: indoor PM2.5 is 10 μg/m³ (below 25)."
    )


def test_outdoor_air_between_the_limits_gives_no_recommendation() -> None:
    decision = evaluate_ventilation(snapshot(indoor=40, outdoor=20, temperature=18))

    assert decision.verdict is Verdict.NO_RECOMMENDATION
    assert decision.reasons == (
        ReasonCode.INDOOR_PM25_ELEVATED,
        ReasonCode.OUTDOOR_PM25_MODERATE,
    )
    assert decision.explanation == (
        "No recommendation: indoor PM2.5 is 40 μg/m³ (at or above 25), but outdoor "
        "PM2.5 is forecast at 20 μg/m³, between the limit for clean air (15) and "
        "the limit for polluted air (25)."
    )


@pytest.mark.parametrize(
    ("status", "reason", "code", "detail"),
    [
        (
            Status.MISSING,
            Reason.NOT_CONFIGURED,
            ReasonCode.INDOOR_PM25_MISSING,
            "missing (no sensor is selected; "
            "choose one under Configure on the integration's page)",
        ),
        (
            Status.MISSING,
            Reason.ENTITY_NOT_FOUND,
            ReasonCode.INDOOR_PM25_MISSING,
            "missing (the selected sensor does not exist)",
        ),
        (
            Status.MISSING,
            Reason.UNAVAILABLE,
            ReasonCode.INDOOR_PM25_MISSING,
            "missing (the sensor is unavailable)",
        ),
        (
            Status.MISSING,
            Reason.UNKNOWN,
            ReasonCode.INDOOR_PM25_MISSING,
            "missing (the sensor has no value yet)",
        ),
        (
            Status.STALE,
            Reason.TOO_OLD,
            ReasonCode.INDOOR_PM25_STALE,
            "stale (the last value is too old)",
        ),
        (
            Status.INVALID,
            Reason.NOT_NUMERIC,
            ReasonCode.INDOOR_PM25_INVALID,
            "invalid (the value is not a number)",
        ),
        (
            Status.INVALID,
            Reason.UNSUPPORTED_UNIT,
            ReasonCode.INDOOR_PM25_INVALID,
            "invalid (the unit is not supported)",
        ),
        (
            Status.INVALID,
            Reason.OUT_OF_RANGE,
            ReasonCode.INDOOR_PM25_INVALID,
            "invalid (the value is implausible)",
        ),
        (
            Status.INVALID,
            Reason.FUTURE_TIMESTAMP,
            ReasonCode.INDOOR_PM25_INVALID,
            "invalid (its time lies in the future)",
        ),
    ],
)
def test_unusable_indoor_pm25(
    status: Status, reason: Reason, code: ReasonCode, detail: str
) -> None:
    indoor = unusable(Quantity.PM25, status, reason, value=40.0)

    decision = evaluate_ventilation(snapshot(indoor=indoor))

    assert decision.verdict is Verdict.INSUFFICIENT_DATA
    assert decision.reasons == (code,)
    assert decision.explanation == (
        f"Not enough data for a recommendation: indoor PM2.5 is {detail}."
    )


def test_stale_value_is_not_used_even_though_it_is_still_known() -> None:
    """A stale outdoor reading of 55 must not produce advice against ventilating."""
    stale = unusable(
        Quantity.PM25,
        Status.STALE,
        Reason.TOO_OLD,
        Source.AIR_QUALITY_FORECAST,
        value=55.0,
    )

    decision = evaluate_ventilation(snapshot(outdoor=stale))

    assert decision.verdict is Verdict.INSUFFICIENT_DATA


def test_every_unusable_input_is_named() -> None:
    decision = evaluate_ventilation(
        snapshot(
            indoor=unusable(Quantity.PM25, Status.STALE, Reason.TOO_OLD, value=40.0),
            outdoor=None,
            temperature=unusable(
                Quantity.TEMPERATURE,
                Status.MISSING,
                Reason.PERIOD_NOT_COVERED,
                Source.WEATHER_FORECAST,
            ),
        )
    )

    assert decision.verdict is Verdict.INSUFFICIENT_DATA
    assert decision.reasons == (
        ReasonCode.INDOOR_PM25_STALE,
        ReasonCode.OUTDOOR_PM25_MISSING,
        ReasonCode.OUTDOOR_TEMPERATURE_MISSING,
    )
    assert decision.explanation == (
        "Not enough data for a recommendation: "
        "indoor PM2.5 is stale (the last value is too old); "
        "outdoor PM2.5 is missing (SkyLuma has not delivered it); "
        "the outdoor temperature is missing (the forecast does not cover the present)."
    )


def test_unknown_temperature_blocks_a_recommendation() -> None:
    """Without a temperature, cold cannot be ruled out."""
    decision = evaluate_ventilation(snapshot(indoor=40, outdoor=8, temperature=None))

    assert decision.verdict is Verdict.INSUFFICIENT_DATA
    assert decision.reasons == (ReasonCode.OUTDOOR_TEMPERATURE_MISSING,)


def test_fresh_measurement_without_a_value_counts_as_missing() -> None:
    broken = Measurement(
        quantity=Quantity.PM25, status=Status.FRESH, source=Source.SENSOR
    )

    decision = evaluate_ventilation(snapshot(indoor=broken))

    assert decision.verdict is Verdict.INSUFFICIENT_DATA
    assert decision.reasons == (ReasonCode.INDOOR_PM25_MISSING,)
    assert decision.explanation == (
        "Not enough data for a recommendation: indoor PM2.5 is missing."
    )


def test_forecast_temperature_is_named_as_a_forecast() -> None:
    forecast = fresh(Quantity.TEMPERATURE, 18.0, Source.WEATHER_FORECAST)

    decision = evaluate_ventilation(snapshot(temperature=forecast))

    assert "the outdoor temperature is forecast at 18 °C" in decision.explanation
    assert decision.outdoor_temperature.source is Source.WEATHER_FORECAST
    assert decision.outdoor_pm25.source is Source.AIR_QUALITY_FORECAST
    assert decision.indoor_pm25.source is Source.SENSOR


def test_decision_carries_its_inputs_thresholds_and_times() -> None:
    given = snapshot(
        indoor=fresh(Quantity.PM25, 40.0, valid_for=timedelta(minutes=4)),
        outdoor=8,
        temperature=18,
    )

    decision = evaluate_ventilation(given)

    assert decision.decided_at == NOW
    assert decision.thresholds == VentilationThresholds(
        indoor_pm25=25.0,
        outdoor_pm25_clean=15.0,
        outdoor_pm25_polluted=25.0,
        outdoor_temperature_min=12.0,
    )
    assert decision.indoor_pm25 is given.indoor.pm25
    assert decision.outdoor_pm25 is given.outdoor.pm25
    assert decision.outdoor_temperature is given.outdoor.temperature
    assert decision.indoor_pm25.status is Status.FRESH
    assert decision.indoor_pm25.measured_at == NOW - timedelta(minutes=5)
    # The indoor reading is the first input that has to be judged again.
    assert decision.valid_until == NOW + timedelta(minutes=4)


def test_decision_without_fresh_inputs_has_nothing_to_wait_for() -> None:
    decision = evaluate_ventilation(
        snapshot(indoor=None, outdoor=None, temperature=None)
    )

    assert decision.valid_until is None
    assert len(decision.reasons) == 3


def test_same_input_gives_the_same_decision() -> None:
    thresholds = VentilationThresholds(outdoor_temperature_min=14.0)

    first = evaluate_ventilation(snapshot(), thresholds)
    second = evaluate_ventilation(snapshot(), thresholds)

    assert first == second
    with pytest.raises(FrozenInstanceError):
        first.verdict = Verdict.VENTILATE  # type: ignore[misc]


def test_minimum_temperature_can_be_raised() -> None:
    """At 12.5 °C the recommendation turns into advice once the minimum is 13 °C."""
    given = snapshot(indoor=40, outdoor=8, temperature=12.5)

    default = evaluate_ventilation(given)
    raised = evaluate_ventilation(
        given, VentilationThresholds(outdoor_temperature_min=13.0)
    )

    assert default.verdict is Verdict.VENTILATE
    assert raised.verdict is Verdict.DO_NOT_VENTILATE
    assert raised.reason is ReasonCode.OUTDOOR_TEMPERATURE_TOO_LOW
    assert "(below 13)" in raised.explanation
    assert raised.thresholds.outdoor_temperature_min == 13.0


def test_pm25_thresholds_can_be_changed() -> None:
    thresholds = VentilationThresholds(
        indoor_pm25=50.0, outdoor_pm25_clean=5.0, outdoor_pm25_polluted=10.0
    )

    assert (
        evaluate_ventilation(snapshot(indoor=40), thresholds).verdict
        is Verdict.NO_ACTION_NEEDED
    )
    assert (
        evaluate_ventilation(snapshot(indoor=60, outdoor=8), thresholds).verdict
        is Verdict.NO_RECOMMENDATION
    )
    assert (
        evaluate_ventilation(snapshot(indoor=60, outdoor=10), thresholds).verdict
        is Verdict.DO_NOT_VENTILATE
    )


def test_equal_outdoor_limits_leave_no_band_between_them() -> None:
    thresholds = VentilationThresholds(
        outdoor_pm25_clean=20.0, outdoor_pm25_polluted=20.0
    )

    assert (
        evaluate_ventilation(snapshot(outdoor=19.9), thresholds).verdict
        is Verdict.VENTILATE
    )
    assert (
        evaluate_ventilation(snapshot(outdoor=20), thresholds).verdict
        is Verdict.DO_NOT_VENTILATE
    )


@pytest.mark.parametrize(
    "limits",
    [
        {"outdoor_pm25_clean": 30.0},
        {"outdoor_pm25_polluted": 10.0},
        {"indoor_pm25": -1.0},
        {"outdoor_pm25_clean": -1.0},
        {"outdoor_temperature_min": float("nan")},
        {"indoor_pm25": float("inf")},
    ],
)
def test_inconsistent_thresholds_are_rejected(limits: dict[str, float]) -> None:
    with pytest.raises(ValueError, match=r"limit|finite"):
        VentilationThresholds(**limits)


def test_absolute_humidity() -> None:
    assert absolute_humidity(20, 50) == pytest.approx(8.65, abs=0.05)
    assert absolute_humidity(0, 100) == pytest.approx(4.85, abs=0.05)
    assert absolute_humidity(30, 0) == 0


@pytest.mark.parametrize(
    ("outdoor_humidity", "note"),
    [
        (
            60,
            " Outdoor air holds less moisture than indoor air (9.2 against 10.1 g/m³).",
        ),
        (
            90,
            " Outdoor air holds no less moisture than indoor air "
            "(13.8 against 10.1 g/m³).",
        ),
    ],
)
def test_humidity_difference_is_reported_but_does_not_change_the_verdict(
    outdoor_humidity: float, note: str
) -> None:
    decision = evaluate_ventilation(
        snapshot(
            indoor_temperature=22,
            indoor_humidity=52,
            outdoor_humidity=outdoor_humidity,
        )
    )

    assert decision.verdict is Verdict.VENTILATE
    assert decision.explanation.endswith("(at least 12)." + note)
    assert decision.indoor_absolute_humidity == pytest.approx(10.1, abs=0.05)
    assert decision.outdoor_absolute_humidity is not None


def test_humidity_is_left_out_when_a_part_is_unknown() -> None:
    decision = evaluate_ventilation(
        snapshot(indoor_temperature=22, outdoor_humidity=60)
    )

    assert decision.indoor_absolute_humidity is None
    assert decision.outdoor_absolute_humidity is not None
    assert "moisture" not in decision.explanation


@pytest.fixture
def outdoor(
    environment_response: dict[str, Any], weather_response: dict[str, Any]
) -> OutdoorData:
    """Return SkyLuma answers saying 8 μg/m³ and 18 °C, received at 12:18:41."""
    received_at = datetime(2026, 12, 26, 12, 18, 41, tzinfo=UTC)
    environment_response["hourly"][0]["pm25"] = 8.0
    weather_response["current"]["temperature"] = 18.0
    for hour in weather_response["hourly"]:
        hour["temperature"] = 18.0
    return OutdoorData(
        environment=EnvironmentData.from_api(environment_response),
        environment_received_at=received_at,
        weather=WeatherData.from_api(weather_response),
        weather_received_at=received_at,
    )


def reading(state: str, unit: str, minutes_ago: float = 1) -> SensorReading:
    reported_at = NOW - timedelta(minutes=minutes_ago)
    return SensorReading(
        state=state, unit=unit, reported_at=reported_at, changed_at=reported_at
    )


@pytest.mark.parametrize(
    ("state", "unit", "verdict"),
    [
        ("40", "μg/m³", Verdict.VENTILATE),
        ("40", "µg/m³", Verdict.VENTILATE),
        ("0.04", "mg/m³", Verdict.VENTILATE),
        ("0.025", "mg/m³", Verdict.VENTILATE),
        ("0.02", "mg/m³", Verdict.NO_ACTION_NEEDED),
        ("40", "ppm", Verdict.INSUFFICIENT_DATA),
    ],
)
def test_indoor_pm25_units_are_normalized_before_the_rules(
    outdoor: OutdoorData, state: str, unit: str, verdict: Verdict
) -> None:
    built = build_snapshot(
        now=NOW, indoor={Quantity.PM25: reading(state, unit)}, outdoor=outdoor
    )

    assert evaluate_ventilation(built).verdict is verdict


def test_indoor_temperature_in_fahrenheit_is_normalized_for_humidity(
    outdoor: OutdoorData,
) -> None:
    built = build_snapshot(
        now=NOW,
        indoor={
            Quantity.PM25: reading("40", "μg/m³"),
            Quantity.TEMPERATURE: reading("71.6", "°F"),
            Quantity.HUMIDITY: reading("52", "%"),
        },
        outdoor=outdoor,
    )

    decision = evaluate_ventilation(built)

    assert decision.verdict is Verdict.VENTILATE
    assert decision.indoor_absolute_humidity == pytest.approx(10.1, abs=0.05)


def test_recommendation_becomes_insufficient_data_when_the_indoor_reading_expires(
    outdoor: OutdoorData,
) -> None:
    indoor = {Quantity.PM25: reading("40", "μg/m³", minutes_ago=60)}

    def verdict_after(age: timedelta) -> Verdict:
        built = build_snapshot(now=NOW + age, indoor=indoor, outdoor=outdoor)
        return evaluate_ventilation(built).verdict

    assert verdict_after(timedelta(hours=1)) is Verdict.VENTILATE
    assert verdict_after(timedelta(hours=1, seconds=1)) is Verdict.INSUFFICIENT_DATA


def test_recommendation_becomes_insufficient_data_when_air_quality_expires(
    outdoor: OutdoorData,
) -> None:
    """The answers arrived at 12:18:41, so air quality is stale after 14:18:41."""

    def decide(now: datetime) -> Decision:
        just_reported = SensorReading(
            state="40", unit="μg/m³", reported_at=now, changed_at=now
        )
        return evaluate_ventilation(
            build_snapshot(
                now=now, indoor={Quantity.PM25: just_reported}, outdoor=outdoor
            )
        )

    at_the_limit = decide(datetime(2026, 12, 26, 14, 18, 41, tzinfo=UTC))
    expired = decide(datetime(2026, 12, 26, 14, 18, 42, tzinfo=UTC))

    # The 14:00 forecast hour applies: 5.2 μg/m³.
    assert at_the_limit.verdict is Verdict.VENTILATE
    assert at_the_limit.outdoor_pm25.value == 5.2
    assert at_the_limit.outdoor_temperature.source is Source.WEATHER_FORECAST
    assert at_the_limit.valid_until == datetime(2026, 12, 26, 14, 18, 41, tzinfo=UTC)
    assert expired.verdict is Verdict.INSUFFICIENT_DATA
    assert expired.reasons == (ReasonCode.OUTDOOR_PM25_STALE,)
