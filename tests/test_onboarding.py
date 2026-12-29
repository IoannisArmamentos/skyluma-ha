"""From the setup dialog to the advice, with the entry really set up."""

from typing import Any

from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_LATITUDE, CONF_LOCATION, CONF_LONGITUDE, CONF_URL
from homeassistant.core import HomeAssistant
import pytest

from custom_components.skyluma.const import (
    CONF_HUMIDITY_ADVICE,
    CONF_INDOOR_HUMIDITY,
    CONF_INDOOR_HUMIDITY_THRESHOLD,
    CONF_INDOOR_TEMPERATURE,
    DOMAIN,
)
from custom_components.skyluma.decision import ReasonCode, Verdict

from .conftest import (
    LATITUDE,
    LONGITUDE,
    URL,
    configure_flow,
    configure_options,
    form_fields,
)

pytestmark = pytest.mark.usefixtures("recorded_time", "mock_skyluma")

SENSORS = {
    CONF_INDOOR_TEMPERATURE: "sensor.living_room_temperature",
    CONF_INDOOR_HUMIDITY: "sensor.living_room_humidity",
}


async def set_up(hass: HomeAssistant, answer: dict[str, Any]) -> Any:
    """Add a location with a warm, humid room and return its entry."""
    for option, value, device_class, unit in (
        (CONF_INDOOR_TEMPERATURE, "24", "temperature", "°C"),
        (CONF_INDOOR_HUMIDITY, "75", "humidity", "%"),
    ):
        hass.states.async_set(
            SENSORS[option],
            value,
            {"device_class": device_class, "unit_of_measurement": unit},
        )
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    for given in (
        {
            CONF_LOCATION: {CONF_LATITUDE: LATITUDE, CONF_LONGITUDE: LONGITUDE},
            CONF_URL: URL,
        },
        SENSORS,
        answer,
    ):
        result = await configure_flow(hass, result["flow_id"], given)
    await hass.async_block_till_done()
    return result["result"]


async def test_declined_humidity_plays_no_part(hass: HomeAssistant) -> None:
    entry = await set_up(hass, {})

    context = entry.runtime_data.context
    assert context.thresholds.indoor_humidity is None
    assert context.decision.verdict is Verdict.INSUFFICIENT_DATA
    assert ReasonCode.INDOOR_PM25_MISSING in context.decision.reasons


async def test_accepted_humidity_decides_without_a_pm25_sensor(
    hass: HomeAssistant, serve: Any
) -> None:
    serve(temperature=14.0)

    entry = await set_up(
        hass, {CONF_HUMIDITY_ADVICE: True, CONF_INDOOR_HUMIDITY_THRESHOLD: 60}
    )

    context = entry.runtime_data.context
    assert context.thresholds.indoor_humidity == 60
    assert context.decision.verdict is Verdict.VENTILATE

    # The options form shows the limit and can turn it off again.
    result = await hass.config_entries.options.async_init(entry.entry_id)
    limit = next(
        key for key in form_fields(result) if key == CONF_INDOOR_HUMIDITY_THRESHOLD
    )
    assert limit.description == {"suggested_value": 60}
    await configure_options(hass, result["flow_id"], SENSORS)
    await hass.async_block_till_done()
    assert CONF_INDOOR_HUMIDITY_THRESHOLD not in entry.options
    assert entry.runtime_data.context.thresholds.indoor_humidity is None
