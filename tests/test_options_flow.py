"""Tests for selecting the indoor sensors."""

from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, InvalidData
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import (
    CONF_INDOOR_HUMIDITY,
    CONF_INDOOR_HUMIDITY_THRESHOLD,
    CONF_INDOOR_PM25,
    CONF_INDOOR_PM25_THRESHOLD,
    CONF_INDOOR_PRESSURE,
    CONF_INDOOR_SENSOR_IDS,
    CONF_INDOOR_TEMPERATURE,
    CONF_MIN_OUTDOOR_TEMPERATURE,
    CONF_OUTDOOR_PM25_CLEAN_THRESHOLD,
    CONF_OUTDOOR_PM25_POLLUTED_THRESHOLD,
)
from custom_components.skyluma.context import Quantity
from custom_components.skyluma.decision import VentilationThresholds, Verdict

from .conftest import configure_options, form_fields, make_entry, setup_integration

pytestmark = pytest.mark.usefixtures("recorded_time", "mock_skyluma")

PM25 = "sensor.living_room_pm25"
TEMPERATURE = "sensor.living_room_temperature"
HUMIDITY = "sensor.living_room_humidity"
PRESSURE = "sensor.living_room_pressure"

DEFAULT_LIMITS = {
    CONF_INDOOR_PM25_THRESHOLD: 25.0,
    CONF_OUTDOOR_PM25_CLEAN_THRESHOLD: 15.0,
    CONF_OUTDOOR_PM25_POLLUTED_THRESHOLD: 25.0,
    CONF_MIN_OUTDOOR_TEMPERATURE: 12.0,
}


@pytest.fixture(autouse=True)
def sensors(hass: HomeAssistant, recorded_time: object) -> None:
    """Create the kind of sensors a Zigbee air monitor provides."""
    for entity_id, value, device_class, unit in (
        (PM25, "40", "pm25", "μg/m³"),
        (TEMPERATURE, "21.5", "temperature", "°C"),
        (HUMIDITY, "48", "humidity", "%"),
        (PRESSURE, "1009", "atmospheric_pressure", "hPa"),
    ):
        hass.states.async_set(
            entity_id,
            value,
            {"device_class": device_class, "unit_of_measurement": unit},
        )


async def submit(
    hass: HomeAssistant, entry: MockConfigEntry, user_input: dict[str, Any]
) -> dict[str, Any]:
    """Open the options flow of an entry and submit its form."""
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"
    result = await configure_options(hass, result["flow_id"], user_input)
    await hass.async_block_till_done()
    return result


async def test_select_all_sensors(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)
    assert mock_config_entry.runtime_data.context.sensors == {}
    options = {
        CONF_INDOOR_PM25: PM25,
        CONF_INDOOR_TEMPERATURE: TEMPERATURE,
        CONF_INDOOR_HUMIDITY: HUMIDITY,
        CONF_INDOOR_PRESSURE: PRESSURE,
    }

    result = await submit(hass, mock_config_entry, options)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert mock_config_entry.options == {**options, **DEFAULT_LIMITS}
    # The entry was reloaded and now follows the selected sensors.
    assert mock_config_entry.state is ConfigEntryState.LOADED
    context = mock_config_entry.runtime_data.context
    assert context.sensors == {
        Quantity.PM25: PM25,
        Quantity.TEMPERATURE: TEMPERATURE,
        Quantity.HUMIDITY: HUMIDITY,
        Quantity.PRESSURE: PRESSURE,
    }
    assert context.snapshot.indoor.pm25.value == 40.0
    assert context.snapshot.indoor.pressure.value == 1009.0


