"""Tests for humidity as a reason to ventilate, inside Home Assistant."""

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant, State
from homeassistant.data_entry_flow import InvalidData
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import (
    CONF_INDOOR_HUMIDITY,
    CONF_INDOOR_HUMIDITY_THRESHOLD,
    CONF_INDOOR_PM25,
    CONF_INDOOR_TEMPERATURE,
)

from .conftest import (
    advance,
    configure_options,
    form_fields,
    make_entry,
    reported_earlier,
    setup_integration,
)

pytestmark = pytest.mark.usefixtures("recorded_time")

RECOMMENDATION = "sensor.skyluma_home_ventilation_recommendation"
REASON = "sensor.skyluma_home_ventilation_reason"
FEEDBACK = "sensor.skyluma_home_feedback"
MINIMUM = "sensor.skyluma_home_minimum_outdoor_temperature"
PM25, TEMPERATURE, HUMIDITY = "sensor.pm25", "sensor.temperature", "sensor.humidity"
UNITS = {PM25: "μg/m³", TEMPERATURE: "°C", HUMIDITY: "%"}
CLASSES = {PM25: "pm25", TEMPERATURE: "temperature", HUMIDITY: "humidity"}
SENSORS = {
    CONF_INDOOR_PM25: PM25,
    CONF_INDOOR_TEMPERATURE: TEMPERATURE,
    CONF_INDOOR_HUMIDITY: HUMIDITY,
}


def report(hass: HomeAssistant, **values: float | str) -> None:
    """Let the indoor sensors report."""
    for name, value in values.items():
        entity_id = f"sensor.{name}"
        hass.states.async_set(
            entity_id,
            str(value),
            {
                "device_class": CLASSES[entity_id],
                "unit_of_measurement": UNITS[entity_id],
            },
        )


async def start(hass: HomeAssistant, serve, **options: Any) -> MockConfigEntry:
    """Set up a humid room with drier air outside.

    The recorded forecast has 80 % outdoors. At 14 °C that is 9.6 g/m³, against
    13.6 g/m³ for 22 °C and 70 % indoors.
    """
    serve(outdoor_pm25=8, temperature=14)
    report(hass, pm25=8, temperature=22, humidity=70)
    entry = make_entry({**SENSORS, CONF_INDOOR_HUMIDITY_THRESHOLD: 60.0, **options})
    await setup_integration(hass, entry)
    return entry


async def say(hass: HomeAssistant, **values: float | str) -> str:
    report(hass, **values)
    await hass.async_block_till_done()
    return state(hass).state


def state(hass: HomeAssistant, entity_id: str = RECOMMENDATION) -> State:
    found = hass.states.get(entity_id)
    assert found is not None
    return found


async def test_recommendation_with_its_attributes(hass: HomeAssistant, serve) -> None:
    await start(hass, serve)

    recommendation = state(hass)
    assert recommendation.state == "ventilate"
    assert recommendation.attributes["summary"] == "High indoor humidity · 70%"
    assert recommendation.attributes["reasons"][0] == "indoor_humidity_high"
    assert recommendation.attributes["indoor_humidity"] == 70.0
    assert recommendation.attributes["indoor_humidity_status"] == "fresh"
    assert recommendation.attributes["indoor_humidity_threshold"] == 60.0
    assert state(hass, REASON).state == "indoor_humidity_high"


async def test_without_the_limit_the_same_room_needs_no_action(
    hass: HomeAssistant, serve
) -> None:
    serve(outdoor_pm25=8, temperature=14)
    report(hass, pm25=8, temperature=22, humidity=70)
    await setup_integration(hass, make_entry(SENSORS))

    recommendation = state(hass)
    assert recommendation.state == "no_action_needed"
    assert recommendation.attributes["reasons"] == ["indoor_pm25_acceptable"]
    assert recommendation.attributes["summary"] == "Low indoor PM2.5 · 8 μg/m³"
    assert recommendation.attributes["indoor_humidity_threshold"] is None


async def test_without_a_pm25_sensor(hass: HomeAssistant, serve) -> None:
    entry = await start(hass, serve)
    hass.config_entries.async_update_entry(
        entry,
        options={k: v for k, v in entry.options.items() if k != CONF_INDOOR_PM25},
    )
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert state(hass).state == "ventilate"
    assert state(hass).attributes["explanation"].endswith("PM2.5 is not measured.")

    assert await say(hass, humidity="unavailable") == "insufficient_data"
    assert state(hass).attributes["reasons"] == ["indoor_humidity_missing"]


async def test_unavailable_pm25_sensor_is_insufficient_data(
    hass: HomeAssistant, serve
) -> None:
    await start(hass, serve)

    assert await say(hass, pm25="unavailable") == "insufficient_data"
    assert state(hass).attributes["reasons"] == ["indoor_pm25_missing"]


async def test_advice_goes_on_until_the_lower_limit(hass: HomeAssistant, serve) -> None:
    await start(hass, serve)

    told = [await say(hass, humidity=value) for value in (59, 56, 55, 54.9, 59.9, 61)]

    # At 22 °C, 55 % still is 1.02 g/m³ more than outdoors, and 61 % 2.18.
    assert told == ["ventilate"] * 3 + ["no_action_needed"] * 2 + ["ventilate"]


