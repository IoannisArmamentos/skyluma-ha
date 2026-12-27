"""Tests for instances that use Fahrenheit.

Decisions and stored values stay in °C; only what the user sees and enters
follows the unit system of the instance.
"""

from typing import Any

from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant, State
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.skyluma.const import (
    CONF_INDOOR_PM25,
    CONF_MIN_OUTDOOR_TEMPERATURE,
    DOMAIN,
)

from .conftest import configure_options, form_fields, make_entry, setup_integration

pytestmark = pytest.mark.usefixtures("recorded_time")

RECOMMENDATION = "sensor.skyluma_home_ventilation_recommendation"
MINIMUM = "sensor.skyluma_home_minimum_outdoor_temperature"
INDOOR = "sensor.living_room_pm25"
PM25_ATTRIBUTES = {"device_class": "pm25", "unit_of_measurement": "μg/m³"}


@pytest.fixture(autouse=True)
def fahrenheit(hass: HomeAssistant) -> None:
    """Make the instance use the US customary unit system."""
    hass.config.units = US_CUSTOMARY_SYSTEM


async def start(hass: HomeAssistant, **options: Any) -> MockConfigEntry:
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    entry = make_entry({CONF_INDOOR_PM25: INDOOR, **options})
    await setup_integration(hass, entry)
    return entry


def state(hass: HomeAssistant, entity_id: str = RECOMMENDATION) -> State:
    found = hass.states.get(entity_id)
    assert found is not None
    return found


async def learn_one_degree(hass: HomeAssistant) -> None:
    for _ in range(3):
        hass.states.async_set(INDOOR, "10", PM25_ATTRIBUTES)
        await hass.async_block_till_done()
        hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
        await hass.async_block_till_done()
        await hass.services.async_call(
            "button",
            "press",
            {ATTR_ENTITY_ID: "button.skyluma_home_too_cold"},
            blocking=True,
        )
    await hass.async_block_till_done()


async def test_recommendation_is_explained_in_fahrenheit(
    hass: HomeAssistant, serve
) -> None:
    serve(outdoor_pm25=8, temperature=12.5)
    entry = await start(hass)

    attributes = state(hass).attributes
    assert state(hass).state == "ventilate"
    assert attributes["explanation"] == (
        "Ventilate briefly: indoor PM2.5 is 40 μg/m³ (at or above 25), "
        "outdoor PM2.5 is forecast at 8 μg/m³ (at or below 15) and "
        "the outdoor temperature is estimated at 54.5 °F (at least 53.6)."
    )
    assert attributes["outdoor_temperature"] == 54.5
    assert attributes["min_outdoor_temperature"] == 53.6
    assert attributes["temperature_unit"] == "°F"
    # The rule itself still works with 12.5 °C against 12 °C.
    decision = entry.runtime_data.context.decision
    assert decision.outdoor_temperature.value == 12.5
    assert decision.thresholds.effective_outdoor_temperature_min == 12.0


async def test_learned_minimum_is_shown_in_fahrenheit(
    hass: HomeAssistant, serve
) -> None:
    serve(outdoor_pm25=8, temperature=12.5)
    await start(hass)

    await learn_one_degree(hass)

    assert state(hass).state == "do_not_ventilate"
    assert state(hass).attributes["explanation"] == (
        "Avoid ventilating because of the low outdoor temperature: "
        "the outdoor temperature is estimated at 54.5 °F "
        "(below 55.4, raised from 53.6 by your feedback)."
    )
    minimum = state(hass, MINIMUM)
    assert minimum.state == "55.4"
    assert minimum.attributes["unit_of_measurement"] == "°F"
    assert minimum.attributes["configured_minimum"] == 53.6
    # One degree Celsius is a difference of 1.8 °F, not 33.8 °F.
    assert minimum.attributes["learned_adjustment"] == 1.8
    assert minimum.attributes["last_change_from"] == 53.6
    assert minimum.attributes["last_change_to"] == 55.4
    assert minimum.attributes["temperature_unit"] == "°F"


async def test_options_show_and_take_the_minimum_in_fahrenheit(
    hass: HomeAssistant, serve
) -> None:
    serve(temperature=18)
    entry = await start(hass)

    result = await hass.config_entries.options.async_init(entry.entry_id)

    field = next(
        key for key in form_fields(result) if str(key) == CONF_MIN_OUTDOOR_TEMPERATURE
    )
    selector = form_fields(result)[field].config
    assert field.default() == 53.6
    assert (selector["min"], selector["max"]) == (-22.0, 104.0)
    assert selector["unit_of_measurement"] == "°F"

    result = await configure_options(
        hass,
        result["flow_id"],
        {CONF_INDOOR_PM25: INDOOR, CONF_MIN_OUTDOOR_TEMPERATURE: 50},
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_MIN_OUTDOOR_TEMPERATURE] == 10.0
    assert state(hass, MINIMUM).state == "50.0"

    # The stored value is what the form shows the next time.
    result = await hass.config_entries.options.async_init(entry.entry_id)
    suggested = {
        str(key): key.description["suggested_value"]
        for key in form_fields(result)
        if key.description
    }
    assert suggested[CONF_MIN_OUTDOOR_TEMPERATURE] == 50.0


async def test_saving_the_options_unchanged_keeps_what_was_learned(
    hass: HomeAssistant, serve
) -> None:
    """53.6 °F converted back must not pass for a new minimum."""
    serve(temperature=18)
    entry = await start(hass, **{CONF_MIN_OUTDOOR_TEMPERATURE: 12.3})
    await learn_one_degree(hass)
    assert state(hass, MINIMUM).attributes["learned_adjustment"] == 1.8

    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await configure_options(
        hass,
        result["flow_id"],
        # 12.3 °C is shown as 54.1 °F, which is 12.28 °C.
        {CONF_INDOOR_PM25: INDOOR, CONF_MIN_OUTDOOR_TEMPERATURE: 54.1},
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_MIN_OUTDOOR_TEMPERATURE] == 12.3
    assert state(hass, MINIMUM).attributes["learned_adjustment"] == 1.8
    assert hass.config_entries.async_entries(DOMAIN) == [entry]
