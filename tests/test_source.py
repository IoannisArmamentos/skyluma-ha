"""Tests for the choice between Open-Meteo itself and a SkyLuma server."""

from collections.abc import Iterator
from datetime import timedelta
from typing import Any
from unittest.mock import patch

from aiohttp import web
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
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma import open_meteo
from custom_components.skyluma.api import USER_AGENT
from custom_components.skyluma.const import (
    CONF_INDOOR_PM25,
    CONF_MIN_OUTDOOR_TEMPERATURE,
    CONF_SOURCE,
    DOMAIN,
    SOURCE_OPEN_METEO,
    SOURCE_SKYLUMA,
)
from custom_components.skyluma.diagnostics import async_get_config_entry_diagnostics
from custom_components.skyluma.open_meteo import (
    AIR_QUALITY_URL,
    FORECAST_URL,
)

from .conftest import (
    ENVIRONMENT_URL,
    LATITUDE,
    LONGITUDE,
    URL,
    WEATHER_URL,
    advance,
    configure_flow,
    make_entry,
    setup_integration,
)
from .test_open_meteo import load

PLACE = {CONF_LATITUDE: 37.98377, CONF_LONGITUDE: 23.72754}
# A location alone: what one who chose Open-Meteo submits.
DIRECT = {CONF_LOCATION: PLACE}
DIRECT_DATA = {
    CONF_SOURCE: SOURCE_OPEN_METEO,
    CONF_LATITUDE: LATITUDE,
    CONF_LONGITUDE: LONGITUDE,
}
INDOOR = "sensor.living_room_pm25"
PM25_ATTRIBUTES = {"device_class": "pm25", "unit_of_measurement": "μg/m³"}
WEATHER = "weather.skyluma_home"
TEMPERATURE = "sensor.skyluma_home_outdoor_temperature"
PM25 = "sensor.skyluma_home_outdoor_pm2_5"
MINIMUM = "sensor.skyluma_home_minimum_outdoor_temperature"
RATINGS = "sensor.skyluma_home_too_cold_ratings"
STATUS = "sensor.skyluma_home_service_status"
RECOMMENDATION = "sensor.skyluma_home_ventilation_recommendation"
# The recorded air-quality answer holds this moment. The weather answer was
# made for another day and is moved here, whole days so that its days stay
# days.
NOW = "2026-11-15T10:20:00Z"
_DAYS_BACK = 61
# The time between two weather requests, and the margin of the schedule.
STEP = timedelta(minutes=30, seconds=2)


def open_meteo_weather() -> dict[str, Any]:
    """Return a weather answer of Open-Meteo for the moment of the tests."""
    answer = load("weather", "conditions_isolated_rain_athens_20270115T102000Z")
    back = _DAYS_BACK * 86400

    def moved(value: Any) -> Any:
        if isinstance(value, list):
            return [moved(item) for item in value]
        return value - back

    answer["current"]["time"] -= back
    answer["hourly"]["time"] = moved(answer["hourly"]["time"])
    for member in ("time", "sunrise", "sunset"):
        answer["daily"][member] = moved(answer["daily"][member])
    return answer


@pytest.fixture
def at_recorded_moment(freezer: FrozenDateTimeFactory) -> FrozenDateTimeFactory:
    freezer.move_to(NOW)
    return freezer


@pytest.fixture
def mock_open_meteo(
    aioclient_mock: AiohttpClientMocker, at_recorded_moment: FrozenDateTimeFactory
) -> AiohttpClientMocker:
    """Answer both Open-Meteo endpoints. Nothing else is answered."""
    aioclient_mock.get(AIR_QUALITY_URL, json=load("air_quality", "belgium"))
    aioclient_mock.get(FORECAST_URL, json=open_meteo_weather())
    return aioclient_mock


def hosts(mock: AiohttpClientMocker) -> list[str]:
    return [call[1].host for call in mock.mock_calls]


def direct_entry(options: dict[str, Any] | None = None) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN, title="Home", data=DIRECT_DATA, options=options or {}
    )


