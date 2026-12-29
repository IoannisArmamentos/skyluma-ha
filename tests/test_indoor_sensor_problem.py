"""The attribute that says why the ventilation advice lacks an indoor reading."""

import json
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant
import pytest

from custom_components.skyluma.const import (
    CONF_INDOOR_HUMIDITY,
    CONF_INDOOR_HUMIDITY_THRESHOLD,
    CONF_INDOOR_PM25,
    CONF_INDOOR_TEMPERATURE,
)
from custom_components.skyluma.context import Reason

from .conftest import make_entry, reported_earlier, setup_integration

pytestmark = pytest.mark.usefixtures("recorded_time")

RECOMMENDATION = "sensor.skyluma_home_ventilation_recommendation"
FEEDBACK = "sensor.skyluma_home_feedback"
PM25, WARMTH, HUMIDITY = "sensor.room_pm25", "sensor.room_warmth", "sensor.room_rh"
UNITS = {PM25: "μg/m³", WARMTH: "°C", HUMIDITY: "%"}


def report(hass: HomeAssistant, entity_id: str, value: str) -> None:
    hass.states.async_set(entity_id, value, {"unit_of_measurement": UNITS[entity_id]})


async def start(hass: HomeAssistant, **options: Any) -> None:
    await setup_integration(hass, make_entry(options))


def problem(hass: HomeAssistant) -> str | None:
    state = hass.states.get(RECOMMENDATION)
    assert state is not None
    # There is something to do about a sensor exactly while one is waited for.
    waits = state.state == "insufficient_data" and any(
        reason.startswith("indoor_") for reason in state.attributes["reasons"]
    )
    value: str | None = state.attributes["indoor_sensor_problem"]
    assert (value is not None) is waits
    return value


async def test_no_sensor_was_chosen(hass: HomeAssistant, serve) -> None:
    serve()
    await start(hass)
    assert problem(hass) == "not_configured"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("12", None),
        ("unavailable", "unavailable"),
        ("unknown", "unknown"),
        ("much", "not_numeric"),
        ("-4", "out_of_range"),
    ],
)
async def test_a_chosen_sensor(
    hass: HomeAssistant, serve, value: str, expected: str | None
) -> None:
    serve()
    report(hass, PM25, value)
    await start(hass, **{CONF_INDOOR_PM25: PM25})
    assert problem(hass) == expected


async def test_a_chosen_sensor_that_does_not_exist(hass: HomeAssistant, serve) -> None:
    serve()
    await start(hass, **{CONF_INDOOR_PM25: PM25})
    assert problem(hass) == "entity_not_found"


async def test_a_chosen_sensor_that_went_silent(hass: HomeAssistant, serve) -> None:
    serve()
    report(hass, PM25, "12")
    reported_earlier(hass, PM25, 121)
    await start(hass, **{CONF_INDOOR_PM25: PM25})
    assert problem(hass) == "too_old"


async def test_missing_outdoor_data_is_no_problem_of_a_sensor(
    hass: HomeAssistant, serve
) -> None:
    serve(outdoor_pm25=None)
    report(hass, PM25, "12")
    await start(hass, **{CONF_INDOOR_PM25: PM25})
    state = hass.states.get(RECOMMENDATION)
    assert state is not None
    assert state.state == "insufficient_data"
    assert problem(hass) is None


async def test_humidity_alone(hass: HomeAssistant, serve) -> None:
    """Without a PM2.5 sensor the advice waits for the two others."""
    serve()
    report(hass, HUMIDITY, "unavailable")
    options = {CONF_INDOOR_HUMIDITY: HUMIDITY, CONF_INDOOR_HUMIDITY_THRESHOLD: 60.0}
    await start(hass, **options)
    # The one that was never chosen has to be chosen in any case.
    assert problem(hass) == "not_configured"


async def test_humidity_alone_with_a_silent_sensor(hass: HomeAssistant, serve) -> None:
    serve()
    report(hass, WARMTH, "21")
    report(hass, HUMIDITY, "unavailable")
    options = {
        CONF_INDOOR_TEMPERATURE: WARMTH,
        CONF_INDOOR_HUMIDITY: HUMIDITY,
        CONF_INDOOR_HUMIDITY_THRESHOLD: 60.0,
    }
    await start(hass, **options)
    assert problem(hass) == "unavailable"

    report(hass, HUMIDITY, "50")
    await hass.async_block_till_done()
    assert problem(hass) is None


async def test_a_sensor_that_drops_out_leaves_the_advice_rateable(
    hass: HomeAssistant, serve
) -> None:
    """The dashboard card then offers both: the rating and a look at the sensor."""
    serve()
    report(hass, PM25, "40")
    await start(hass, **{CONF_INDOOR_PM25: PM25})
    feedback = hass.states.get(FEEDBACK)
    assert feedback is not None
    assert feedback.state == "active"

    report(hass, PM25, "unavailable")
    await hass.async_block_till_done()

    feedback = hass.states.get(FEEDBACK)
    assert feedback is not None
    assert feedback.state == "previous"
    assert problem(hass) == "unavailable"
    await hass.services.async_call(
        "button", "press", {"entity_id": "button.skyluma_home_too_cold"}, blocking=True
    )
    feedback = hass.states.get(FEEDBACK)
    assert feedback is not None
    assert (feedback.state, feedback.attributes["ratings"]) == ("already_rated", 1)


def test_every_problem_has_words() -> None:
    path = Path("custom_components/skyluma/translations/en.json")
    sensors = json.loads(path.read_text(encoding="utf-8"))["entity"]["sensor"]
    attributes = sensors["ventilation_recommendation"]["state_attributes"]
    # Reasons that only the forecast can have.
    outdoor = {"no_data", "value_not_reported", "period_not_covered"}
    assert set(attributes["indoor_sensor_problem"]["state"]) == set(Reason) - outdoor
