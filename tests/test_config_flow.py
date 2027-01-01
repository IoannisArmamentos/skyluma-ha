"""Tests for the SkyLuma config flow."""

from datetime import timedelta
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import (
    CONF_LATITUDE,
    CONF_LOCATION,
    CONF_LONGITUDE,
    CONF_NAME,
    CONF_URL,
)
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, InvalidData
from homeassistant.helpers import device_registry as dr, entity_registry as er
import probatio
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.card import async_load_card
from custom_components.skyluma.const import (
    CONF_HUMIDITY_ADVICE,
    CONF_INDOOR_HUMIDITY,
    CONF_INDOOR_HUMIDITY_THRESHOLD,
    CONF_INDOOR_PM25,
    CONF_INDOOR_SENSOR_IDS,
    CONF_INDOOR_TEMPERATURE,
    CONF_SOURCE,
    DEFAULT_URL,
    DOMAIN,
    SOURCE_SKYLUMA,
)

from .conftest import ENVIRONMENT_URL, LATITUDE, LONGITUDE, URL, configure_flow

USER_INPUT = {
    CONF_LOCATION: {CONF_LATITUDE: 37.98377, CONF_LONGITUDE: 23.72754},
    CONF_URL: f"{URL}/",
}
INDOOR = "sensor.living_room_pm25"
CLIMATE = {
    CONF_INDOOR_TEMPERATURE: "sensor.living_room_temperature",
    CONF_INDOOR_HUMIDITY: "sensor.living_room_humidity",
}
PM25_ATTRIBUTES = {"device_class": "pm25", "unit_of_measurement": "μg/m³"}
ENTRY_DATA = {
    CONF_SOURCE: SOURCE_SKYLUMA,
    CONF_URL: URL,
    CONF_LATITUDE: LATITUDE,
    CONF_LONGITUDE: LONGITUDE,
}


@pytest.fixture(autouse=True)
def skip_setup() -> Any:
    """Keep the flow tests from setting up the created entry."""
    with patch(
        "custom_components.skyluma.async_setup_entry", return_value=None
    ) as mock:
        yield mock


