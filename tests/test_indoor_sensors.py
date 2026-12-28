"""Tests for following the selected sensors through renames and removal."""

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryDisabler, ConfigEntryState
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED, STATE_UNAVAILABLE
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er, issue_registry as ir
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import (
    CONF_CONFIRM_REPLACED,
    CONF_INDOOR_HUMIDITY,
    CONF_INDOOR_PM25,
    CONF_INDOOR_PM25_THRESHOLD,
    CONF_INDOOR_SENSOR_IDS,
    CONF_INDOOR_TEMPERATURE,
    DOMAIN,
)
from custom_components.skyluma.context import Reason, Status
from custom_components.skyluma.manager import ABSENT_SENSOR_GRACE

from .conftest import (
    ENVIRONMENT_URL,
    WEATHER_URL,
    advance,
    configure_options,
    form_fields,
    make_entry,
    reported_earlier,
    setup_integration,
)

pytestmark = pytest.mark.usefixtures("recorded_time")

PM25_ATTRIBUTES = {"device_class": "pm25", "unit_of_measurement": "μg/m³"}
HUMIDITY_ATTRIBUTES = {"device_class": "humidity", "unit_of_measurement": "%"}
MONITOR = "sensor.air_monitor_pm25"
YAML_SENSOR = "sensor.template_pm25"


@pytest.fixture
def monitor(
    hass: HomeAssistant, entity_registry: er.EntityRegistry
) -> er.RegistryEntry:
    """Return the registry entry of an air monitor's PM2.5 sensor that reports."""
    registered = entity_registry.async_get_or_create(
        "sensor", "zigbee", "air-monitor-pm25", suggested_object_id="air_monitor_pm25"
    )
    assert registered.entity_id == MONITOR
    hass.states.async_set(MONITOR, "40", PM25_ATTRIBUTES)
    return registered


def issue(hass: HomeAssistant, entry: MockConfigEntry, problem: str) -> Any:
    """Return an entry's repair notice about its sensors, if there is one."""
    return ir.async_get(hass).async_get_issue(DOMAIN, f"{problem}_{entry.entry_id}")


def notices(hass: HomeAssistant, entry: MockConfigEntry) -> dict[str, str]:
    """Return the sensors named in the entry's repair notices, by problem."""
    found = {}
    for problem in (
        "indoor_sensor_missing",
        "indoor_sensor_disabled",
        "indoor_sensor_replaced",
    ):
        if (raised := issue(hass, entry, problem)) is not None:
            assert raised.translation_placeholders is not None
            assert raised.translation_placeholders["name"] == entry.title
            assert raised.severity is ir.IssueSeverity.WARNING
            found[problem.removeprefix("indoor_sensor_")] = (
                raised.translation_placeholders["entities"]
            )
    return found


def pm25(entry: MockConfigEntry) -> Any:
    """Return the indoor PM2.5 measurement of a loaded entry."""
    return entry.runtime_data.context.snapshot.indoor.pm25


def rename(
    hass: HomeAssistant, registry: er.EntityRegistry, old: str, new: str, value: str
) -> None:
    """Rename a registered sensor the way its integration would follow it."""
    registry.async_update_entity(old, new_entity_id=new)
    hass.states.async_remove(old)
    hass.states.async_set(new, value, PM25_ATTRIBUTES)


async def test_registry_id_is_remembered_at_setup(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    """Entries from before this was remembered learn it when they are set up."""
    entry = make_entry({CONF_INDOOR_PM25: MONITOR, CONF_INDOOR_HUMIDITY: YAML_SENSOR})
    hass.states.async_set(YAML_SENSOR, "48", HUMIDITY_ATTRIBUTES)

    await setup_integration(hass, entry)

    assert entry.options == {
        CONF_INDOOR_PM25: MONITOR,
        CONF_INDOOR_HUMIDITY: YAML_SENSOR,
        CONF_INDOOR_SENSOR_IDS: {CONF_INDOOR_PM25: monitor.id},
    }
    assert notices(hass, entry) == {}


async def test_rename_while_loaded(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)

    rename(hass, entity_registry, MONITOR, "sensor.kitchen_pm25", "41")
    await hass.async_block_till_done()

    assert entry.options[CONF_INDOOR_PM25] == "sensor.kitchen_pm25"
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: monitor.id}
    assert pm25(entry).value == 41.0
    assert notices(hass, entry) == {}