@pytest.fixture
def no_setup() -> Iterator[None]:
    """Keep a flow test from setting up the entry it creates."""
    with patch("custom_components.skyluma.async_setup_entry", return_value=None):
        yield


# --- Choosing -----------------------------------------------------------------


@pytest.mark.usefixtures("no_setup")
async def test_a_location_can_be_added_without_any_skyluma_server(
    hass: HomeAssistant, mock_open_meteo: AiohttpClientMocker
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    result = await configure_flow(hass, result["flow_id"], DIRECT)
    # No server step: the sensors come next.
    assert result["step_id"] == "indoor"
    result = await configure_flow(hass, result["flow_id"], {})

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == DIRECT_DATA
    # One request, to Open-Meteo, with the rounded place and nothing else
    # about the installation.
    assert len(mock_open_meteo.mock_calls) == 1
    url = mock_open_meteo.mock_calls[0][1]
    assert url.host == "air-quality-api.open-meteo.com"
    assert (url.query["latitude"], url.query["longitude"]) == ("37.98", "23.73")


@pytest.mark.usefixtures("no_setup")
async def test_the_source_must_be_chosen(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    # A menu has no entry that is chosen already, and nobody is asked
    # anything before the user has picked one.
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == [SOURCE_OPEN_METEO, SOURCE_SKYLUMA]
    assert aioclient_mock.mock_calls == []

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": SOURCE_OPEN_METEO}
    )
    # Open-Meteo has no address to ask for.
    assert [str(key) for key in result["data_schema"].schema] == [
        CONF_NAME,
        CONF_LOCATION,
    ]


@pytest.mark.usefixtures("no_setup")
@pytest.mark.parametrize(
    ("response", "error"),
    [
        ({"status": 503}, "cannot_connect_open_meteo"),
        ({"status": 429}, "cannot_connect_open_meteo"),
        ({"exc": TimeoutError()}, "cannot_connect_open_meteo"),
        ({"status": 400}, "invalid_response_open_meteo"),
        ({"json": {"hourly": {}}}, "invalid_response_open_meteo"),
    ],
)
async def test_open_meteo_failing_is_said_in_its_own_words(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    response: dict[str, Any],
    error: str,
) -> None:
    aioclient_mock.get(AIR_QUALITY_URL, **response)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )

    result = await configure_flow(hass, result["flow_id"], DIRECT)

    assert result["step_id"] == SOURCE_OPEN_METEO
    assert result["errors"] == {"base": error}
    # Not asked again at once, and no other source is tried in its place.
    result = await configure_flow(hass, result["flow_id"], DIRECT)
    assert result["errors"] == {"base": "asked_recently_open_meteo"}
    assert hosts(aioclient_mock) == ["air-quality-api.open-meteo.com"]


@pytest.mark.usefixtures("no_setup")
async def test_a_place_can_be_set_up_once_for_each_source(
    hass: HomeAssistant,
    mock_open_meteo: AiohttpClientMocker,
    environment_response: dict[str, Any],
) -> None:
    mock_open_meteo.get(ENVIRONMENT_URL, json=environment_response)
    direct_entry().add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await configure_flow(hass, result["flow_id"], DIRECT)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await configure_flow(
        hass, result["flow_id"], {CONF_LOCATION: PLACE, CONF_URL: URL}
    )
    assert result["step_id"] == "indoor"


