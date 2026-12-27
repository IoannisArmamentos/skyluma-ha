"""Tests for putting a decision into words."""

import pytest

from custom_components.skyluma.context import Quantity, Reason, Source, Status
from custom_components.skyluma.decision import (
    DIRECT_PHRASES,
    FAHRENHEIT,
    PHRASES,
    VentilationThresholds,
    evaluate_ventilation,
    explain,
)
from custom_components.skyluma.decision.explanation import ENGLISH

from .conftest import fresh, snapshot, unusable


def test_engine_explains_in_english_and_celsius() -> None:
    decision = evaluate_ventilation(snapshot(indoor=40, outdoor=8, temperature=12.5))

    assert explain(decision) == decision.explanation
    assert "estimated at 12.5 °C (at least 12)" in decision.explanation


def test_temperatures_in_fahrenheit() -> None:
    """Only temperatures are converted; the decision itself stays in °C."""
    decision = evaluate_ventilation(snapshot(indoor=40, outdoor=8, temperature=12.5))

    assert explain(decision, temperature_unit=FAHRENHEIT) == (
        "Ventilate briefly: indoor PM2.5 is 40 μg/m³ (at or above 25), "
        "outdoor PM2.5 is forecast at 8 μg/m³ (at or below 15) and "
        "the outdoor temperature is estimated at 54.5 °F (at least 53.6)."
    )
    assert decision.outdoor_temperature.value == 12.5


def test_learned_minimum_in_fahrenheit() -> None:
    decision = evaluate_ventilation(
        snapshot(indoor=40, outdoor=8, temperature=12.5),
        VentilationThresholds(outdoor_temperature_adjustment=1.0),
    )

    assert explain(decision, temperature_unit=FAHRENHEIT) == (
        "Avoid ventilating because of the low outdoor temperature: "
        "the outdoor temperature is estimated at 54.5 °F "
        "(below 55.4, raised from 53.6 by your feedback)."
    )


def test_forecast_temperature_and_pollution_in_fahrenheit() -> None:
    decision = evaluate_ventilation(
        snapshot(
            indoor=40,
            outdoor=60,
            temperature=fresh(Quantity.TEMPERATURE, 5.0, Source.WEATHER_FORECAST),
        )
    )

    assert explain(decision, temperature_unit=FAHRENHEIT) == (
        "Avoid ventilating because of outdoor air pollution and "
        "the low outdoor temperature: "
        "outdoor PM2.5 is forecast at 60 μg/m³ (at or above 25) and "
        "the outdoor temperature is forecast at 41 °F (below 53.6)."
    )


@pytest.mark.parametrize(
    ("indoor", "outdoor", "expected"),
    [
        (10, 8, "No need to ventilate: indoor PM2.5 is 10 μg/m³ (below 25)."),
        (
            40,
            20,
            "No recommendation: indoor PM2.5 is 40 μg/m³ (at or above 25), but "
            "outdoor PM2.5 is forecast at 20 μg/m³, between the limit for clean "
            "air (15) and the limit for polluted air (25).",
        ),
    ],
)
def test_texts_without_a_temperature_do_not_depend_on_the_unit(
    indoor: float, outdoor: float, expected: str
) -> None:
    decision = evaluate_ventilation(
        snapshot(indoor=indoor, outdoor=outdoor, temperature=18)
    )

    assert explain(decision) == expected
    assert explain(decision, temperature_unit=FAHRENHEIT) == expected


def test_every_reason_for_unusable_data_has_a_phrase() -> None:
    for reason in Reason:
        decision = evaluate_ventilation(
            snapshot(
                indoor=unusable(Quantity.PM25, Status.INVALID, reason),
                outdoor=8,
                temperature=18,
            )
        )

        assert explain(decision) == (
            "Not enough data for a recommendation: "
            f"indoor PM2.5 is invalid ({ENGLISH[f'why_{reason}']})."
        )


def test_another_catalogue_replaces_the_wording_and_falls_back_to_english() -> None:
    """A translation is a second catalogue; what it lacks stays English."""
    decision = evaluate_ventilation(snapshot(indoor=10, outdoor=8, temperature=18))
    phrases = {"no_action_needed": "Lüften ist nicht nötig: {indoor}."}

    assert explain(decision, phrases=phrases) == (
        "Lüften ist nicht nötig: indoor PM2.5 is 10 μg/m³ (below 25)."
    )


def test_english_is_the_catalogue_of_the_language_code_en() -> None:
    assert PHRASES["en"] is ENGLISH


def test_without_a_server_only_the_phrases_naming_one_differ() -> None:
    assert DIRECT_PHRASES.keys() == PHRASES.keys()
    direct = DIRECT_PHRASES["en"]
    assert {key for key in ENGLISH if direct[key] != ENGLISH[key]} == {
        "why_no_data",
        "why_value_not_reported",
    }
    assert not any("SkyLuma" in phrase for phrase in direct.values())