async def test_rename_while_skyluma_cannot_be_reached(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
    recorded_time: FrozenDateTimeFactory,
    monitor: er.RegistryEntry,
) -> None:
    """The entry is not loaded then, so the rename is not seen as it happens."""
    aioclient_mock.get(ENVIRONMENT_URL, status=502)
    aioclient_mock.get(WEATHER_URL, status=502)
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY

    rename(hass, entity_registry, MONITOR, "sensor.kitchen_pm25", "41")
    await hass.async_block_till_done()

    aioclient_mock.clear_requests()
    aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
    aioclient_mock.get(WEATHER_URL, json=weather_response)
    recorded_time.tick(timedelta(minutes=31))
    # The sensor has gone on reporting under its new name.
    hass.states.async_set(
        "sensor.kitchen_pm25", "41", PM25_ATTRIBUTES, force_update=True
    )
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert entry.options[CONF_INDOOR_PM25] == "sensor.kitchen_pm25"
    assert (pm25(entry).status, pm25(entry).value) == (Status.FRESH, 41.0)
    assert notices(hass, entry) == {}


async def test_rename_while_the_entry_is_disabled(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    await hass.config_entries.async_set_disabled_by(
        entry.entry_id, ConfigEntryDisabler.USER
    )
    await hass.async_block_till_done()

    rename(hass, entity_registry, MONITOR, "sensor.kitchen_pm25", "41")
    await hass.async_block_till_done()
    assert entry.options[CONF_INDOOR_PM25] == MONITOR

    await hass.config_entries.async_set_disabled_by(entry.entry_id, None)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert entry.options[CONF_INDOOR_PM25] == "sensor.kitchen_pm25"
    assert pm25(entry).value == 41.0


async def test_other_sensor_taking_the_old_name_is_not_mistaken_for_it(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    """The selected sensor is followed, not whatever is called like it now."""
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    await hass.config_entries.async_unload(entry.entry_id)

    rename(hass, entity_registry, MONITOR, "sensor.kitchen_pm25", "41")
    other = entity_registry.async_get_or_create(
        "sensor", "zigbee", "other-device", suggested_object_id="air_monitor_pm25"
    )
    assert other.entity_id == MONITOR
    hass.states.async_set(MONITOR, "7", PM25_ATTRIBUTES)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.options[CONF_INDOOR_PM25] == "sensor.kitchen_pm25"
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: monitor.id}
    assert pm25(entry).value == 41.0


async def test_removed_sensor_is_reported_and_can_be_replaced(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    assert notices(hass, entry) == {}

    entity_registry.async_remove(MONITOR)
    hass.states.async_remove(MONITOR)
    await hass.async_block_till_done()

    assert notices(hass, entry) == {"missing": f"`{MONITOR}`"}
    assert (pm25(entry).status, pm25(entry).reason) == (
        Status.MISSING,
        Reason.ENTITY_REMOVED,
    )
    # The selection is left as it is: it is the user's to change.
    assert entry.options[CONF_INDOOR_PM25] == MONITOR

    hass.states.async_set("sensor.bedroom_pm25", "12", PM25_ATTRIBUTES)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await configure_options(
        hass, result["flow_id"], {CONF_INDOOR_PM25: "sensor.bedroom_pm25"}
    )
    await hass.async_block_till_done()

    assert notices(hass, entry) == {}
    assert pm25(entry).value == 12.0
    assert CONF_INDOOR_SENSOR_IDS not in entry.options


async def test_notice_goes_when_the_selection_is_cleared(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    entity_registry.async_remove(MONITOR)
    hass.states.async_remove(MONITOR)
    await hass.async_block_till_done()
    assert "missing" in notices(hass, entry)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    await configure_options(hass, result["flow_id"], {})
    await hass.async_block_till_done()

    assert notices(hass, entry) == {}
    assert pm25(entry).reason is Reason.NOT_CONFIGURED


async def test_removed_sensor_is_still_reported_after_a_restart(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    """The notice does not need the removal to be witnessed."""
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    await hass.config_entries.async_unload(entry.entry_id)
    assert notices(hass, entry) == {}

    entity_registry.async_remove(MONITOR)
    hass.states.async_remove(MONITOR)
    hass.set_state(CoreState.starting)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert notices(hass, entry) == {"missing": f"`{MONITOR}`"}
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: monitor.id}


def explanation(hass: HomeAssistant) -> str:
    """Return what the recommendation says about itself."""
    state = hass.states.get("sensor.skyluma_home_ventilation_recommendation")
    assert state is not None
    assert state.state == "insufficient_data"
    return str(state.attributes["explanation"])


async def remove_and_replace(
    hass: HomeAssistant, registry: er.EntityRegistry, unique_id: str = "other-device"
) -> er.RegistryEntry:
    """Remove the monitor and register another entity under its entity ID."""
    registry.async_remove(MONITOR)
    hass.states.async_remove(MONITOR)
    await hass.async_block_till_done()
    other = registry.async_get_or_create(
        "sensor", "zigbee", unique_id, suggested_object_id="air_monitor_pm25"
    )
    assert other.entity_id == MONITOR
    hass.states.async_set(MONITOR, "7", PM25_ATTRIBUTES)
    await hass.async_block_till_done()
    return other


async def submit_options(
    hass: HomeAssistant, entry: MockConfigEntry, user_input: dict[str, Any]
) -> None:
    """Save the options form, with the limits as they are."""
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await configure_options(hass, result["flow_id"], user_input)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()


async def test_same_sensor_paired_again_is_recognised(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    """Home Assistant gives a returning entity its registry entry back."""
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    entity_registry.async_remove(MONITOR)
    hass.states.async_remove(MONITOR)
    await hass.async_block_till_done()
    assert notices(hass, entry) == {"missing": f"`{MONITOR}`"}

    again = entity_registry.async_get_or_create(
        "sensor", "zigbee", "air-monitor-pm25", suggested_object_id="air_monitor_pm25"
    )
    hass.states.async_set(MONITOR, "33", PM25_ATTRIBUTES)
    await hass.async_block_till_done()

    assert (again.id, again.entity_id) == (monitor.id, MONITOR)
    assert notices(hass, entry) == {}
    assert pm25(entry).value == 33.0
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: monitor.id}


async def test_other_entity_under_the_same_entity_id_is_not_adopted(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)

    other = await remove_and_replace(hass, entity_registry)

    assert other.id != monitor.id
    assert notices(hass, entry) == {"replaced": f"`{MONITOR}`"}
    # Its value is there, and it is not used.
    assert (pm25(entry).status, pm25(entry).reason, pm25(entry).value) == (
        Status.MISSING,
        Reason.ENTITY_REPLACED,
        None,
    )
    assert "was replaced by another entity" in explanation(hass)
    assert entry.options[CONF_INDOOR_PM25] == MONITOR
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: monitor.id}

    # Nor after its next report, a reload or a restart.
    hass.states.async_set(MONITOR, "8", PM25_ATTRIBUTES)
    await hass.async_block_till_done()
    assert pm25(entry).reason is Reason.ENTITY_REPLACED
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert pm25(entry).reason is Reason.ENTITY_REPLACED
    await hass.config_entries.async_unload(entry.entry_id)
    hass.set_state(CoreState.starting)
    assert await hass.config_entries.async_setup(entry.entry_id)
    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()
    assert pm25(entry).reason is Reason.ENTITY_REPLACED
    assert notices(hass, entry) == {"replaced": f"`{MONITOR}`"}
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: monitor.id}


async def test_entity_without_registry_entry_under_the_same_entity_id(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    """Whatever has the entity ID now, it is not the sensor that was selected."""
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    entity_registry.async_remove(MONITOR)
    hass.states.async_remove(MONITOR)
    await hass.async_block_till_done()

    hass.states.async_set(MONITOR, "7", PM25_ATTRIBUTES)
    await hass.async_block_till_done()

    assert notices(hass, entry) == {"replaced": f"`{MONITOR}`"}
    assert pm25(entry).reason is Reason.ENTITY_REPLACED

    hass.states.async_remove(MONITOR)
    await hass.async_block_till_done()
    assert notices(hass, entry) == {"missing": f"`{MONITOR}`"}
    assert pm25(entry).reason is Reason.ENTITY_REMOVED


async def test_saving_other_settings_does_not_confirm_a_replacement(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    await remove_and_replace(hass, entity_registry)

    # The form shows the entity ID as selected; it is sent back unchanged.
    result = await hass.config_entries.options.async_init(entry.entry_id)
    fields = {str(key): key for key in form_fields(result)}
    # Nothing is ticked beforehand.
    assert fields[CONF_CONFIRM_REPLACED].default() == []
    await submit_options(
        hass, entry, {CONF_INDOOR_PM25: MONITOR, CONF_INDOOR_PM25_THRESHOLD: 30}
    )

    assert entry.options[CONF_INDOOR_PM25_THRESHOLD] == 30
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: monitor.id}
    assert CONF_CONFIRM_REPLACED not in entry.options
    assert pm25(entry).reason is Reason.ENTITY_REPLACED
    assert notices(hass, entry) == {"replaced": f"`{MONITOR}`"}


async def test_replacement_is_used_once_the_user_confirms_it(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    other = await remove_and_replace(hass, entity_registry)

    await submit_options(
        hass,
        entry,
        {CONF_INDOOR_PM25: MONITOR, CONF_CONFIRM_REPLACED: [CONF_INDOOR_PM25]},
    )

    assert entry.options[CONF_INDOOR_PM25] == MONITOR
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: other.id}
    assert CONF_CONFIRM_REPLACED not in entry.options
    assert pm25(entry).value == 7.0
    assert notices(hass, entry) == {}
    # With nothing left to confirm, the form does not ask.
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert CONF_CONFIRM_REPLACED not in {str(key) for key in form_fields(result)}


async def test_replacement_without_registry_entry_can_be_confirmed(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    entity_registry.async_remove(MONITOR)
    hass.states.async_set(MONITOR, "7", PM25_ATTRIBUTES)
    await hass.async_block_till_done()
    assert "replaced" in notices(hass, entry)

    await submit_options(
        hass,
        entry,
        {CONF_INDOOR_PM25: MONITOR, CONF_CONFIRM_REPLACED: [CONF_INDOOR_PM25]},
    )

    assert CONF_INDOOR_SENSOR_IDS not in entry.options
    assert pm25(entry).value == 7.0
    assert notices(hass, entry) == {}


async def test_replacement_can_be_selected_after_clearing(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    """Selecting an entity is saying which one is meant, whatever its ID."""
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    other = await remove_and_replace(hass, entity_registry)

    await submit_options(hass, entry, {})
    assert CONF_INDOOR_PM25 not in entry.options
    assert CONF_INDOOR_SENSOR_IDS not in entry.options
    assert notices(hass, entry) == {}
    assert pm25(entry).reason is Reason.NOT_CONFIGURED

    await submit_options(hass, entry, {CONF_INDOOR_PM25: MONITOR})
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: other.id}
    assert pm25(entry).value == 7.0
    assert notices(hass, entry) == {}


async def test_another_sensor_can_be_selected_instead_of_the_replacement(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    await remove_and_replace(hass, entity_registry)
    bedroom = entity_registry.async_get_or_create("sensor", "zigbee", "bedroom")
    hass.states.async_set(bedroom.entity_id, "12", PM25_ATTRIBUTES)

    await submit_options(hass, entry, {CONF_INDOOR_PM25: bedroom.entity_id})

    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: bedroom.id}
    assert pm25(entry).value == 12.0
    assert notices(hass, entry) == {}


async def test_rename_of_the_replacement_is_not_followed(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    await remove_and_replace(hass, entity_registry)

    rename(hass, entity_registry, MONITOR, "sensor.hallway_pm25", "7")
    await hass.async_block_till_done()

    assert entry.options[CONF_INDOOR_PM25] == MONITOR
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: monitor.id}
    # Nothing has the entity ID any more: the sensor is simply gone.
    assert notices(hass, entry) == {"missing": f"`{MONITOR}`"}
    assert pm25(entry).reason is Reason.ENTITY_REMOVED


async def test_selection_without_known_identity_keeps_working(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    """Entries from before identities were remembered are taken as they are."""
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    assert CONF_INDOOR_SENSOR_IDS not in entry.options

    await setup_integration(hass, entry)

    assert pm25(entry).value == 40.0
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: monitor.id}
    assert notices(hass, entry) == {}


async def test_explanations_tell_the_cases_apart(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    recorded_time: FrozenDateTimeFactory,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    said: dict[str, str] = {}

    async def note(case: str, value: str | None = None) -> None:
        if value is not None:
            hass.states.async_set(MONITOR, value, PM25_ATTRIBUTES)
        await hass.async_block_till_done()
        said[case] = explanation(hass).removeprefix(
            "Not enough data for a recommendation: indoor PM2.5 is "
        )

    await note("unavailable", STATE_UNAVAILABLE)
    await note("no value", "unknown")
    await note("invalid", "not a number")
    hass.states.async_set(MONITOR, "40", PM25_ATTRIBUTES)
    reported_earlier(hass, MONITOR, 105)
    await advance(hass, recorded_time, timedelta(minutes=16))
    await note("stale")
    entity_registry.async_update_entity(
        MONITOR, disabled_by=er.RegistryEntryDisabler.USER
    )
    hass.states.async_remove(MONITOR)
    await note("disabled")
    entity_registry.async_update_entity(MONITOR, disabled_by=None)
    entity_registry.async_remove(MONITOR)
    await note("removed")
    await remove_and_replace_state(hass)
    await note("replaced")
    await submit_options(hass, entry, {})
    await note("not selected")

    assert said == {
        "unavailable": "missing (the sensor is unavailable).",
        "no value": "missing (the sensor has no value yet).",
        "invalid": "invalid (the value is not a number).",
        "stale": "stale (the last value is too old).",
        "disabled": (
            "missing (the selected sensor is disabled; "
            "enable it or select another under Configure)."
        ),
        "removed": (
            "missing (the selected sensor was removed; select another under Configure)."
        ),
        "replaced": (
            "missing (the selected sensor was replaced by another entity; "
            "confirm or change it under Configure)."
        ),
        "not selected": (
            "missing (no sensor is selected; "
            "choose one under Configure on the integration's page)."
        ),
    }
    assert len(set(said.values())) == len(said)


async def remove_and_replace_state(hass: HomeAssistant) -> None:
    """Let an entity without registry entry take the monitor's entity ID."""
    hass.states.async_set(MONITOR, "7", PM25_ATTRIBUTES)
    await hass.async_block_till_done()


async def test_disabled_sensor_is_reported_until_it_is_enabled(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)

    entity_registry.async_update_entity(
        MONITOR, disabled_by=er.RegistryEntryDisabler.USER
    )
    hass.states.async_remove(MONITOR)
    await hass.async_block_till_done()

    assert notices(hass, entry) == {"disabled": f"`{MONITOR}`"}
    assert pm25(entry).status is Status.MISSING

    entity_registry.async_update_entity(MONITOR, disabled_by=None)
    await hass.async_block_till_done()
    assert notices(hass, entry) == {}

    hass.states.async_set(MONITOR, "40", PM25_ATTRIBUTES)
    await hass.async_block_till_done()
    assert pm25(entry).value == 40.0


async def test_sensor_disabled_before_setup(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
) -> None:
    entity_registry.async_get_or_create(
        "sensor",
        "zigbee",
        "air-monitor-pm25",
        suggested_object_id="air_monitor_pm25",
        disabled_by=er.RegistryEntryDisabler.USER,
    )
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})

    await setup_integration(hass, entry)

    assert notices(hass, entry) == {"disabled": f"`{MONITOR}`"}


@pytest.mark.parametrize("value", [STATE_UNAVAILABLE, "unknown", "not a number"])
async def test_sensor_without_a_usable_value_is_not_a_configuration_problem(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
    value: str,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)

    hass.states.async_set(MONITOR, value, PM25_ATTRIBUTES)
    await advance(hass, recorded_time, timedelta(hours=3))

    assert pm25(entry).status is not Status.FRESH
    assert notices(hass, entry) == {}


async def test_registered_sensor_whose_integration_loads_later(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    recorded_time: FrozenDateTimeFactory,
    mock_skyluma: AiohttpClientMocker,
) -> None:
    """During startup the registry knows the sensor before it has a state."""
    entity_registry.async_get_or_create(
        "sensor", "zigbee", "air-monitor-pm25", suggested_object_id="air_monitor_pm25"
    )
    hass.set_state(CoreState.starting)
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    assert pm25(entry).reason is Reason.ENTITY_NOT_FOUND

    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await advance(hass, recorded_time, timedelta(minutes=10))
    assert notices(hass, entry) == {}

    hass.states.async_set(MONITOR, "40", PM25_ATTRIBUTES)
    await hass.async_block_till_done()
    assert pm25(entry).value == 40.0
    assert notices(hass, entry) == {}


async def test_entity_without_registry_entry_gets_time_to_appear(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    mock_skyluma: AiohttpClientMocker,
) -> None:
    """An entity defined in YAML without unique ID exists only as a state."""
    hass.set_state(CoreState.starting)
    entry = make_entry({CONF_INDOOR_PM25: YAML_SENSOR})
    await setup_integration(hass, entry)

    # However long the startup takes, nothing is reported during it.
    await advance(hass, recorded_time, timedelta(minutes=30))
    assert notices(hass, entry) == {}

    hass.set_state(CoreState.running)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await hass.async_block_till_done()
    await advance(hass, recorded_time, ABSENT_SENSOR_GRACE - timedelta(seconds=5))
    assert notices(hass, entry) == {}

    hass.states.async_set(YAML_SENSOR, "40", PM25_ATTRIBUTES)
    await advance(hass, recorded_time, timedelta(minutes=10))
    assert notices(hass, entry) == {}
    assert pm25(entry).value == 40.0


async def test_entity_without_registry_entry_that_never_appears(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    mock_skyluma: AiohttpClientMocker,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: YAML_SENSOR})
    await setup_integration(hass, entry)
    assert notices(hass, entry) == {}

    await advance(hass, recorded_time, ABSENT_SENSOR_GRACE + timedelta(seconds=2))
    assert notices(hass, entry) == {"missing": f"`{YAML_SENSOR}`"}

    # It resolves itself as soon as the entity is there.
    hass.states.async_set(YAML_SENSOR, "40", PM25_ATTRIBUTES)
    await hass.async_block_till_done()
    assert notices(hass, entry) == {}
    assert pm25(entry).value == 40.0


async def test_entity_that_is_briefly_gone_while_its_integration_reloads(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    mock_skyluma: AiohttpClientMocker,
) -> None:
    hass.states.async_set(YAML_SENSOR, "40", PM25_ATTRIBUTES)
    entry = make_entry({CONF_INDOOR_PM25: YAML_SENSOR})
    await setup_integration(hass, entry)

    hass.states.async_remove(YAML_SENSOR)
    await advance(hass, recorded_time, timedelta(seconds=20))
    assert notices(hass, entry) == {}
    hass.states.async_set(YAML_SENSOR, "41", PM25_ATTRIBUTES)

    await advance(hass, recorded_time, timedelta(minutes=10))
    assert notices(hass, entry) == {}

    # Gone for good, it is reported once the time to return has passed.
    hass.states.async_remove(YAML_SENSOR)
    await advance(hass, recorded_time, ABSENT_SENSOR_GRACE + timedelta(seconds=2))
    assert notices(hass, entry) == {"missing": f"`{YAML_SENSOR}`"}


async def test_two_sensors_with_different_problems(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    humidity = entity_registry.async_get_or_create(
        "sensor", "zigbee", "humidity", suggested_object_id="air_monitor_humidity"
    )
    hass.states.async_set(humidity.entity_id, "48", HUMIDITY_ATTRIBUTES)
    entry = make_entry(
        {CONF_INDOOR_PM25: MONITOR, CONF_INDOOR_HUMIDITY: humidity.entity_id}
    )
    await setup_integration(hass, entry)

    entity_registry.async_remove(MONITOR)
    hass.states.async_remove(MONITOR)
    entity_registry.async_update_entity(
        humidity.entity_id, disabled_by=er.RegistryEntryDisabler.USER
    )
    hass.states.async_remove(humidity.entity_id)
    await hass.async_block_till_done()

    assert notices(hass, entry) == {
        "missing": f"`{MONITOR}`",
        "disabled": f"`{humidity.entity_id}`",
    }


@pytest.mark.parametrize("how", ["unload", "remove"])
async def test_notices_go_with_the_entry(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
    how: str,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    entity_registry.async_remove(MONITOR)
    hass.states.async_remove(MONITOR)
    await hass.async_block_till_done()
    assert "missing" in notices(hass, entry)

    if how == "unload":
        await hass.config_entries.async_unload(entry.entry_id)
    else:
        await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()

    assert notices(hass, entry) == {}


async def test_no_sensor_selected_means_nothing_to_report(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)

    await advance(hass, recorded_time, timedelta(minutes=30))

    assert notices(hass, mock_config_entry) == {}
    assert mock_config_entry.options == {}


async def test_remembered_id_of_a_cleared_selection_is_dropped(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry(
        {
            CONF_INDOOR_HUMIDITY: YAML_SENSOR,
            CONF_INDOOR_SENSOR_IDS: {CONF_INDOOR_PM25: monitor.id},  # type: ignore[dict-item]
        }
    )
    hass.states.async_set(YAML_SENSOR, "48", HUMIDITY_ATTRIBUTES)

    await setup_integration(hass, entry)

    assert entry.options == {CONF_INDOOR_HUMIDITY: YAML_SENSOR}
    assert entry.runtime_data.context.snapshot.indoor.pm25.reason is (
        Reason.NOT_CONFIGURED
    )


async def test_entity_that_gets_a_registry_entry_later_is_remembered_then(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
) -> None:
    """As when a unique ID is added to an entity defined in YAML."""
    hass.states.async_set(YAML_SENSOR, "40", PM25_ATTRIBUTES)
    entry = make_entry({CONF_INDOOR_PM25: YAML_SENSOR})
    await setup_integration(hass, entry)
    assert CONF_INDOOR_SENSOR_IDS not in entry.options

    # Its integration is reloaded and creates it anew, now registered.
    hass.states.async_remove(YAML_SENSOR)
    registered = entity_registry.async_get_or_create(
        "sensor", "template", "now-with-unique-id", suggested_object_id="template_pm25"
    )
    hass.states.async_set(YAML_SENSOR, "40", PM25_ATTRIBUTES)
    await hass.async_block_till_done()

    assert registered.entity_id == YAML_SENSOR
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: registered.id}
    assert entry.state is ConfigEntryState.LOADED
    assert pm25(entry).value == 40.0
    assert notices(hass, entry) == {}


THERMOMETER = "sensor.air_monitor_temperature"
TEMPERATURE_ATTRIBUTES = {"device_class": "temperature", "unit_of_measurement": "°C"}


async def replace_two(
    hass: HomeAssistant, registry: er.EntityRegistry
) -> tuple[MockConfigEntry, er.RegistryEntry, er.RegistryEntry]:
    """Set up PM2.5 and temperature sensors and replace both."""
    thermometer = registry.async_get_or_create(
        "sensor",
        "zigbee",
        "air-monitor-t",
        suggested_object_id="air_monitor_temperature",
    )
    assert thermometer.entity_id == THERMOMETER
    hass.states.async_set(THERMOMETER, "21", TEMPERATURE_ATTRIBUTES)
    entry = make_entry(
        {CONF_INDOOR_PM25: MONITOR, CONF_INDOOR_TEMPERATURE: THERMOMETER}
    )
    await setup_integration(hass, entry)
    other = await remove_and_replace(hass, registry)
    registry.async_remove(THERMOMETER)
    hass.states.async_remove(THERMOMETER)
    await hass.async_block_till_done()
    new_thermometer = registry.async_get_or_create(
        "sensor",
        "zigbee",
        "other-t",
        suggested_object_id="air_monitor_temperature",
        original_name="Bedroom temperature",
    )
    hass.states.async_set(
        THERMOMETER,
        "19",
        {**TEMPERATURE_ATTRIBUTES, "friendly_name": "Bedroom temperature"},
    )
    await hass.async_block_till_done()
    return entry, other, new_thermometer


def offered(result: Any) -> dict[str, str]:
    """Return what the form asks to confirm: option and how it is named."""
    selector = {str(key): value for key, value in form_fields(result).items()}[
        CONF_CONFIRM_REPLACED
    ]
    return {option["value"]: option["label"] for option in selector.config["options"]}


async def test_each_of_several_replacements_is_named_and_confirmed_on_its_own(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry, _, new_thermometer = await replace_two(hass, entity_registry)
    thermometer_id = entry.options[CONF_INDOOR_SENSOR_IDS][CONF_INDOOR_TEMPERATURE]

    result = await hass.config_entries.options.async_init(entry.entry_id)
    # The form says which entity each tick stands for.
    assert offered(result) == {
        CONF_INDOOR_PM25: f"air monitor pm25 ({MONITOR})",
        CONF_INDOOR_TEMPERATURE: f"Bedroom temperature ({THERMOMETER})",
    }

    # Only the thermometer is the user's own.
    result = await configure_options(
        hass,
        result["flow_id"],
        {
            CONF_INDOOR_PM25: MONITOR,
            CONF_INDOOR_TEMPERATURE: THERMOMETER,
            CONF_CONFIRM_REPLACED: [CONF_INDOOR_TEMPERATURE],
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {
        CONF_INDOOR_PM25: monitor.id,
        CONF_INDOOR_TEMPERATURE: new_thermometer.id,
    }
    assert thermometer_id != new_thermometer.id
    assert entry.runtime_data.context.snapshot.indoor.temperature.value == 19.0
    assert pm25(entry).reason is Reason.ENTITY_REPLACED
    assert notices(hass, entry) == {"replaced": f"`{MONITOR}`"}
    # What is left to confirm is the one that was not ticked.
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert list(offered(result)) == [CONF_INDOOR_PM25]


async def test_replacement_that_appears_while_the_form_is_open_is_not_confirmed(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert CONF_CONFIRM_REPLACED not in {str(key) for key in form_fields(result)}
    await remove_and_replace(hass, entity_registry)
    result = await configure_options(
        hass,
        result["flow_id"],
        {CONF_INDOOR_PM25: MONITOR, CONF_INDOOR_PM25_THRESHOLD: 30},
    )

    # Saved, but the user was never asked about the entity and never agreed.
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: monitor.id}
    assert pm25(entry).reason is Reason.ENTITY_REPLACED
    assert notices(hass, entry) == {"replaced": f"`{MONITOR}`"}


async def test_tick_does_not_confirm_an_entity_other_than_the_one_shown(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    await remove_and_replace(hass, entity_registry)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    # While the form is open, yet another entity takes the entity ID.
    third = await remove_and_replace(hass, entity_registry, "third-device")
    result = await configure_options(
        hass,
        result["flow_id"],
        {
            CONF_INDOOR_PM25: MONITOR,
            CONF_CONFIRM_REPLACED: [CONF_INDOOR_PM25],
            CONF_INDOOR_PM25_THRESHOLD: 30,
        },
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "replacement_changed"}
    # Nothing was saved, and the tick is gone: it was for another entity.
    assert CONF_INDOOR_PM25_THRESHOLD not in entry.options
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: monitor.id}
    fields = {str(key): key for key in form_fields(result)}
    assert fields[CONF_CONFIRM_REPLACED].description == {"suggested_value": []}
    # What else was entered is still in the form.
    assert fields[CONF_INDOOR_PM25_THRESHOLD].description == {"suggested_value": 30}

    # Shown the entity that is there now, the user can confirm it.
    result = await configure_options(
        hass,
        result["flow_id"],
        {
            CONF_INDOOR_PM25: MONITOR,
            CONF_CONFIRM_REPLACED: [CONF_INDOOR_PM25],
            CONF_INDOOR_PM25_THRESHOLD: 30,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: third.id}


async def test_tick_for_a_replacement_that_is_gone_again_changes_nothing(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    await remove_and_replace(hass, entity_registry)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    entity_registry.async_remove(MONITOR)
    hass.states.async_remove(MONITOR)
    await hass.async_block_till_done()
    result = await configure_options(
        hass,
        result["flow_id"],
        {CONF_INDOOR_PM25: MONITOR, CONF_CONFIRM_REPLACED: [CONF_INDOOR_PM25]},
    )

    assert result["errors"] == {
        "base": "replacement_changed",
        CONF_INDOOR_PM25: "entity_not_found",
    }
    # There is nothing left to confirm, so the form no longer asks.
    assert CONF_CONFIRM_REPLACED not in {str(key) for key in form_fields(result)}
    assert entry.options[CONF_INDOOR_SENSOR_IDS] == {CONF_INDOOR_PM25: monitor.id}


async def test_replacement_that_has_no_name_is_named_by_its_entity_id(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    monitor: er.RegistryEntry,
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: MONITOR})
    await setup_integration(hass, entry)
    await remove_and_replace(hass, entity_registry)
    # Registered, but not loaded: there is no state to take a name from.
    hass.states.async_remove(MONITOR)
    await hass.async_block_till_done()

    result = await hass.config_entries.options.async_init(entry.entry_id)

    assert offered(result) == {CONF_INDOOR_PM25: MONITOR}
