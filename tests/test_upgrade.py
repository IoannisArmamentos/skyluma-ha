"""Tests that an installation from an earlier version keeps what it has."""

from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import (
    CONF_INDOOR_PM25,
    CONF_INDOOR_PM25_THRESHOLD,
    CONF_INDOOR_SENSOR_IDS,
    CONF_MIN_OUTDOOR_TEMPERATURE,
    CONF_OUTDOOR_PM25_CLEAN_THRESHOLD,
    CONF_OUTDOOR_PM25_POLLUTED_THRESHOLD,
    DOMAIN,
)

from .conftest import URL, setup_integration
from .inventory import (
    ACTIVITIES,
    AT_MOST,
    DISABLED_READINGS,
    ENABLED_READINGS,
    READINGS,
)

pytestmark = pytest.mark.usefixtures("recorded_time")

# The entities an entry had before, by the end of their unique ID.
EARLIER = {
    "outdoor_pm25": "sensor",
    "outdoor_pm10": "sensor",
    "outdoor_temperature": "sensor",
    "outdoor_humidity": "sensor",
    "outdoor_pressure": "sensor",
    "wind_speed": "sensor",
    "wind_gusts": "sensor",
    "ventilation_recommendation": "sensor",
    "ventilation_reason": "sensor",
    "min_outdoor_temperature": "sensor",
    "too_cold_ratings": "sensor",
    "feedback_status": "sensor",
    "too_cold": "button",
    "reset_adaptation": "button",
}
ADDED = {
    "weather_connection": "binary_sensor",
    "air_quality_connection": "binary_sensor",
    "weather_last_update": "sensor",
    "air_quality_last_update": "sensor",
    "service_status": "sensor",
}
# The weather entity, which came after those.
WEATHER = {"weather": "weather"}
# The further sensors, which came after that.
FURTHER = dict.fromkeys(READINGS, "sensor")
# The activities, which came last.
LATEST = dict.fromkeys(ACTIVITIES, "sensor")
MONITOR = "sensor.living_room_pm25"