@pytest.mark.usefixtures("no_setup")
async def test_an_entry_from_before_the_choice_counts_as_its_server(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    make_entry().add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await configure_flow(
        hass, result["flow_id"], {CONF_LOCATION: PLACE, CONF_URL: URL}
    )

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


@pytest.mark.usefixtures("no_setup")
async def test_reconfigure_shows_what_the_entry_uses(hass: HomeAssistant) -> None:
    def suggested(result: Any) -> dict[str, Any]:
        return {
            str(key): key.description["suggested_value"]
            for key in result["data_schema"].schema
        }

    async def choose(result: Any, source: str) -> Any:
        return await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": f"reconfigure_{source}"}
        )

    place = {CONF_LATITUDE: LATITUDE, CONF_LONGITUDE: LONGITUDE}
    # An entry from before there was a choice.
    old = make_entry()
    old.add_to_hass(hass)
    result = await old.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.MENU
    assert result["description_placeholders"]["current"] == "SkyLuma Server"
    result = await choose(result, SOURCE_SKYLUMA)
    assert suggested(result) == {CONF_LOCATION: place, CONF_URL: URL}

    direct = direct_entry()
    direct.add_to_hass(hass)
    result = await direct.start_reconfigure_flow(hass)
    assert result["description_placeholders"]["current"] == "Open-Meteo Direct"
    # One who goes from Open-Meteo to a server is offered the public one.
    result = await choose(result, SOURCE_SKYLUMA)
    assert suggested(result) == {CONF_LOCATION: place, CONF_URL: "https://skyluma.app"}
    result = await direct.start_reconfigure_flow(hass)
    result = await choose(result, SOURCE_OPEN_METEO)
    assert suggested(result) == {CONF_LOCATION: place}


# --- Running on Open-Meteo alone -----------------------------------------------------


async def test_open_meteo_alone_gives_everything(
    hass: HomeAssistant, mock_open_meteo: AiohttpClientMocker
) -> None:
    """The SkyLuma server is not mocked: a request to it would fail the test."""
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    entry = direct_entry({CONF_INDOOR_PM25: INDOOR})

    await setup_integration(hass, entry)

    assert sorted(set(hosts(mock_open_meteo))) == [
        "air-quality-api.open-meteo.com",
        "api.open-meteo.com",
    ]
    assert hass.states.get(STATUS).state == "operational"
    assert hass.states.get(TEMPERATURE).state == "10.4"
    assert hass.states.get(WEATHER).state == "cloudy"
    assert float(hass.states.get(PM25).state) >= 0
    # Too cold outside by the forecast: a decision, made from Open-Meteo's data.
    recommendation = hass.states.get("sensor.skyluma_home_ventilation_recommendation")
    assert recommendation.state == "do_not_ventilate"
    # Nobody adapted the data on the way, and the credit says so.
    assert hass.states.get(WEATHER).attributes["attribution"] == (
        "Weather data by Open-Meteo.com (CC BY 4.0). "
        "UV index from CAMS by Open-Meteo.com (CC BY 4.0)."
    )
    assert hass.states.get(TEMPERATURE).attributes["attribution"] == (
        "Weather data by Open-Meteo.com (CC BY 4.0)."
    )
    assert hass.states.get(PM25).attributes["attribution"] == (
        "Air quality, UV and pollen forecast from CAMS by Open-Meteo.com (CC BY 4.0)."
    )
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.entry_id), entry.entry_id
    )
    assert device.configuration_url == "https://open-meteo.com"


async def test_polling_is_the_same_for_open_meteo(
    hass: HomeAssistant,
    mock_open_meteo: AiohttpClientMocker,
    at_recorded_moment: FrozenDateTimeFactory,
) -> None:
    await setup_integration(hass, direct_entry())
    assert len(mock_open_meteo.mock_calls) == 2

    for _ in range(2):
        await advance(hass, at_recorded_moment, STEP)

    # An hour: weather twice more, air quality once more.
    assert hosts(mock_open_meteo)[2:].count("api.open-meteo.com") == 2
    assert hosts(mock_open_meteo)[2:].count("air-quality-api.open-meteo.com") == 1


