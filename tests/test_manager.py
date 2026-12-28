"""Tests for keeping the context snapshot up to date inside Home Assistant."""

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import (
    CONF_INDOOR_HUMIDITY,
    CONF_INDOOR_PM25,
    CONF_INDOOR_SENSOR_IDS,
    CONF_INDOOR_TEMPERATURE,
)
from custom_components.skyluma.context import Reason, Status
from custom_components.skyluma.manager import SkyLumaContext

from .conftest import (
    ENVIRONMENT_URL,
    RECORDED_AT,
    WEATHER_URL,
    advance,
    make_entry,
    reported_earlier,
    setup_integration,
)
from .inventory import AT_MOST

pytestmark = pytest.mark.usefixtures("recorded_time")

PM25 = "sensor.living_room_pm25"
TEMPERATURE = "sensor.living_room_temperature"
PM25_ATTRIBUTES = {"device_class": "pm25", "unit_of_measurement": "μg/m³"}
TEMPERATURE_ATTRIBUTES = {"device_class": "temperature", "unit_of_measurement": "°C"}


@pytest.fixture
def entry(hass: HomeAssistant, recorded_time: object) -> MockConfigEntry:
    """Return an entry that follows a PM2.5 and a temperature sensor."""
    hass.states.async_set(PM25, "40", PM25_ATTRIBUTES)
    hass.states.async_set(TEMPERATURE, "21.5", TEMPERATURE_ATTRIBUTES)
    return make_entry({CONF_INDOOR_PM25: PM25, CONF_INDOOR_TEMPERATURE: TEMPERATURE})


def context(entry: MockConfigEntry) -> SkyLumaContext:
    """Return the context of a loaded entry."""
    result: SkyLumaContext = entry.runtime_data.context
    return result


async def test_snapshot_after_setup(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker, entry: MockConfigEntry
) -> None:
    await setup_integration(hass, entry)

    snapshot = context(entry).snapshot
    assert snapshot.created_at == RECORDED_AT
    assert (snapshot.indoor.pm25.status, snapshot.indoor.pm25.value) == ("fresh", 40.0)
    assert snapshot.indoor.pm25.measured_at == RECORDED_AT
    assert snapshot.indoor.temperature.value == 21.5
    assert snapshot.indoor.humidity.reason is Reason.NOT_CONFIGURED
    assert snapshot.outdoor.pm25.value == 4.3
    assert snapshot.outdoor.temperature.value == 11.3
    # The next forecast hour begins before the sensors' readings expire.
    assert snapshot.next_change_at == RECORDED_AT.replace(hour=13, minute=0, second=0)
    assert snapshot.indoor.pm25.valid_until == RECORDED_AT + timedelta(hours=2)


async def test_no_entities_are_added_for_indoor_sensors(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)

    entries = er.async_entries_for_config_entry(entity_registry, entry.entry_id)
    assert len(entries) == AT_MOST
    assert not any("indoor" in e.entity_id for e in entries)