async def start(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    """Set up an entry that is in Home Assistant already."""
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def find_device(
    registry: dr.DeviceRegistry, entry: MockConfigEntry
) -> dr.DeviceEntry | None:
    """Return the device of an entry."""
    devices = dr.async_entries_for_config_entry(registry, entry.entry_id)
    return devices[0] if devices else None


def earlier_entry(
    hass: HomeAssistant, registry: er.EntityRegistry, had: dict[str, str] | None = None
) -> MockConfigEntry:
    """Return an entry as an earlier version left it, with the entities it `had`."""
    monitor = registry.async_get_or_create(
        "sensor", "zigbee", "monitor", suggested_object_id="living_room_pm25"
    )
    hass.states.async_set(
        MONITOR, "40", {"device_class": "pm25", "unit_of_measurement": "μg/m³"}
    )
    entry = MockConfigEntry(
        domain=DOMAIN,
        # Earlier versions named other locations after their coordinates.
        title="37.98, 23.73",
        data={CONF_URL: URL, CONF_LATITUDE: 37.98, CONF_LONGITUDE: 23.73},
        options={
            CONF_INDOOR_PM25: MONITOR,
            CONF_INDOOR_PM25_THRESHOLD: 30.0,
            CONF_OUTDOOR_PM25_CLEAN_THRESHOLD: 15.0,
            CONF_OUTDOOR_PM25_POLLUTED_THRESHOLD: 25.0,
            CONF_MIN_OUTDOOR_TEMPERATURE: 10.0,
            CONF_INDOOR_SENSOR_IDS: {CONF_INDOOR_PM25: monitor.id},
        },
        version=1,
        minor_version=1,
    )
    entry.add_to_hass(hass)
    for key, domain in (EARLIER if had is None else had).items():
        registry.async_get_or_create(
            domain,
            DOMAIN,
            f"{entry.entry_id}_{key}",
            config_entry=entry,
            # The weather entity has the name of the device and no more.
            suggested_object_id="skyluma_37_98_23_73"
            + ("" if domain == "weather" else f"_{READINGS.get(key, key)}"),
            # As the version that added them left those nobody asked for.
            disabled_by=(
                er.RegistryEntryDisabler.INTEGRATION
                if key in DISABLED_READINGS
                else None
            ),
        )
    return entry


@pytest.mark.parametrize(
    ("had", "new"),
    [
        (EARLIER, {**ADDED, **WEATHER, **FURTHER, **LATEST}),
        ({**EARLIER, **ADDED}, {**WEATHER, **FURTHER, **LATEST}),
        ({**EARLIER, **ADDED, **WEATHER}, {**FURTHER, **LATEST}),
        ({**EARLIER, **ADDED, **WEATHER, **FURTHER}, LATEST),
        (
            {**EARLIER, **ADDED, **WEATHER, **FURTHER, "laundry_drying": "sensor"},
            {"motorcycle_riding": "sensor", "ventilation_conditions": "sensor"},
        ),
        (
            {
                **EARLIER,
                **ADDED,
                **WEATHER,
                **FURTHER,
                "laundry_drying": "sensor",
                "motorcycle_riding": "sensor",
            },
            {"ventilation_conditions": "sensor"},
        ),
    ],
    ids=[
        "14 entities",
        "19 entities",
        "20 entities",
        "43 entities",
        "44 entities",
        "45 entities",
    ],
)
async def test_entry_of_an_earlier_version_keeps_everything(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    device_registry: dr.DeviceRegistry,
    mock_skyluma: AiohttpClientMocker,
    had: dict[str, str],
    new: dict[str, str],
) -> None:
    entry = earlier_entry(hass, entity_registry, had)
    options = dict(entry.options)
    before = {
        item.unique_id: (item.id, item.entity_id)
        for item in er.async_entries_for_config_entry(entity_registry, entry.entry_id)
    }
    # What the user made of two of them.
    recommendation = f"{entry.entry_id}_ventilation_recommendation"
    entity_registry.async_update_entity(
        before[recommendation][1],
        new_entity_id="sensor.should_i_air_the_flat",
        name="Air the flat?",
        icon="mdi:window-open-variant",
    )
    ratings = f"{entry.entry_id}_too_cold_ratings"
    entity_registry.async_update_entity(
        before[ratings][1], disabled_by=er.RegistryEntryDisabler.USER
    )
    before[recommendation] = (before[recommendation][0], "sensor.should_i_air_the_flat")

    await start(hass, entry)

    after = {
        item.unique_id: (item.id, item.entity_id)
        for item in er.async_entries_for_config_entry(entity_registry, entry.entry_id)
    }
    # Every entity is the one it was, under the entity ID it had.
    assert {unique_id: after[unique_id] for unique_id in before} == before
    assert set(after) - set(before) == {f"{entry.entry_id}_{key}" for key in new}
    assert len(after) == AT_MOST == 46
    # Of the further sensors only four are in use until the user asks for
    # more; none of the earlier entities was disabled or enabled for them.
    by_unique_id = {
        item.unique_id: item
        for item in er.async_entries_for_config_entry(entity_registry, entry.entry_id)
    }
    for key in READINGS:
        item = by_unique_id[f"{entry.entry_id}_{key}"]
        assert item.entity_id == f"sensor.skyluma_37_98_23_73_{READINGS[key]}"
        assert item.disabled_by == (
            er.RegistryEntryDisabler.INTEGRATION if key in DISABLED_READINGS else None
        )
        assert (hass.states.get(item.entity_id) is not None) == (
            key in ENABLED_READINGS
        )
    assert {
        unique_id for unique_id, item in by_unique_id.items() if item.disabled_by
    } == {ratings, *(f"{entry.entry_id}_{key}" for key in DISABLED_READINGS)}
    # The new ones follow the entry's name like the others.
    assert after[f"{entry.entry_id}_service_status"][1] == (
        "sensor.skyluma_37_98_23_73_service_status"
    )
    # The weather entity carries the name of the device, coordinates and all.
    assert after[f"{entry.entry_id}_weather"][1] == "weather.skyluma_37_98_23_73"
    weather = hass.states.get("weather.skyluma_37_98_23_73")
    assert weather is not None
    assert weather.name == "SkyLuma 37.98, 23.73"
    assert weather.state == "rainy"

    customised = entity_registry.async_get("sensor.should_i_air_the_flat")
    assert customised is not None
    assert customised.name == "Air the flat?"
    assert customised.icon == "mdi:window-open-variant"
    state = hass.states.get("sensor.should_i_air_the_flat")
    assert state is not None
    assert state.name == "SkyLuma 37.98, 23.73 Air the flat?"
    # With the limits the entry has: 11.3 °C outside is above its 10 °C.
    assert state.state == "ventilate"
    assert state.attributes["indoor_pm25_threshold"] == 30.0
    assert state.attributes["min_outdoor_temperature"] == 10.0

    # What the user disabled stays disabled.
    disabled = entity_registry.async_get(before[ratings][1])
    assert disabled is not None
    assert disabled.disabled_by is er.RegistryEntryDisabler.USER
    assert hass.states.get(before[ratings][1]) is None

    # Nothing about the entry itself was rewritten.
    assert entry.title == "37.98, 23.73"
    assert dict(entry.options) == options
    assert (entry.version, entry.minor_version) == (1, 1)
    device = find_device(device_registry, entry)
    assert device is not None
    assert device.name == "SkyLuma 37.98, 23.73"


async def test_device_the_user_renamed_keeps_its_name(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    device_registry: dr.DeviceRegistry,
    mock_skyluma: AiohttpClientMocker,
) -> None:
    entry = earlier_entry(hass, entity_registry)
    await start(hass, entry)
    device = find_device(device_registry, entry)
    assert device is not None
    device_registry.async_update_device(device.id, name_by_user="Balcony side")

    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    device = find_device(device_registry, entry)
    assert device is not None
    assert device.name_by_user == "Balcony side"
    state = hass.states.get("sensor.skyluma_37_98_23_73_service_status")
    assert state is not None
    assert state.name == "Balcony side Service status"
    weather = hass.states.get("weather.skyluma_37_98_23_73")
    assert weather is not None
    assert weather.name == "Balcony side"


async def test_two_locations_are_two_devices_with_their_own_entities(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    device_registry: dr.DeviceRegistry,
    mock_skyluma: AiohttpClientMocker,
) -> None:
    entries = [
        MockConfigEntry(
            domain=DOMAIN,
            title=title,
            data={CONF_URL: URL, CONF_LATITUDE: latitude, CONF_LONGITUDE: 23.73},
        )
        for title, latitude in (("Home", 37.98), ("Location", 40.64))
    ]
    for entry in entries:
        await setup_integration(hass, entry)

    for entry, prefix in zip(entries, ("home", "location"), strict=True):
        found = er.async_entries_for_config_entry(entity_registry, entry.entry_id)
        assert len(found) == AT_MOST
        assert all(
            item.entity_id.split(".")[1].startswith(f"skyluma_{prefix}_")
            for item in found
            if item.domain != "weather"
        )
        assert [item.entity_id for item in found if item.domain == "weather"] == [
            f"weather.skyluma_{prefix}"
        ]
        assert {item.translation_key for item in found} == {
            *EARLIER,
            *ADDED,
            *WEATHER,
            *FURTHER,
            *LATEST,
        }
        state = hass.states.get(f"sensor.skyluma_{prefix}_service_status")
        assert state is not None
        assert state.state == "operational"
    assert (
        len(dr.async_entries_for_config_entry(device_registry, entries[0].entry_id))
        == 1
    )

    # Removing one location leaves the other as it is.
    await hass.config_entries.async_remove(entries[1].entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.skyluma_location_service_status") is None
    state = hass.states.get("sensor.skyluma_home_service_status")
    assert state is not None
    assert state.state == "operational"