async def test_an_outage_of_open_meteo_never_turns_to_a_server(
    hass: HomeAssistant,
    mock_open_meteo: AiohttpClientMocker,
    at_recorded_moment: FrozenDateTimeFactory,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
) -> None:
    await setup_integration(hass, direct_entry())
    mock_open_meteo.clear_requests()
    mock_open_meteo.get(AIR_QUALITY_URL, status=503)
    mock_open_meteo.get(FORECAST_URL, status=429, headers={"Retry-After": "600"})
    # A server that would answer, were it asked.
    mock_open_meteo.get(ENVIRONMENT_URL, json=environment_response)
    mock_open_meteo.get(WEATHER_URL, json=weather_response)
    mock_open_meteo.get("https://skyluma.app/api/weather", json=weather_response)

    for _ in range(6):
        await advance(hass, at_recorded_moment, STEP)

    assert mock_open_meteo.mock_calls
    assert set(hosts(mock_open_meteo)) <= {
        "air-quality-api.open-meteo.com",
        "api.open-meteo.com",
    }
    assert hass.states.get(STATUS).state != "operational"
    # Three hours on, the air-quality forecast is too old to be shown.
    assert hass.states.get(PM25).state == "unavailable"


async def test_the_recommendation_names_the_source_that_was_asked(
    hass: HomeAssistant, mock_open_meteo: AiohttpClientMocker
) -> None:
    """The server's wording is pinned in test_recommendation.py."""
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    mock_open_meteo.clear_requests()
    mock_open_meteo.get(AIR_QUALITY_URL, status=503)
    mock_open_meteo.get(FORECAST_URL, json=open_meteo_weather())

    await setup_integration(hass, direct_entry({CONF_INDOOR_PM25: INDOOR}))

    recommendation = hass.states.get(RECOMMENDATION)
    assert recommendation.state == "insufficient_data"
    assert recommendation.attributes["explanation"] == (
        "Not enough data for a recommendation: "
        "outdoor PM2.5 is missing (Open-Meteo has not delivered it)."
    )
    assert recommendation.attributes["summary"] == "No outdoor PM2.5 data"


async def test_diagnostics_name_the_source_and_no_place(
    hass: HomeAssistant, mock_open_meteo: AiohttpClientMocker
) -> None:
    entry = direct_entry()
    await setup_integration(hass, entry)

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)

    assert diagnostics["entry"] == {
        "title": "**REDACTED**",
        "source": "open_meteo",
        "latitude": "**REDACTED**",
        "longitude": "**REDACTED**",
    }
    assert diagnostics["connection"]["status"] == "operational"


# --- Changing the source of a location ---------------------------------------------

LEARNED = {
    "baseline": 12.0,
    "adjustment": 2.0,
    "ratings": 1,
    "last_rated": None,
    "recommendation": None,
    "events": [
        {
            "at": "2026-11-10T15:05:00+00:00",
            "previous": 12.0,
            "new": 14.0,
            "reason": "too_cold_feedback",
        }
    ],
}


def kept(hass: HomeAssistant, entry: MockConfigEntry) -> dict[str, Any]:
    """Return what must stay the same when only the source changes."""
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.entry_id), entry.entry_id
    )
    return {
        "entry": entry.entry_id,
        "title": entry.title,
        "options": dict(entry.options),
        "device": device.id,
        "device_name": device.name,
        "entities": sorted(
            (item.entity_id, item.unique_id, item.id, item.disabled_by)
            for item in entities
        ),
        "learned": (hass.states.get(MINIMUM).state, hass.states.get(RATINGS).state),
    }