async def test_no_sensor_is_required(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """The limits can be saved by someone who has no indoor sensor."""
    await setup_integration(hass, mock_config_entry)

    result = await submit(
        hass, mock_config_entry, {**DEFAULT_LIMITS, CONF_INDOOR_PM25_THRESHOLD: 30.0}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert mock_config_entry.options == {
        **DEFAULT_LIMITS,
        CONF_INDOOR_PM25_THRESHOLD: 30.0,
    }
    assert mock_config_entry.state is ConfigEntryState.LOADED
    context = mock_config_entry.runtime_data.context
    assert context.sensors == {}
    assert context.thresholds.indoor_pm25 == 30.0
    # Without indoor PM2.5 there is still no recommendation, and it says why.
    assert context.decision.verdict is Verdict.INSUFFICIENT_DATA
    assert context.snapshot.indoor.pm25.reason == "not_configured"
    assert "no sensor is selected" in context.explanation
    # The outdoor values do not depend on it.
    assert context.snapshot.outdoor.pm25.value == 4.3


async def test_other_sensors_without_pm25(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)

    result = await submit(
        hass,
        mock_config_entry,
        {CONF_INDOOR_TEMPERATURE: TEMPERATURE, CONF_INDOOR_HUMIDITY: HUMIDITY},
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    context = mock_config_entry.runtime_data.context
    assert context.sensors == {
        Quantity.TEMPERATURE: TEMPERATURE,
        Quantity.HUMIDITY: HUMIDITY,
    }
    assert context.decision.verdict is Verdict.INSUFFICIENT_DATA
    assert context.decision.indoor_absolute_humidity is not None


async def test_pm25_sensor_added_later_then_cleared(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)
    await submit(hass, mock_config_entry, {**DEFAULT_LIMITS})

    await submit(hass, mock_config_entry, {CONF_INDOOR_PM25: PM25, **DEFAULT_LIMITS})
    context = mock_config_entry.runtime_data.context
    assert context.sensors == {Quantity.PM25: PM25}
    assert context.decision.verdict is not Verdict.INSUFFICIENT_DATA

    # The form now suggests the sensor. Clearing the field leaves it out of
    # what is submitted, and it must not come back from the stored options.
    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    suggested = {
        str(key): key.description["suggested_value"]
        for key in form_fields(result)
        if key.description
    }
    assert suggested[CONF_INDOOR_PM25] == PM25
    result = await configure_options(
        hass, result["flow_id"], {**DEFAULT_LIMITS, CONF_MIN_OUTDOOR_TEMPERATURE: 14.0}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert mock_config_entry.options == {
        **DEFAULT_LIMITS,
        CONF_MIN_OUTDOOR_TEMPERATURE: 14.0,
    }
    context = mock_config_entry.runtime_data.context
    assert context.sensors == {}
    assert context.decision.verdict is Verdict.INSUFFICIENT_DATA
    assert context.snapshot.indoor.pm25.reason == "not_configured"

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    assert CONF_INDOOR_PM25 not in {
        str(key)
        for key in form_fields(result)
        if key.description and "suggested_value" in key.description
    }


async def test_sensor_that_no_longer_exists_can_be_cleared_or_replaced(
    hass: HomeAssistant,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: "sensor.gone", **DEFAULT_LIMITS})
    await setup_integration(hass, entry)

    # Submitting the form unchanged names the missing sensor and is refused.
    result = await submit(
        hass, entry, {CONF_INDOOR_PM25: "sensor.gone", **DEFAULT_LIMITS}
    )
    assert result["errors"] == {CONF_INDOOR_PM25: "entity_not_found"}

    await submit(hass, entry, {**DEFAULT_LIMITS})
    assert entry.options == DEFAULT_LIMITS

    await submit(hass, entry, {CONF_INDOOR_PM25: PM25, **DEFAULT_LIMITS})
    assert entry.runtime_data.context.snapshot.indoor.pm25.value == 40.0


async def test_change_and_clear_sensors(hass: HomeAssistant) -> None:
    entry = make_entry(
        {
            CONF_INDOOR_PM25: PM25,
            CONF_INDOOR_TEMPERATURE: TEMPERATURE,
            CONF_MIN_OUTDOOR_TEMPERATURE: 14.0,
        }
    )
    await setup_integration(hass, entry)
    hass.states.async_set(
        "sensor.bedroom_pm25",
        "12",
        {"device_class": "pm25", "unit_of_measurement": "μg/m³"},
    )

    result = await hass.config_entries.options.async_init(entry.entry_id)
    suggested = {
        str(key): key.description["suggested_value"]
        for key in form_fields(result)
        if key.description
    }
    assert suggested == {
        CONF_INDOOR_PM25: PM25,
        CONF_INDOOR_TEMPERATURE: TEMPERATURE,
        CONF_MIN_OUTDOOR_TEMPERATURE: 14.0,
    }

    result = await configure_options(
        hass, result["flow_id"], {CONF_INDOOR_PM25: "sensor.bedroom_pm25"}
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    # A limit that is left out of the submitted form returns to its default.
    assert entry.options == {CONF_INDOOR_PM25: "sensor.bedroom_pm25", **DEFAULT_LIMITS}
    context = entry.runtime_data.context
    assert context.sensors == {Quantity.PM25: "sensor.bedroom_pm25"}
    assert context.snapshot.indoor.pm25.value == 12.0
    assert context.snapshot.indoor.temperature.reason == "not_configured"


@pytest.mark.parametrize(
    ("attributes", "error"),
    [
        (
            {"device_class": "temperature", "unit_of_measurement": "°C"},
            "wrong_device_class",
        ),
        (
            {"device_class": "pm10", "unit_of_measurement": "μg/m³"},
            "wrong_device_class",
        ),
        ({"device_class": "pm25", "unit_of_measurement": "ppm"}, "unsupported_unit"),
        ({"unit_of_measurement": "lx"}, "unsupported_unit"),
        ({}, "unknown_measurement"),
    ],
)
async def test_unsuitable_sensor_is_rejected(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    attributes: dict[str, str],
    error: str,
) -> None:
    await setup_integration(hass, mock_config_entry)
    hass.states.async_set("sensor.other", "5", attributes)

    result = await submit(hass, mock_config_entry, {CONF_INDOOR_PM25: "sensor.other"})

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_INDOOR_PM25: error}
    assert mock_config_entry.options == {}

    # The form can be corrected and submitted again.
    result = await configure_options(hass, result["flow_id"], {CONF_INDOOR_PM25: PM25})
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_errors_are_reported_per_field(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)

    result = await submit(
        hass,
        mock_config_entry,
        {
            CONF_INDOOR_PM25: PM25,
            CONF_INDOOR_TEMPERATURE: HUMIDITY,
            CONF_INDOOR_HUMIDITY: "sensor.removed",
        },
    )

    assert result["errors"] == {
        CONF_INDOOR_TEMPERATURE: "wrong_device_class",
        CONF_INDOOR_HUMIDITY: "entity_not_found",
    }


async def test_entity_of_another_domain_is_rejected_by_the_selector(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)
    hass.states.async_set("light.kitchen", "on")
    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)

    with pytest.raises(InvalidData):
        await configure_options(
            hass, result["flow_id"], {CONF_INDOOR_PM25: "light.kitchen"}
        )


async def test_sensor_without_device_class_is_accepted_by_its_unit(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)
    hass.states.async_set("sensor.template_pm", "9", {"unit_of_measurement": "µg/m³"})

    result = await submit(
        hass, mock_config_entry, {CONF_INDOOR_PM25: "sensor.template_pm"}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_generic_pressure_device_class_is_accepted(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)
    hass.states.async_set(
        "sensor.zha_pressure",
        "1009",
        {"device_class": "pressure", "unit_of_measurement": "hPa"},
    )

    result = await submit(
        hass,
        mock_config_entry,
        {CONF_INDOOR_PM25: PM25, CONF_INDOOR_PRESSURE: "sensor.zha_pressure"},
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_unavailable_sensor_is_accepted_when_the_registry_describes_it(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_config_entry: MockConfigEntry,
) -> None:
    """A sensor that is offline right now can still be selected."""
    await setup_integration(hass, mock_config_entry)
    registered = entity_registry.async_get_or_create(
        "sensor",
        "zigbee",
        "air-monitor-pm25",
        suggested_object_id="air_monitor_pm25",
        original_device_class="pm25",
        unit_of_measurement="μg/m³",
    )
    hass.states.async_set(registered.entity_id, "unavailable")

    result = await submit(
        hass, mock_config_entry, {CONF_INDOOR_PM25: registered.entity_id}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    measurement = mock_config_entry.runtime_data.context.snapshot.indoor.pm25
    assert (measurement.status, measurement.reason) == ("missing", "unavailable")


async def test_registered_sensor_of_another_kind_is_rejected_while_unavailable(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    registered = entity_registry.async_get_or_create(
        "sensor",
        "zigbee",
        "air-monitor-voc",
        original_device_class="volatile_organic_compounds",
    )

    result = await submit(
        hass, mock_config_entry, {CONF_INDOOR_PM25: registered.entity_id}
    )

    assert result["errors"] == {CONF_INDOOR_PM25: "wrong_device_class"}


async def test_no_outgoing_request_for_sensor_selection(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Validating sensors is local, and the reload uses what was just fetched."""
    await setup_integration(hass, mock_config_entry)
    mock_skyluma.mock_calls.clear()

    await submit(hass, mock_config_entry, {CONF_INDOOR_PM25: PM25})

    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert mock_skyluma.mock_calls == []
    assert mock_config_entry.runtime_data.context.snapshot.outdoor.pm25.value == 4.3


async def test_limits_default_to_the_documented_values(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)
    assert mock_config_entry.runtime_data.context.thresholds == VentilationThresholds(
        indoor_pm25=25.0,
        outdoor_pm25_clean=15.0,
        outdoor_pm25_polluted=25.0,
        outdoor_temperature_min=12.0,
    )

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)

    defaults = {
        str(key): key.default()
        for key in form_fields(result)
        if str(key) in DEFAULT_LIMITS
    }
    assert defaults == DEFAULT_LIMITS


async def test_changed_limits_are_applied_after_the_reload(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """The recorded answers say 4.3 μg/m³ and 11.3 °C; the indoor sensor says 40."""
    await setup_integration(hass, mock_config_entry)
    await submit(hass, mock_config_entry, {CONF_INDOOR_PM25: PM25})
    assert (
        mock_config_entry.runtime_data.context.decision.verdict
        is Verdict.DO_NOT_VENTILATE
    )

    result = await submit(
        hass,
        mock_config_entry,
        {
            CONF_INDOOR_PM25: PM25,
            CONF_INDOOR_PM25_THRESHOLD: 30,
            CONF_OUTDOOR_PM25_CLEAN_THRESHOLD: 10,
            CONF_OUTDOOR_PM25_POLLUTED_THRESHOLD: 20,
            CONF_MIN_OUTDOOR_TEMPERATURE: 10.5,
        },
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    context = mock_config_entry.runtime_data.context
    assert context.thresholds == VentilationThresholds(
        indoor_pm25=30.0,
        outdoor_pm25_clean=10.0,
        outdoor_pm25_polluted=20.0,
        outdoor_temperature_min=10.5,
    )
    assert context.decision.verdict is Verdict.VENTILATE
    state = hass.states.get("sensor.skyluma_home_ventilation_recommendation")
    assert state is not None
    assert state.state == "ventilate"
    assert state.attributes["min_outdoor_temperature"] == 10.5


async def test_clean_limit_above_polluted_limit_is_rejected(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)

    result = await submit(
        hass,
        mock_config_entry,
        {
            CONF_INDOOR_PM25: PM25,
            CONF_OUTDOOR_PM25_CLEAN_THRESHOLD: 30,
            CONF_OUTDOOR_PM25_POLLUTED_THRESHOLD: 25,
        },
    )

    assert result["type"] is FlowResultType.FORM
    # Reported for the section; the frontend shows no errors inside one.
    assert result["errors"] == {"limits": "clean_above_polluted"}
    assert mock_config_entry.options == {}
    # The limits are folded away until one of them is refused.
    assert result["data_schema"].schema["limits"].options == {"collapsed": False}

    result = await configure_options(
        hass,
        result["flow_id"],
        {
            CONF_INDOOR_PM25: PM25,
            CONF_OUTDOOR_PM25_CLEAN_THRESHOLD: 25,
            CONF_OUTDOOR_PM25_POLLUTED_THRESHOLD: 25,
        },
    )
    await hass.async_block_till_done()
    assert result["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.parametrize(
    ("option", "value"),
    [
        (CONF_INDOOR_PM25_THRESHOLD, 0),
        (CONF_INDOOR_PM25_THRESHOLD, 501),
        (CONF_OUTDOOR_PM25_CLEAN_THRESHOLD, -1),
        (CONF_OUTDOOR_PM25_POLLUTED_THRESHOLD, 0),
        (CONF_MIN_OUTDOOR_TEMPERATURE, -31),
        (CONF_MIN_OUTDOOR_TEMPERATURE, 41),
        (CONF_MIN_OUTDOOR_TEMPERATURE, "warm"),
    ],
)
async def test_limit_outside_its_range_is_rejected(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, option: str, value: Any
) -> None:
    await setup_integration(hass, mock_config_entry)
    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)

    with pytest.raises(InvalidData):
        await configure_options(
            hass, result["flow_id"], {CONF_INDOOR_PM25: PM25, option: value}
        )


async def test_own_outdoor_sensor_is_rejected_as_indoor_sensor(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """It measures nothing indoors, and following it would never come to rest."""
    await setup_integration(hass, mock_config_entry)

    result = await submit(
        hass, mock_config_entry, {CONF_INDOOR_PM25: "sensor.skyluma_home_outdoor_pm2_5"}
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_INDOOR_PM25: "own_sensor"}


async def test_options_remember_which_sensors_were_selected(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_config_entry: MockConfigEntry,
) -> None:
    """The registry ID is kept for sensors that have one, and follows changes."""
    first = entity_registry.async_get_or_create("sensor", "zigbee", "first")
    second = entity_registry.async_get_or_create("sensor", "zigbee", "second")
    for registered in (first, second):
        hass.states.async_set(
            registered.entity_id,
            "40",
            {"device_class": "pm25", "unit_of_measurement": "μg/m³"},
        )
    await setup_integration(hass, mock_config_entry)

    await submit(
        hass,
        mock_config_entry,
        {CONF_INDOOR_PM25: first.entity_id, CONF_INDOOR_TEMPERATURE: TEMPERATURE},
    )
    assert mock_config_entry.options[CONF_INDOOR_SENSOR_IDS] == {
        CONF_INDOOR_PM25: first.id
    }

    await submit(hass, mock_config_entry, {CONF_INDOOR_PM25: second.entity_id})
    assert mock_config_entry.options[CONF_INDOOR_SENSOR_IDS] == {
        CONF_INDOOR_PM25: second.id
    }

    # The form shows the sensors and limits, not what is kept beside them.
    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    assert CONF_INDOOR_SENSOR_IDS not in {str(key) for key in form_fields(result)}

    await submit(hass, mock_config_entry, {})
    assert CONF_INDOOR_SENSOR_IDS not in mock_config_entry.options


async def test_form_shows_the_sensors_and_folds_the_limits_away(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)

    schema = result["data_schema"].schema
    parts = {str(name): value for name, value in schema.items()}
    # The sensors come first, on their own; nothing was replaced, so nothing
    # is asked about that; the limits are folded away.
    assert list(parts) == [
        CONF_INDOOR_PM25,
        CONF_INDOOR_TEMPERATURE,
        CONF_INDOOR_HUMIDITY,
        CONF_INDOOR_PRESSURE,
        "limits",
    ]
    assert [str(key) for key in parts["limits"].schema.schema] == [
        CONF_INDOOR_PM25_THRESHOLD,
        CONF_OUTDOOR_PM25_CLEAN_THRESHOLD,
        CONF_OUTDOOR_PM25_POLLUTED_THRESHOLD,
        CONF_MIN_OUTDOOR_TEMPERATURE,
        CONF_INDOOR_HUMIDITY_THRESHOLD,
    ]
    assert parts["limits"].options == {"collapsed": True}


async def test_sections_are_not_stored(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry
) -> None:
    """The options keep the flat layout earlier versions wrote."""
    await setup_integration(hass, mock_config_entry)

    await submit(
        hass,
        mock_config_entry,
        {CONF_INDOOR_PM25: PM25, CONF_INDOOR_PM25_THRESHOLD: 30},
    )

    assert mock_config_entry.options == {
        **DEFAULT_LIMITS,
        CONF_INDOOR_PM25: PM25,
        CONF_INDOOR_PM25_THRESHOLD: 30,
    }