async def reach_indoor_step(hass: HomeAssistant) -> dict[str, Any]:
    """Complete the first step and return the form of the second one."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await configure_flow(hass, result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "indoor"
    assert result["errors"] == {}
    return result


async def submit_indoor(
    hass: HomeAssistant, result: dict[str, Any], entity_id: str | None = None
) -> dict[str, Any]:
    """Submit the second step, by default empty, which skips it."""
    return await configure_flow(
        hass, result["flow_id"], {CONF_INDOOR_PM25: entity_id} if entity_id else {}
    )


async def test_user_flow_without_an_indoor_sensor(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "user"

    result = await submit_indoor(hass, await reach_indoor_step(hass))

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"] == {}
    assert result["title"] == "Athens"
    assert result["data"] == ENTRY_DATA
    # Only the rounded coordinates leave Home Assistant.
    assert str(mock_skyluma.mock_calls[0][1]) == (
        f"{ENVIRONMENT_URL}?latitude=37.98&longitude=23.73"
    )


async def test_only_the_first_location_asks_to_load_the_page_again(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    """A page that is open learns of the dashboard only when it is loaded anew."""
    await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    result = await submit_indoor(hass, await reach_indoor_step(hass))
    assert result["description"] == "first_location"

    # What the setup of an entry does, which these tests replace.
    await async_load_card(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    elsewhere = {
        **USER_INPUT,
        CONF_NAME: "Brussels",
        CONF_LOCATION: {CONF_LATITUDE: 50.85, CONF_LONGITUDE: 4.35},
    }
    result = await configure_flow(hass, result["flow_id"], elsewhere)
    result = await submit_indoor(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["description"] == "next_location"
    assert result["description_placeholders"] == {"name": "Brussels"}


async def test_user_flow_suggests_home_and_default_server(
    hass: HomeAssistant,
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": SOURCE_SKYLUMA}
    )

    # The name is asked for first, and nothing is suggested for it.
    name, *others = result["data_schema"].schema
    assert (str(name), name.description) == (CONF_NAME, None)
    assert {str(key): key.description["suggested_value"] for key in others} == {
        CONF_LOCATION: {
            CONF_LATITUDE: hass.config.latitude,
            CONF_LONGITUDE: hass.config.longitude,
        },
        CONF_URL: DEFAULT_URL,
    }


async def test_entry_for_home_is_named_after_it(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
) -> None:
    aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    result = await configure_flow(
        hass,
        result["flow_id"],
        {
            CONF_NAME: " ",
            CONF_LOCATION: {
                CONF_LATITUDE: hass.config.latitude,
                CONF_LONGITUDE: hass.config.longitude,
            },
            CONF_URL: URL,
        },
    )
    result = await submit_indoor(hass, result)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == hass.config.location_name


@pytest.mark.parametrize(
    ("response", "errors"),
    [
        ({"status": 503}, {"base": "cannot_connect"}),
        ({"exc": TimeoutError()}, {"base": "cannot_connect"}),
        ({"status": 404}, {"base": "invalid_response"}),
        ({"text": "<html></html>"}, {"base": "invalid_response"}),
        ({"exc": RuntimeError("boom")}, {"base": "unknown"}),
    ],
)
async def test_user_flow_recovers_from_errors(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    response: dict[str, Any],
    errors: dict[str, str],
    freezer: FrozenDateTimeFactory,
) -> None:
    aioclient_mock.get(ENVIRONMENT_URL, **response)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    result = await configure_flow(hass, result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == errors

    # The same server and location are not asked again at once.
    aioclient_mock.clear_requests()
    aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
    result = await configure_flow(hass, result["flow_id"], USER_INPUT)
    assert result["errors"] == {"base": "asked_recently"}
    assert aioclient_mock.call_count == 0

    freezer.tick(timedelta(minutes=30, seconds=1))
    result = await configure_flow(hass, result["flow_id"], USER_INPUT)
    assert result["step_id"] == "indoor"
    assert aioclient_mock.call_count == 1


async def test_user_flow_with_an_indoor_sensor(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    hass.states.async_set(INDOOR, "12", PM25_ATTRIBUTES)

    result = await submit_indoor(hass, await reach_indoor_step(hass), INDOOR)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == ENTRY_DATA
    assert result["options"] == {CONF_INDOOR_PM25: INDOOR}


@pytest.mark.parametrize(
    ("attributes", "error"),
    [
        (None, "entity_not_found"),
        ({}, "unknown_measurement"),
        ({"device_class": "temperature"}, "wrong_device_class"),
        ({"device_class": "pm25", "unit_of_measurement": "ppm"}, "unsupported_unit"),
    ],
)
async def test_indoor_step_recovers_from_an_unsuitable_sensor(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    attributes: dict[str, str] | None,
    error: str,
) -> None:
    if attributes is not None:
        hass.states.async_set(INDOOR, "12", attributes)

    result = await submit_indoor(hass, await reach_indoor_step(hass), INDOOR)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "indoor"
    assert result["errors"] == {CONF_INDOOR_PM25: error}
    field = next(iter(result["data_schema"].schema))
    assert field == CONF_INDOOR_PM25
    assert field.description == {"suggested_value": INDOOR}

    # The step can still be skipped.
    result = await submit_indoor(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"] == {}


async def test_indoor_step_rejects_skylumas_own_sensor(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    own = er.async_get(hass).async_get_or_create(
        "sensor", DOMAIN, "outdoor_pm25", original_device_class="pm25"
    )

    result = await submit_indoor(hass, await reach_indoor_step(hass), own.entity_id)

    assert result["errors"] == {CONF_INDOOR_PM25: "own_sensor"}


async def test_indoor_step_aborts_when_the_location_was_added_meanwhile(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    result = await reach_indoor_step(hass)
    mock_config_entry.add_to_hass(hass)

    result = await submit_indoor(hass, result)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_user_flow_rejects_invalid_url(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    result = await configure_flow(
        hass, result["flow_id"], USER_INPUT | {CONF_URL: "skyluma.test"}
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_URL: "invalid_url"}
    assert aioclient_mock.call_count == 0


async def test_user_flow_aborts_for_configured_location(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_config_entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    result = await configure_flow(hass, result["flow_id"], USER_INPUT)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reconfigure_flow(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_config_entry.add_to_hass(hass)
    aioclient_mock.get("https://other.test/api/environment", json=environment_response)

    result = await mock_config_entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "reconfigure"

    result = await configure_flow(
        hass,
        result["flow_id"],
        {
            CONF_LOCATION: {CONF_LATITUDE: 40.6401, CONF_LONGITUDE: 22.9444},
            CONF_URL: "https://other.test",
        },
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert mock_config_entry.data == {
        CONF_SOURCE: SOURCE_SKYLUMA,
        CONF_URL: "https://other.test",
        CONF_LATITUDE: 40.64,
        CONF_LONGITUDE: 22.94,
    }
    # The entry's title was not one this flow made up, so it is kept.
    assert mock_config_entry.title == "Home"


async def test_reconfigure_flow_shows_errors(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_config_entry.add_to_hass(hass)
    aioclient_mock.get(ENVIRONMENT_URL, status=502)
    result = await mock_config_entry.start_reconfigure_flow(hass)

    result = await configure_flow(hass, result["flow_id"], USER_INPUT)

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}
    # The entry is as it was, from before there was a choice of source.
    assert mock_config_entry.data == {
        CONF_URL: URL,
        CONF_LATITUDE: LATITUDE,
        CONF_LONGITUDE: LONGITUDE,
    }


async def test_reconfigure_flow_keeps_unchanged_entry(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_config_entry.add_to_hass(hass)
    result = await mock_config_entry.start_reconfigure_flow(hass)

    result = await configure_flow(hass, result["flow_id"], USER_INPUT)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"


async def test_reconfigure_flow_aborts_for_other_entry(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    mock_config_entry.add_to_hass(hass)
    other = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_URL: URL, CONF_LATITUDE: 40.64, CONF_LONGITUDE: 22.94},
    )
    other.add_to_hass(hass)
    result = await other.start_reconfigure_flow(hass)

    result = await configure_flow(hass, result["flow_id"], USER_INPUT)

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def reconfigure(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    latitude: float,
    longitude: float,
    name: str | None = None,
) -> None:
    """Move an entry to another location on the same server.

    `name` is what is answered when the form asks for one, and only then.
    """
    result = await entry.start_reconfigure_flow(hass)
    result = await configure_flow(
        hass,
        result["flow_id"],
        {
            CONF_LOCATION: {CONF_LATITUDE: latitude, CONF_LONGITUDE: longitude},
            CONF_URL: URL,
        },
    )
    if name is not None:
        assert result["step_id"] == "reconfigure_name"
        # Nothing has changed until the name is given, and the old one, which
        # would be wrong there, is not suggested.
        assert entry.data[CONF_LATITUDE] != latitude
        (field,) = result["data_schema"].schema
        assert field.description is None
        result = await configure_flow(hass, result["flow_id"], {CONF_NAME: name})
    assert result["reason"] == "reconfigure_successful"


async def test_reconfigure_renames_an_entry_named_after_its_coordinates(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="37.98, 23.73", data=ENTRY_DATA)
    entry.add_to_hass(hass)

    await reconfigure(hass, entry, 40.6401, 22.9444, name="Thessaloniki")

    # Coordinates were the name earlier versions made up. It is not kept
    # for a place it no longer describes, and no new one is made of them.
    assert entry.title == "Thessaloniki"
    assert entry.data[CONF_LATITUDE] == 40.64


async def test_reconfigure_renames_an_entry_named_after_the_home(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    home = {
        CONF_URL: URL,
        CONF_LATITUDE: round(hass.config.latitude, 2),
        CONF_LONGITUDE: round(hass.config.longitude, 2),
    }
    entry = MockConfigEntry(domain=DOMAIN, title=hass.config.location_name, data=home)
    entry.add_to_hass(hass)

    await reconfigure(hass, entry, LATITUDE, LONGITUDE, name="Location 2")
    assert entry.title == "Location 2"

    # Back at the home location the entry is named after the home again.
    await reconfigure(hass, entry, hass.config.latitude, hass.config.longitude)
    assert entry.title == hass.config.location_name


@pytest.mark.parametrize(
    ("latitude", "longitude", "url"),
    [
        (40.6401, 22.9444, URL),
        (LATITUDE, LONGITUDE, "https://other.test"),
        (40.6401, 22.9444, "https://other.test"),
    ],
    ids=["location", "server", "both"],
)
async def test_reconfigure_keeps_a_title_the_user_chose(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    latitude: float,
    longitude: float,
    url: str,
) -> None:
    aioclient_mock.get(f"{url}/api/environment", json=environment_response)
    entry = MockConfigEntry(domain=DOMAIN, title="37.98, 23.73", data=ENTRY_DATA)
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, title="Flat")

    result = await entry.start_reconfigure_flow(hass)
    result = await configure_flow(
        hass,
        result["flow_id"],
        {
            CONF_LOCATION: {CONF_LATITUDE: latitude, CONF_LONGITUDE: longitude},
            CONF_URL: url,
        },
    )

    assert result["reason"] == "reconfigure_successful"
    assert entry.title == "Flat"
    assert entry.data[CONF_URL] == url


async def test_reconfigure_keeps_the_generated_title_when_only_the_server_changes(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
) -> None:
    aioclient_mock.get("https://other.test/api/environment", json=environment_response)
    entry = MockConfigEntry(domain=DOMAIN, title="37.98, 23.73", data=ENTRY_DATA)
    entry.add_to_hass(hass)

    result = await entry.start_reconfigure_flow(hass)
    result = await configure_flow(
        hass,
        result["flow_id"],
        {
            CONF_LOCATION: {CONF_LATITUDE: LATITUDE, CONF_LONGITUDE: LONGITUDE},
            CONF_URL: "https://other.test",
        },
    )

    assert result["reason"] == "reconfigure_successful"
    assert entry.title == "37.98, 23.73"


@pytest.mark.parametrize(
    "current",
    [
        None,
        {"time": None, "pm25": None, "pm10": None, "europeanAqi": None},
        {"time": "2026-12-26T12:00:00Z", "pm25": None, "pm10": 6.2},
    ],
    ids=["null", "all-null", "partly-null"],
)
async def test_server_whose_forecast_does_not_cover_now_is_accepted(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    current: dict[str, Any] | None,
) -> None:
    """SkyLuma answers like this outside the hours its forecast covers."""
    environment_response["current"] = current
    aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)

    result = await reach_indoor_step(hass)
    result = await submit_indoor(hass, result)

    assert result["type"] is FlowResultType.CREATE_ENTRY


@pytest.mark.parametrize(
    "current",
    [[], "none", {"time": "now"}, {"time": "2026-12-26T12:00:00Z", "pm25": "low"}],
)
async def test_server_with_malformed_current_conditions_is_rejected(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    current: Any,
) -> None:
    environment_response["current"] = current
    aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    result = await configure_flow(hass, result["flow_id"], USER_INPUT)

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_response"}


async def test_setup_remembers_which_sensor_was_selected(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
) -> None:
    registered = entity_registry.async_get_or_create(
        "sensor", "zigbee", "pm25", original_device_class="pm25"
    )
    hass.states.async_set(registered.entity_id, "40", PM25_ATTRIBUTES)

    result = await reach_indoor_step(hass)
    result = await submit_indoor(hass, result, registered.entity_id)

    assert result["options"] == {
        CONF_INDOOR_PM25: registered.entity_id,
        CONF_INDOOR_SENSOR_IDS: {CONF_INDOOR_PM25: registered.id},
    }


@pytest.fixture
def climate(hass: HomeAssistant) -> dict[str, str]:
    """Create an indoor thermometer that measures humidity too."""
    for entity_id, value, device_class, unit in (
        (CLIMATE[CONF_INDOOR_TEMPERATURE], "21.5", "temperature", "°C"),
        (CLIMATE[CONF_INDOOR_HUMIDITY], "72", "humidity", "%"),
    ):
        hass.states.async_set(
            entity_id,
            value,
            {"device_class": device_class, "unit_of_measurement": unit},
        )
    return CLIMATE


async def test_indoor_step_offers_three_optional_sensors(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    result = await reach_indoor_step(hass)

    fields = result["data_schema"].schema
    assert list(fields) == [
        CONF_INDOOR_PM25,
        CONF_INDOOR_TEMPERATURE,
        CONF_INDOOR_HUMIDITY,
    ]
    assert all(isinstance(field, probatio.Optional) for field in fields)


@pytest.mark.parametrize(
    "selected", [{CONF_INDOOR_TEMPERATURE}, {CONF_INDOOR_HUMIDITY}]
)
async def test_humidity_is_not_asked_about_without_both_sensors(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    climate: dict[str, str],
    selected: set[str],
) -> None:
    sensors = {option: climate[option] for option in selected}

    result = await reach_indoor_step(hass)
    result = await configure_flow(hass, result["flow_id"], sensors)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"] == sensors


@pytest.mark.parametrize("with_pm25", [False, True])
@pytest.mark.parametrize(
    ("answer", "limit"),
    [
        # Submitted as shown: the suggested limit alone turns nothing on.
        ({}, None),
        (
            {CONF_HUMIDITY_ADVICE: False, CONF_INDOOR_HUMIDITY_THRESHOLD: 60},
            None,
        ),
        ({CONF_HUMIDITY_ADVICE: False, CONF_INDOOR_HUMIDITY_THRESHOLD: 70}, None),
        ({CONF_HUMIDITY_ADVICE: True, CONF_INDOOR_HUMIDITY_THRESHOLD: 60}, 60),
        ({CONF_HUMIDITY_ADVICE: True, CONF_INDOOR_HUMIDITY_THRESHOLD: 70}, 70),
    ],
)
async def test_humidity_advice_is_only_turned_on_by_the_user(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    climate: dict[str, str],
    with_pm25: bool,
    answer: dict[str, Any],
    limit: float | None,
) -> None:
    sensors = dict(climate)
    if with_pm25:
        hass.states.async_set(INDOOR, "12", PM25_ATTRIBUTES)
        sensors[CONF_INDOOR_PM25] = INDOOR

    result = await reach_indoor_step(hass)
    result = await configure_flow(hass, result["flow_id"], sensors)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "humidity"
    assert {str(key): key.default() for key in result["data_schema"].schema} == {
        CONF_HUMIDITY_ADVICE: False,
        CONF_INDOOR_HUMIDITY_THRESHOLD: 60,
    }

    result = await configure_flow(hass, result["flow_id"], answer)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["description"] == "first_location"
    # The switch is a question, not a setting.
    assert result["options"] == sensors | (
        {} if limit is None else {CONF_INDOOR_HUMIDITY_THRESHOLD: limit}
    )


@pytest.mark.parametrize("limit", [39, 91])
async def test_humidity_limit_outside_its_range_is_rejected(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    climate: dict[str, str],
    limit: float,
) -> None:
    result = await reach_indoor_step(hass)
    result = await configure_flow(hass, result["flow_id"], climate)

    with pytest.raises(InvalidData):
        await configure_flow(
            hass,
            result["flow_id"],
            {CONF_HUMIDITY_ADVICE: True, CONF_INDOOR_HUMIDITY_THRESHOLD: limit},
        )


async def test_humidity_step_aborts_when_the_location_was_added_meanwhile(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    climate: dict[str, str],
) -> None:
    result = await reach_indoor_step(hass)
    result = await configure_flow(hass, result["flow_id"], climate)
    mock_config_entry.add_to_hass(hass)

    result = await configure_flow(hass, result["flow_id"], {})

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_indoor_step_reports_every_unsuitable_sensor(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker, climate: dict[str, str]
) -> None:
    """Each field has its own error, and the humidity step waits for them."""
    swapped = {
        CONF_INDOOR_TEMPERATURE: climate[CONF_INDOOR_HUMIDITY],
        CONF_INDOOR_HUMIDITY: climate[CONF_INDOOR_TEMPERATURE],
    }

    result = await reach_indoor_step(hass)
    result = await configure_flow(hass, result["flow_id"], swapped)

    assert result["step_id"] == "indoor"
    assert result["errors"] == dict.fromkeys(swapped, "wrong_device_class")

    result = await configure_flow(hass, result["flow_id"], climate)
    assert result["step_id"] == "humidity"


async def test_setup_remembers_a_sensor_renamed_before_the_last_step(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    climate: dict[str, str],
) -> None:
    registered = entity_registry.async_get_or_create(
        "sensor", "zigbee", "humidity", original_device_class="humidity"
    )
    result = await reach_indoor_step(hass)
    result = await configure_flow(
        hass, result["flow_id"], climate | {CONF_INDOOR_HUMIDITY: registered.entity_id}
    )
    entity_registry.async_update_entity(
        registered.entity_id, new_entity_id="sensor.renamed"
    )

    result = await configure_flow(hass, result["flow_id"], {})

    # The setup of the entry finds the sensor by it.
    assert result["options"][CONF_INDOOR_SENSOR_IDS] == {
        CONF_INDOOR_HUMIDITY: registered.id
    }


def add_zone(
    hass: HomeAssistant, name: str, latitude: float, longitude: float, **more: Any
) -> None:
    hass.states.async_set(
        f"zone.{name.lower().replace(' ', '_')}",
        "0",
        {
            "friendly_name": name,
            "latitude": latitude,
            "longitude": longitude,
            "radius": 300,
            **more,
        },
    )


async def create(hass: HomeAssistant, latitude: float, longitude: float) -> str:
    """Add a location through the flow and return the title it gets."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await configure_flow(
        hass,
        result["flow_id"],
        {
            CONF_NAME: "",
            CONF_LOCATION: {CONF_LATITUDE: latitude, CONF_LONGITUDE: longitude},
            CONF_URL: URL,
        },
    )
    result = await submit_indoor(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    return str(result["title"])


async def test_entry_in_a_zone_is_named_after_it(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    add_zone(hass, "Office", 40.6401, 22.9444)
    # A zone that is only there to be passed through names nothing, a zone
    # without a place cannot, and a larger zone around the office loses to it.
    add_zone(hass, "Corridor", 40.6401, 22.9444, passive=True)
    add_zone(hass, "City", 40.64, 22.94, radius=5000)
    hass.states.async_set("zone.nowhere", "0", {"friendly_name": "Nowhere"})

    assert await create(hass, 40.6402, 22.9445) == "Office"
    # Outside the office, inside the city.
    assert await create(hass, 40.66, 22.96) == "City"


async def submit_place(
    hass: HomeAssistant, name: str | None, latitude: float
) -> dict[str, Any]:
    """Submit the first form with this name, or without one."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": SOURCE_SKYLUMA}
    )
    return await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            **({} if name is None else {CONF_NAME: name}),
            CONF_LOCATION: {CONF_LATITUDE: latitude, CONF_LONGITUDE: 20.0},
            CONF_URL: URL,
        },
    )


@pytest.mark.parametrize(
    "name", ["Kortenberg", " Βόλος ", "São Paulo", "東京", "Łódź 2"]
)
async def test_a_location_is_called_what_the_user_types(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker, name: str
) -> None:
    # Also in a zone, which has a name of its own.
    add_zone(hass, "Office", 10.0, 20.0)

    result = await submit_indoor(hass, await submit_place(hass, name, 10.0))

    assert result["title"] == name.strip()


@pytest.mark.parametrize("name", [None, "", "  "])
async def test_a_place_without_a_name_is_asked_for_one(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker, name: str | None
) -> None:
    """It is neither numbered nor called after its coordinates."""
    result = await submit_place(hass, name, 10.0)
    assert (result["step_id"], result["errors"]) == ("name", {})
    asked = mock_skyluma.call_count

    result = await configure_flow(hass, result["flow_id"], {CONF_NAME: " "})
    assert result["errors"] == {CONF_NAME: "name_required"}

    result = await configure_flow(hass, result["flow_id"], {CONF_NAME: " Volos "})
    assert result["step_id"] == "indoor"
    result = await submit_indoor(hass, result)
    assert result["title"] == "Volos"
    # The source was asked about the place once, and nobody about its name.
    assert mock_skyluma.call_count == asked == 1


async def test_a_name_in_use_is_refused(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    MockConfigEntry(domain=DOMAIN, title="Volos", data=ENTRY_DATA).add_to_hass(hass)

    result = await submit_place(hass, "Volos", 10.0)

    assert result["step_id"] == "name"
    assert result["errors"] == {CONF_NAME: "name_taken"}
    # What was typed is there to be completed.
    (field,) = result["data_schema"].schema
    assert field.description == {"suggested_value": "Volos"}
    result = await configure_flow(hass, result["flow_id"], {CONF_NAME: "Volos, port"})
    result = await submit_indoor(hass, result)
    assert result["title"] == "Volos, port"


async def test_a_name_taken_while_the_form_was_open_is_numbered(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    result = await submit_place(hass, "Volos", 10.0)
    MockConfigEntry(domain=DOMAIN, title="Volos", data=ENTRY_DATA).add_to_hass(hass)

    result = await submit_indoor(hass, result)

    assert result["title"] == "Volos 2"


async def start_rename(hass: HomeAssistant, entry: MockConfigEntry) -> dict[str, Any]:
    """Choose the name in the menu of Reconfigure."""
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "reconfigure_name"}
    )
    assert result["step_id"] == "reconfigure_name"
    return result


async def test_the_name_can_be_changed_alone(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    """Without asking the source, also before the device exists."""
    entry = MockConfigEntry(domain=DOMAIN, title="Location 2", data=ENTRY_DATA)
    entry.add_to_hass(hass)
    MockConfigEntry(domain=DOMAIN, title="Volos", data={}).add_to_hass(hass)

    result = await start_rename(hass, entry)
    (field,) = result["data_schema"].schema
    assert field.description == {"suggested_value": "Location 2"}
    for name, error in ((" ", "name_required"), ("Volos", "name_taken")):
        result = await configure_flow(hass, result["flow_id"], {CONF_NAME: name})
        assert result["errors"] == {CONF_NAME: error}
        assert entry.title == "Location 2"
    result = await configure_flow(hass, result["flow_id"], {CONF_NAME: " Kortenberg "})

    assert result["reason"] == "reconfigure_successful"
    assert (entry.title, entry.data) == ("Kortenberg", ENTRY_DATA)
    assert aioclient_mock.call_count == 0

    # The same name again is no name in use.
    result = await start_rename(hass, entry)
    result = await configure_flow(hass, result["flow_id"], {CONF_NAME: "Kortenberg"})
    assert result["reason"] == "reconfigure_successful"


@pytest.mark.parametrize("chosen", [None, "Mum's house"])
async def test_a_new_name_reaches_the_device_unless_the_user_named_it(
    hass: HomeAssistant, chosen: str | None
) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="Location", data=ENTRY_DATA)
    entry.add_to_hass(hass)
    devices = dr.async_get(hass)
    device = devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        name="SkyLuma Location",
    )
    devices.async_update_device(device.id, name_by_user=chosen)

    result = await start_rename(hass, entry)
    await configure_flow(hass, result["flow_id"], {CONF_NAME: "Βόλος"})

    renamed = devices.async_get(device.id)
    assert renamed is not None
    assert (renamed.name, renamed.name_by_user) == ("SkyLuma Βόλος", chosen)


async def test_a_lookup_that_fails_leaves_the_old_name(hass: HomeAssistant) -> None:
    """A location is never half renamed."""
    entry = MockConfigEntry(domain=DOMAIN, title="Location", data=ENTRY_DATA)
    entry.add_to_hass(hass)
    devices = dr.async_get(hass)
    device = devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        name="SkyLuma Location",
    )
    result = await start_rename(hass, entry)

    with (
        # Also the old way, so that it is the order that counts here.
        patch.object(devices, "async_get_device", side_effect=RuntimeError),
        patch.object(
            devices, "async_get_device_by_identifier", side_effect=RuntimeError
        ),
        pytest.raises(RuntimeError),
    ):
        await configure_flow(hass, result["flow_id"], {CONF_NAME: "Volos"})

    after = devices.async_get(device.id)
    assert after is not None
    assert (entry.title, after.name) == ("Location", "SkyLuma Location")


async def test_two_places_in_one_zone_are_told_apart(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    add_zone(hass, "City", 40.64, 22.94, radius=5000)

    assert await create(hass, 40.64, 22.94) == "City"
    assert await create(hass, 40.66, 22.96) == "City 2"


async def test_reconfigure_into_a_zone_takes_its_name(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    add_zone(hass, "Office", 40.6401, 22.9444)
    entry = MockConfigEntry(domain=DOMAIN, title="Location 2", data=ENTRY_DATA)
    entry.add_to_hass(hass)

    await reconfigure(hass, entry, 40.6401, 22.9444)
    assert entry.title == "Office"

    # And loses it again when it leaves.
    await reconfigure(hass, entry, 10.0, 20.0, name="Niamey")
    assert entry.title == "Niamey"


async def test_reconfigure_keeps_its_own_number(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    """The entry's own title does not count as taken."""
    add_zone(hass, "City", LATITUDE, LONGITUDE, radius=9000)
    entry = MockConfigEntry(domain=DOMAIN, title="City", data=ENTRY_DATA)
    entry.add_to_hass(hass)

    await reconfigure(hass, entry, LATITUDE + 0.02, LONGITUDE)

    assert entry.title == "City"