async def test_a_new_name_changes_nothing_else(
    hass: HomeAssistant,
    mock_open_meteo: AiohttpClientMocker,
    storage: dict[str, Any],
    at_recorded_moment: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Without loading the entry again, asking the source or a deprecated call."""
    entry = MockConfigEntry(domain=DOMAIN, title="Home", data=DIRECT_DATA)
    key = f"{DOMAIN}.{entry.entry_id}"
    storage[key] = {"version": 1, "minor_version": 1, "key": key, "data": LEARNED}
    await setup_integration(hass, entry)
    before, loaded = kept(hass, entry), entry.runtime_data
    since = {one.entity_id: one.last_changed for one in hass.states.async_all()}
    assert before["learned"] == ("14.0", "1")
    mock_open_meteo.mock_calls.clear()
    caplog.clear()

    result = await entry.start_reconfigure_flow(hass)
    for user_input in ({"next_step_id": "reconfigure_name"}, {CONF_NAME: "Volos"}):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input
        )
    await hass.async_block_till_done()

    assert result["reason"] == "reconfigure_successful"
    new_name = {"title": "Volos", "device_name": "SkyLuma Volos"}
    assert kept(hass, entry) == before | new_name
    assert entry.runtime_data is loaded
    assert since == {one.entity_id: one.last_changed for one in hass.states.async_all()}
    assert storage[key]["data"] == LEARNED
    assert mock_open_meteo.mock_calls == []
    assert "deprecated" not in caplog.text


async def test_changing_the_source_keeps_everything_else(
    hass: HomeAssistant,
    mock_open_meteo: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
    storage: dict[str, Any],
    at_recorded_moment: FrozenDateTimeFactory,
) -> None:
    # The recorded SkyLuma answers are of another day; that the server
    # answers is all that matters here.
    mock_open_meteo.get(ENVIRONMENT_URL, json=environment_response)
    mock_open_meteo.get(WEATHER_URL, json=weather_response)
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    # An installation from before there was a choice, with a history.
    entry = make_entry({CONF_INDOOR_PM25: INDOOR, CONF_MIN_OUTDOOR_TEMPERATURE: 12.0})
    key = f"{DOMAIN}.{entry.entry_id}"
    storage[key] = {"version": 1, "minor_version": 1, "key": key, "data": LEARNED}
    await setup_integration(hass, entry)
    before = kept(hass, entry)
    assert before["learned"] == ("14.0", "1")
    assert len(before["entities"]) == 46
    assert set(hosts(mock_open_meteo)) == {"skyluma.test"}
    assert "adapted by SkyLuma" in hass.states.get(PM25).attributes["attribution"]

    # To Open-Meteo itself.
    mock_open_meteo.mock_calls.clear()
    result = await entry.start_reconfigure_flow(hass)
    result = await configure_flow(
        hass,
        result["flow_id"],
        {
            CONF_LOCATION: {CONF_LATITUDE: LATITUDE, CONF_LONGITUDE: LONGITUDE},
        },
    )
    await hass.async_block_till_done()

    assert result["reason"] == "reconfigure_successful"
    assert entry.data == DIRECT_DATA
    assert kept(hass, entry) == before
    assert storage[key]["data"] == LEARNED
    assert hass.states.get(TEMPERATURE).state == "10.4"
    assert "SkyLuma" not in hass.states.get(PM25).attributes["attribution"]
    assert set(hosts(mock_open_meteo)) == {
        "air-quality-api.open-meteo.com",
        "api.open-meteo.com",
    }

    # And back to the server.
    mock_open_meteo.mock_calls.clear()
    result = await entry.start_reconfigure_flow(hass)
    result = await configure_flow(
        hass,
        result["flow_id"],
        {
            CONF_LOCATION: {CONF_LATITUDE: LATITUDE, CONF_LONGITUDE: LONGITUDE},
            CONF_URL: URL,
        },
    )
    await hass.async_block_till_done()

    assert result["reason"] == "reconfigure_successful"
    assert entry.data == {
        CONF_SOURCE: SOURCE_SKYLUMA,
        CONF_URL: URL,
        CONF_LATITUDE: LATITUDE,
        CONF_LONGITUDE: LONGITUDE,
    }
    assert kept(hass, entry) == before
    assert storage[key]["data"] == LEARNED
    # The server answered for this place minutes ago, and what it said is
    # still in use: it is asked again when its turn comes, and nobody else is.
    assert hosts(mock_open_meteo) == []
    for _ in range(2):
        await advance(hass, at_recorded_moment, STEP)
    assert set(hosts(mock_open_meteo)) == {"skyluma.test"}


async def test_a_change_that_fails_leaves_the_entry_on_its_source(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
) -> None:
    entry = make_entry()
    await setup_integration(hass, entry)
    mock_skyluma.get(AIR_QUALITY_URL, status=503)

    result = await entry.start_reconfigure_flow(hass)
    result = await configure_flow(
        hass,
        result["flow_id"],
        {
            CONF_LOCATION: {CONF_LATITUDE: LATITUDE, CONF_LONGITUDE: LONGITUDE},
        },
    )

    assert result["step_id"] == "reconfigure_open_meteo"
    assert result["errors"] == {"base": "cannot_connect_open_meteo"}
    assert CONF_SOURCE not in entry.data
    assert entry.data[CONF_URL] == URL


# --- Where the requests really go ---------------------------------------------------


async def test_what_each_destination_receives(
    hass: HomeAssistant,
    aiohttp_server: Any,
    socket_enabled: None,
    at_recorded_moment: FrozenDateTimeFactory,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Two real local receivers, reached through Home Assistant's own session.

    One stands in for Open-Meteo's two hosts and one for a SkyLuma server.
    Only the two addresses of Open-Meteo are replaced.
    """
    received: dict[str, list[tuple[str, dict[str, str], dict[str, str]]]] = {
        "open-meteo": [],
        "skyluma": [],
    }

    def answer(who: str, body: dict[str, Any]) -> Any:
        async def handler(request: web.Request) -> web.Response:
            received[who].append(
                (request.path, dict(request.query), dict(request.headers))
            )
            return web.json_response(body)

        return handler

    provider = web.Application()
    provider.router.add_get(
        "/v1/air-quality", answer("open-meteo", load("air_quality", "belgium"))
    )
    provider.router.add_get("/v1/forecast", answer("open-meteo", open_meteo_weather()))
    provider_server = await aiohttp_server(provider)
    backend = web.Application()
    backend.router.add_get("/api/environment", answer("skyluma", environment_response))
    backend.router.add_get("/api/weather", answer("skyluma", weather_response))
    backend_server = await aiohttp_server(backend)
    backend_url = str(backend_server.make_url("")).rstrip("/")
    monkeypatch.setattr(
        open_meteo, "AIR_QUALITY_URL", str(provider_server.make_url("/v1/air-quality"))
    )
    monkeypatch.setattr(
        open_meteo, "FORECAST_URL", str(provider_server.make_url("/v1/forecast"))
    )

    entry = direct_entry({CONF_INDOOR_PM25: INDOOR})
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    await setup_integration(hass, entry)

    assert [path for path, _, _ in received["open-meteo"]] == [
        "/v1/air-quality",
        "/v1/forecast",
    ]
    assert received["skyluma"] == []
    for _, query, headers in received["open-meteo"]:
        # The rounded place and the wanted variables: nothing about the
        # home, its sensors or the installation.
        assert (query["latitude"], query["longitude"]) == ("37.98", "23.73")
        assert set(query) <= {
            "latitude",
            "longitude",
            "current",
            "hourly",
            "daily",
            "timezone",
            "timeformat",
            "forecast_hours",
            "forecast_days",
            "domains",
            "cell_selection",
            "temperature_unit",
            "precipitation_unit",
            "wind_speed_unit",
        }
        assert headers["User-Agent"] == USER_AGENT
        assert "Cookie" not in headers
        assert "Authorization" not in headers
        assert "40" not in query.values()
    assert hass.states.get(TEMPERATURE).state == "10.4"

    # The same location on the server: from then on only the server is asked.
    received["open-meteo"].clear()
    result = await entry.start_reconfigure_flow(hass)
    result = await configure_flow(
        hass,
        result["flow_id"],
        {
            CONF_LOCATION: {CONF_LATITUDE: LATITUDE, CONF_LONGITUDE: LONGITUDE},
            CONF_URL: backend_url,
        },
    )
    await hass.async_block_till_done()

    assert result["reason"] == "reconfigure_successful"
    assert [path for path, _, _ in received["skyluma"]] == [
        "/api/environment",
        "/api/weather",
    ]
    assert received["open-meteo"] == []
