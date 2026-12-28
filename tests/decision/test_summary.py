"""The one line under the ventilation advice."""

import pytest

from custom_components.skyluma.context import Measurement, Quantity, Reason, Status
from custom_components.skyluma.decision import (
    FAHRENHEIT,
    evaluate_ventilation,
    summarize_decision,
)

from .conftest import snapshot, unusable


@pytest.mark.parametrize(
    ("indoor", "outdoor", "temperature", "verdict", "expected"),
    [
        (40, 8, 18, "ventilate", "High indoor PM2.5 · 40 μg/m³"),
        (8, 8, 18, "no_action_needed", "Low indoor PM2.5 · 8 μg/m³"),
        (40, 20, 18, "no_recommendation", "Outdoor PM2.5 · 20 μg/m³"),
        (40, 31.5, 18, "do_not_ventilate", "High outdoor PM2.5 · 31.5 μg/m³"),
        (40, 8, 8, "do_not_ventilate", "Too cold outside · 8 °C"),
        (40, 31, 8, "do_not_ventilate", "High outdoor PM2.5 · Too cold outside"),
    ],
)
def test_deciding_factor_with_its_value(
    indoor: float, outdoor: float, temperature: float, verdict: str, expected: str
) -> None:
    decision = evaluate_ventilation(
        snapshot(indoor=indoor, outdoor=outdoor, temperature=temperature)
    )

    assert decision.verdict == verdict
    assert summarize_decision(decision) == expected


def test_temperature_in_fahrenheit() -> None:
    decision = evaluate_ventilation(snapshot(temperature=8))

    assert summarize_decision(decision, temperature_unit=FAHRENHEIT) == (
        "Too cold outside · 46.4 °F"
    )


def problem(status: Status, reason: Reason) -> Measurement:
    return unusable(Quantity.PM25, status, reason)


@pytest.mark.parametrize(
    ("status", "reason", "expected"),
    [
        (Status.MISSING, Reason.NOT_CONFIGURED, "No indoor PM2.5 sensor selected"),
        (Status.MISSING, Reason.ENTITY_NOT_FOUND, "Indoor PM2.5 sensor not found"),
        (Status.MISSING, Reason.ENTITY_REMOVED, "Indoor PM2.5 sensor was removed"),
        (Status.MISSING, Reason.ENTITY_DISABLED, "Indoor PM2.5 sensor is disabled"),
        (Status.MISSING, Reason.ENTITY_REPLACED, "Indoor PM2.5 sensor was replaced"),
        (Status.MISSING, Reason.UNAVAILABLE, "No indoor PM2.5 data"),
        (Status.STALE, Reason.TOO_OLD, "Old indoor PM2.5 data"),
        (Status.INVALID, Reason.NOT_NUMERIC, "Invalid indoor PM2.5 data"),
    ],
)
def test_what_is_missing(status: Status, reason: Reason, expected: str) -> None:
    decision = evaluate_ventilation(snapshot(indoor=problem(status, reason)))

    assert summarize_decision(decision) == expected


def test_further_problems_are_counted() -> None:
    nothing = evaluate_ventilation(
        snapshot(indoor=None, outdoor=None, temperature=None)
    )
    no_temperature = evaluate_ventilation(snapshot(temperature=None))

    assert summarize_decision(nothing) == "No indoor PM2.5 sensor selected · 2 more"
    assert summarize_decision(no_temperature) == "No outdoor temperature data"
