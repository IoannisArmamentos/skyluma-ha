"""Tests for setting up and unloading SkyLuma config entries."""

from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_LATITUDE, CONF_LOCATION, CONF_LONGITUDE, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import DOMAIN

from .conftest import (
    ENVIRONMENT_URL,
    LATITUDE,
    LONGITUDE,
    URL,
    WEATHER_URL,
    configure_flow,
    setup_integration,
)


async def test_setup_and_unload(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_config_entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert mock_skyluma.call_count == 2
    assert hass.states.get("sensor.skyluma_home_outdoor_pm2_5") is not None

    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED


async def test_setup_retries_when_skyluma_is_down(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    aioclient_mock.get(ENVIRONMENT_URL, status=503, headers={"Retry-After": "120"})
    aioclient_mock.get(WEATHER_URL, exc=TimeoutError())
    mock_config_entry.add_to_hass(hass)

    assert not await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


@pytest.mark.parametrize("failing", ["environment", "weather"])
async def test_setup_with_one_endpoint_down(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
    mock_config_entry: MockConfigEntry,
    failing: str,
) -> None:
    if failing == "environment":
        aioclient_mock.get(ENVIRONMENT_URL, status=502)
        aioclient_mock.get(WEATHER_URL, json=weather_response)
    else:
        aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
        aioclient_mock.get(WEATHER_URL, status=502)
    mock_config_entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.LOADED
    data = mock_config_entry.runtime_data.coordinator.data
    assert (data.environment is None) is (failing == "environment")
    assert (data.weather is None) is (failing == "weather")


async def test_setup_fails_on_unexpected_error(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    weather_response: dict[str, Any],
    mock_config_entry: MockConfigEntry,
) -> None:
    aioclient_mock.get(ENVIRONMENT_URL, exc=RuntimeError("boom"))
    aioclient_mock.get(WEATHER_URL, json=weather_response)
    mock_config_entry.add_to_hass(hass)

    assert not await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_reconfigure_keeps_what_the_user_changed_in_the_registries(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
) -> None:
    """Moving an entry changes its data, not who its entities are."""
    aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
    aioclient_mock.get(WEATHER_URL, json=weather_response)
    other = "http://other.example"
    aioclient_mock.get(f"{other}/api/environment", json=environment_response)
    aioclient_mock.get(f"{other}/api/weather", json=weather_response)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Summer house",
        data={CONF_URL: URL, CONF_LATITUDE: LATITUDE, CONF_LONGITUDE: LONGITUDE},
    )
    await setup_integration(hass, entry)
    (device,) = dr.async_entries_for_config_entry(device_registry, entry.entry_id)
    device_registry.async_update_device(device.id, name_by_user="Balcony side")
    before = er.async_entries_for_config_entry(entity_registry, entry.entry_id)
    renamed = next(e for e in before if e.unique_id.endswith("outdoor_pm25"))
    entity_registry.async_update_entity(
        renamed.entity_id,
        new_entity_id="sensor.street_dust",
        name="Street dust",
        icon="mdi:road",
    )
    hidden = next(e for e in before if e.unique_id.endswith("wind_speed"))
    entity_registry.async_update_entity(
        hidden.entity_id, disabled_by=er.RegistryEntryDisabler.USER
    )
    await hass.async_block_till_done()

    result = await entry.start_reconfigure_flow(hass)
    result = await configure_flow(
        hass,
        result["flow_id"],
        {
            CONF_LOCATION: {CONF_LATITUDE: 40.6401, CONF_LONGITUDE: 22.9444},
            CONF_URL: other,
        },
    )
    await hass.async_block_till_done()

    assert result["reason"] == "reconfigure_successful"
    assert entry.title == "Summer house"
    (device_after,) = dr.async_entries_for_config_entry(device_registry, entry.entry_id)
    assert device_after.id == device.id
    assert device_after.name_by_user == "Balcony side"
    after = er.async_entries_for_config_entry(entity_registry, entry.entry_id)
    assert {(e.id, e.unique_id) for e in after} == {(e.id, e.unique_id) for e in before}
    street = entity_registry.async_get("sensor.street_dust")
    assert street is not None
    assert (street.id, street.name, street.icon) == (
        renamed.id,
        "Street dust",
        "mdi:road",
    )
    wind = entity_registry.async_get(hidden.entity_id)
    assert wind is not None
    assert wind.disabled_by is er.RegistryEntryDisabler.USER
    assert hass.states.get("sensor.street_dust") is not None