async def test_snapshot_follows_state_changes(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    mock_skyluma: AiohttpClientMocker,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    calls: list[float | None] = []
    context(entry).async_add_listener(
        lambda: calls.append(context(entry).snapshot.indoor.pm25.value)
    )

    recorded_time.tick(timedelta(minutes=3))
    hass.states.async_set(PM25, "55", PM25_ATTRIBUTES)
    await hass.async_block_till_done()

    pm25 = context(entry).snapshot.indoor.pm25
    assert (pm25.status, pm25.value) == (Status.FRESH, 55.0)
    assert pm25.measured_at == RECORDED_AT + timedelta(minutes=3)
    assert pm25.changed_at == RECORDED_AT + timedelta(minutes=3)
    assert calls == [55.0]
    # The other sensor did not report, so its reading keeps its age.
    assert context(entry).snapshot.indoor.temperature.measured_at == RECORDED_AT


async def test_unchanged_report_renews_freshness_but_not_the_change_time(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    mock_skyluma: AiohttpClientMocker,
    entry: MockConfigEntry,
) -> None:
    reported_earlier(hass, TEMPERATURE, 105)
    await setup_integration(hass, entry)

    recorded_time.tick(timedelta(minutes=12))
    hass.states.async_set(PM25, "40", PM25_ATTRIBUTES)
    await hass.async_block_till_done()

    pm25 = context(entry).snapshot.indoor.pm25
    assert pm25.measured_at == RECORDED_AT + timedelta(minutes=12)
    assert pm25.changed_at == RECORDED_AT
    assert pm25.valid_until == RECORDED_AT + timedelta(minutes=132)

    # Seven minutes later only the sensor that kept silent is stale.
    await advance(hass, recorded_time, timedelta(minutes=7))
    snapshot = context(entry).snapshot
    assert snapshot.indoor.pm25.status is Status.FRESH
    assert snapshot.indoor.temperature.status is Status.STALE


async def test_reading_expires_without_any_update(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    mock_skyluma: AiohttpClientMocker,
    entry: MockConfigEntry,
) -> None:
    reported_earlier(hass, PM25, 105)
    await setup_integration(hass, entry)
    notified: list[Status] = []
    context(entry).async_add_listener(
        lambda: notified.append(context(entry).snapshot.indoor.pm25.status)
    )

    # A second before it is two hours old the reading holds.
    await advance(hass, recorded_time, timedelta(minutes=14, seconds=59))
    assert context(entry).snapshot.indoor.pm25.status is Status.FRESH
    requests = mock_skyluma.call_count

    # The expiry is scheduled; it needs neither a report nor a poll.
    await advance(hass, recorded_time, timedelta(seconds=2))
    pm25 = context(entry).snapshot.indoor.pm25
    assert (pm25.status, pm25.reason, pm25.value) == (
        Status.STALE,
        Reason.TOO_OLD,
        40.0,
    )
    assert notified[-1] is Status.STALE
    assert mock_skyluma.call_count == requests

    # A new report makes it fresh again.
    hass.states.async_set(PM25, "38", PM25_ATTRIBUTES)
    await hass.async_block_till_done()
    assert context(entry).snapshot.indoor.pm25.status is Status.FRESH


@pytest.mark.parametrize(
    ("state", "attributes", "status", "reason"),
    [
        ("unavailable", {}, Status.MISSING, Reason.UNAVAILABLE),
        ("unknown", PM25_ATTRIBUTES, Status.MISSING, Reason.UNKNOWN),
        ("error", PM25_ATTRIBUTES, Status.INVALID, Reason.NOT_NUMERIC),
        ("40", {"unit_of_measurement": "ppm"}, Status.INVALID, Reason.UNSUPPORTED_UNIT),
        ("40", {}, Status.INVALID, Reason.UNSUPPORTED_UNIT),
        ("-5", PM25_ATTRIBUTES, Status.INVALID, Reason.OUT_OF_RANGE),
    ],
)
async def test_unusable_sensor_states(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    entry: MockConfigEntry,
    state: str,
    attributes: dict[str, str],
    status: Status,
    reason: Reason,
) -> None:
    await setup_integration(hass, entry)

    hass.states.async_set(PM25, state, attributes)
    await hass.async_block_till_done()

    snapshot = context(entry).snapshot
    assert (snapshot.indoor.pm25.status, snapshot.indoor.pm25.reason) == (
        status,
        reason,
    )
    assert snapshot.indoor.pm25.value is None
    assert snapshot.indoor.temperature.status is Status.FRESH
    assert snapshot.outdoor.pm25.status is Status.FRESH


async def test_removed_sensor(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker, entry: MockConfigEntry
) -> None:
    await setup_integration(hass, entry)

    hass.states.async_remove(PM25)
    await hass.async_block_till_done()

    pm25 = context(entry).snapshot.indoor.pm25
    assert (pm25.status, pm25.reason) == (Status.MISSING, Reason.ENTITY_NOT_FOUND)
    assert entry.state is ConfigEntryState.LOADED

    # It is picked up again when it comes back.
    hass.states.async_set(PM25, "33", PM25_ATTRIBUTES)
    await hass.async_block_till_done()
    assert context(entry).snapshot.indoor.pm25.value == 33.0


async def test_sensor_missing_at_setup(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    entry = make_entry({CONF_INDOOR_PM25: "sensor.not_there_yet"})

    await setup_integration(hass, entry)

    pm25 = context(entry).snapshot.indoor.pm25
    assert (pm25.status, pm25.reason) == (Status.MISSING, Reason.ENTITY_NOT_FOUND)

    hass.states.async_set("sensor.not_there_yet", "12", PM25_ATTRIBUTES)
    await hass.async_block_till_done()
    assert context(entry).snapshot.indoor.pm25.value == 12.0


async def test_renamed_sensor_is_followed(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
) -> None:
    registered = entity_registry.async_get_or_create(
        "sensor", "zigbee", "air-monitor-pm25", suggested_object_id="air_monitor_pm25"
    )
    hass.states.async_set(registered.entity_id, "40", PM25_ATTRIBUTES)
    entry = make_entry(
        {CONF_INDOOR_PM25: registered.entity_id, CONF_INDOOR_HUMIDITY: "sensor.other"}
    )
    await setup_integration(hass, entry)

    entity_registry.async_update_entity(
        registered.entity_id, new_entity_id="sensor.kitchen_pm25"
    )
    hass.states.async_set("sensor.kitchen_pm25", "41", PM25_ATTRIBUTES)
    await hass.async_block_till_done()

    assert entry.options == {
        CONF_INDOOR_PM25: "sensor.kitchen_pm25",
        CONF_INDOOR_HUMIDITY: "sensor.other",
        CONF_INDOOR_SENSOR_IDS: {CONF_INDOOR_PM25: registered.id},
    }
    assert entry.state is ConfigEntryState.LOADED
    assert context(entry).snapshot.indoor.pm25.value == 41.0


async def test_other_registry_updates_are_ignored(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    mock_skyluma: AiohttpClientMocker,
) -> None:
    registered = entity_registry.async_get_or_create("sensor", "zigbee", "pm25")
    hass.states.async_set(registered.entity_id, "40", PM25_ATTRIBUTES)
    entry = make_entry({CONF_INDOOR_PM25: registered.entity_id})
    await setup_integration(hass, entry)
    before = context(entry)

    entity_registry.async_update_entity(registered.entity_id, name="Air monitor")
    await hass.async_block_till_done()

    assert context(entry) is before
    assert entry.options[CONF_INDOOR_PM25] == registered.entity_id


async def test_unload_stops_following_everything(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    mock_skyluma: AiohttpClientMocker,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    unloaded = context(entry)
    before = unloaded.snapshot
    requests = mock_skyluma.call_count

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

    hass.states.async_set(PM25, "99", PM25_ATTRIBUTES)
    await advance(hass, recorded_time, timedelta(hours=3))

    assert unloaded.snapshot is before
    assert mock_skyluma.call_count == requests
    # The test harness fails this test if a timer is still scheduled.


async def test_reload_does_not_duplicate_subscriptions(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker, entry: MockConfigEntry
) -> None:
    await setup_integration(hass, entry)
    first = context(entry)
    old_calls: list[None] = []
    first.async_add_listener(lambda: old_calls.append(None))

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    second = context(entry)
    new_calls: list[None] = []
    second.async_add_listener(lambda: new_calls.append(None))

    hass.states.async_set(PM25, "56", PM25_ATTRIBUTES)
    await hass.async_block_till_done()

    assert second is not first
    assert second.snapshot.indoor.pm25.value == 56.0
    assert len(new_calls) == 1
    assert old_calls == []
    assert first.snapshot.indoor.pm25.value == 40.0


async def test_listener_can_be_removed(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker, entry: MockConfigEntry
) -> None:
    await setup_integration(hass, entry)
    calls: list[None] = []
    remove = context(entry).async_add_listener(lambda: calls.append(None))

    remove()
    hass.states.async_set(PM25, "56", PM25_ATTRIBUTES)
    await hass.async_block_till_done()

    assert calls == []


@pytest.mark.parametrize("failing", ["environment", "weather"])
async def test_partial_skyluma_failure_keeps_the_rest_usable(
    hass: HomeAssistant,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
    entry: MockConfigEntry,
    failing: str,
) -> None:
    if failing == "environment":
        aioclient_mock.get(ENVIRONMENT_URL, status=503)
        aioclient_mock.get(WEATHER_URL, json=weather_response)
    else:
        aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
        aioclient_mock.get(WEATHER_URL, exc=TimeoutError())

    await setup_integration(hass, entry)

    snapshot = context(entry).snapshot
    assert snapshot.indoor.pm25.status is Status.FRESH
    air_quality_missing = failing == "environment"
    assert (snapshot.outdoor.pm25.reason is Reason.NO_DATA) is air_quality_missing
    assert (snapshot.outdoor.pm25.status is Status.FRESH) is not air_quality_missing
    assert (snapshot.outdoor.temperature.reason is Reason.NO_DATA) is (
        not air_quality_missing
    )


async def test_snapshot_follows_skyluma_refreshes(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
    mock_skyluma: AiohttpClientMocker,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    assert context(entry).snapshot.outdoor.pm25.value == 4.3

    # The next request is an hour later, in the second forecast hour.
    environment_response["hourly"][1]["pm25"] = 55.0
    environment_response["fetchedAt"] = "2026-12-26T12:28:42Z"
    aioclient_mock.clear_requests()
    aioclient_mock.get(ENVIRONMENT_URL, json=environment_response)
    aioclient_mock.get(WEATHER_URL, json=weather_response)
    await advance(hass, recorded_time, timedelta(minutes=60, seconds=2))

    outdoor = context(entry).snapshot.outdoor
    assert outdoor.pm25.value == 55.0
    assert outdoor.pm25.retrieved_at == dt_util.parse_datetime("2026-12-26T12:28:42Z")


async def test_indoor_readings_never_leave_home_assistant(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    mock_skyluma: AiohttpClientMocker,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    assert mock_skyluma.call_count == 2

    # Sensor activity alone causes no request at all.
    for value in ("41.7", "42.9", "43.1"):
        recorded_time.tick(timedelta(seconds=30))
        hass.states.async_set(PM25, value, PM25_ATTRIBUTES)
        hass.states.async_set(TEMPERATURE, "22.25", TEMPERATURE_ATTRIBUTES)
        await hass.async_block_till_done()
    assert mock_skyluma.call_count == 2

    await advance(hass, recorded_time, timedelta(minutes=30))
    assert mock_skyluma.call_count == 3

    for method, url, data, headers in mock_skyluma.mock_calls:
        assert method == "GET"
        assert data is None
        assert dict(url.query) == {"latitude": "37.98", "longitude": "23.73"}
        sent = f"{url} {dict(headers)}"
        for private in ("43.1", "22.25", "living_room", "sensor."):
            assert private not in sent