async def test_steady_humidity_between_the_limits_of_a_low_threshold(
    hass: HomeAssistant, serve, freezer: FrozenDateTimeFactory
) -> None:
    """A limit of 50 % and a steady 52 % are one recommendation, not many."""
    await start(hass, serve, **{CONF_INDOOR_HUMIDITY_THRESHOLD: 50.0})
    report(hass, temperature=24, humidity=52)
    await hass.async_block_till_done()
    began = state(hass, FEEDBACK).attributes["recommended_at"]

    for _ in range(12):
        await advance(hass, freezer, timedelta(minutes=1))
        assert await say(hass, pm25=8, temperature=24, humidity=52) == "ventilate"

    assert state(hass, FEEDBACK).attributes["recommended_at"] == began


async def test_dropout_interrupts_the_advice_and_is_named(
    hass: HomeAssistant, serve
) -> None:
    await start(hass, serve)
    began = state(hass, FEEDBACK).attributes["recommended_at"]
    assert await say(hass, humidity=57) == "ventilate"

    assert await say(hass, humidity="unavailable") == "no_action_needed"
    attributes = state(hass).attributes
    assert attributes["summary"] == "Low indoor PM2.5 · Humidity not checked"
    assert attributes["reasons"] == [
        "indoor_pm25_acceptable",
        "indoor_humidity_missing",
    ]
    assert attributes["indoor_humidity"] is None
    assert attributes["indoor_humidity_status"] == "missing"

    # The next reading is judged as if none had been missing.
    assert await say(hass, humidity=57) == "ventilate"
    assert state(hass, FEEDBACK).attributes["recommended_at"] == began

    # Once a reading says that it is over, the lower limits no longer hold.
    assert await say(hass, humidity=54) == "no_action_needed"
    assert await say(hass, humidity="unavailable") == "no_action_needed"
    assert await say(hass, humidity=57) == "no_action_needed"


async def test_reading_that_grows_old_ends_the_advice(
    hass: HomeAssistant, serve, freezer: FrozenDateTimeFactory
) -> None:
    await start(hass, serve)
    reported_earlier(hass, HUMIDITY, 105)

    await advance(hass, freezer, timedelta(minutes=10))
    report(hass, pm25=8, temperature=22)
    await advance(hass, freezer, timedelta(minutes=5, seconds=2))

    assert state(hass).state == "no_action_needed"
    assert state(hass).attributes["indoor_humidity_status"] == "stale"


async def test_change_of_the_humidity_alone_is_shown(
    hass: HomeAssistant, serve
) -> None:
    """Also while no temperature is there to make moisture of it."""
    await start(hass, serve)
    await say(hass, temperature="unavailable")

    await say(hass, humidity=71)

    assert state(hass).attributes["indoor_humidity"] == 71.0


async def test_too_cold_on_humidity_advice_raises_the_shared_minimum(
    hass: HomeAssistant, serve
) -> None:
    """The one minimum temperature serves both reasons."""
    await start(hass, serve)

    for _ in range(3):
        assert await say(hass, humidity=70) == "ventilate"
        await hass.services.async_call(
            "button",
            "press",
            {"entity_id": "button.skyluma_home_too_cold"},
            blocking=True,
        )
        await say(hass, humidity=40)

    assert state(hass, MINIMUM).state == "13.0"


async def test_temperatures_in_fahrenheit(hass: HomeAssistant, serve) -> None:
    hass.config.units = US_CUSTOMARY_SYSTEM
    await start(hass, serve)

    attributes = state(hass).attributes
    assert attributes["temperature_unit"] == "°F"
    assert attributes["indoor_absolute_humidity"] == 13.55
    assert "estimated at 57.2 °F (at least 53.6)" in attributes["explanation"]


async def test_no_request_more_than_without_the_limit(
    hass: HomeAssistant,
    serve,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    await start(hass, serve)
    asked = aioclient_mock.call_count
    assert asked == 2

    for minute in range(20):
        await advance(hass, freezer, timedelta(minutes=1))
        await say(hass, pm25=8, temperature=22, humidity=50 + minute)

    assert aioclient_mock.call_count == asked


async def test_option_is_empty_until_set_and_off_again_when_cleared(
    hass: HomeAssistant, serve
) -> None:
    serve(outdoor_pm25=8, temperature=14)
    report(hass, pm25=8, temperature=22, humidity=70)
    entry = make_entry(SENSORS)
    await setup_integration(hass, entry)

    async def save(**limit: float) -> Any:
        """Save the form; return what it suggested for the limit."""
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        field = next(
            key for key in form_fields(flow) if key == CONF_INDOOR_HUMIDITY_THRESHOLD
        )
        result = await configure_options(hass, flow["flow_id"], SENSORS | limit)
        assert result["type"] == "create_entry"
        await hass.async_block_till_done()
        return (field.description or {}).get("suggested_value")

    # Saving the form as it is does not switch humidity on.
    assert await save() is None
    assert CONF_INDOOR_HUMIDITY_THRESHOLD not in entry.options
    assert state(hass).state == "no_action_needed"

    assert await save(**{CONF_INDOOR_HUMIDITY_THRESHOLD: 60}) is None
    assert entry.options[CONF_INDOOR_HUMIDITY_THRESHOLD] == 60
    assert state(hass).state == "ventilate"

    assert await save() == 60
    assert CONF_INDOOR_HUMIDITY_THRESHOLD not in entry.options
    assert state(hass).state == "no_action_needed"


@pytest.mark.parametrize("limit", [39, 91])
async def test_option_out_of_range_is_refused(
    hass: HomeAssistant, serve, limit: float
) -> None:
    entry = await start(hass, serve)
    flow = await hass.config_entries.options.async_init(entry.entry_id)

    with pytest.raises(InvalidData):
        await configure_options(
            hass, flow["flow_id"], SENSORS | {CONF_INDOOR_HUMIDITY_THRESHOLD: limit}
        )
