"""Tests for when SkyLuma is asked, counted against a controlled clock."""

import asyncio
from datetime import datetime, timedelta
from itertools import pairwise
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.const import CONF_LATITUDE, CONF_LOCATION, CONF_LONGITUDE, CONF_URL
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)

from custom_components.skyluma.const import CONF_INDOOR_PM25, DOMAIN
from custom_components.skyluma.context import Reason, Source, Status

from .conftest import (
    RECORDED_AT,
    URL,
    advance,
    configure_flow,
    make_entry,
    setup_integration,
)

pytestmark = pytest.mark.usefixtures("recorded_time")

# One regular weather update: half an hour, and the margin with which it is
# planned. Air quality is asked every second one, and after a failure with
# the next.
STEP = timedelta(minutes=30, seconds=2)
HALF_HOUR = timedelta(minutes=30)
HOUR = timedelta(hours=1)
TEN_MINUTES = timedelta(minutes=10)
INDOOR = "sensor.living_room_pm25"
RECOMMENDATION = "sensor.skyluma_home_ventilation_recommendation"
SERVICE_STATUS = "sensor.skyluma_home_service_status"
PM25_ATTRIBUTES = {"device_class": "pm25", "unit_of_measurement": "μg/m³"}


class Server:
    """A SkyLuma server whose answers can change, and that notes every request."""

    def __init__(
        self,
        mocker: AiohttpClientMocker,
        environment: dict[str, Any],
        weather: dict[str, Any],
        url: str = URL,
    ) -> None:
        """Start by answering both endpoints with the recorded responses."""
        self._bodies = {"environment": environment, "weather": weather}
        self._answers: dict[str, dict[str, Any]] = {}
        # When each request arrived and for which endpoint, in order.
        self.log: list[tuple[datetime, str]] = []
        for endpoint in self._bodies:
            self.answer(endpoint)
            mocker.get(f"{url}/api/{endpoint}", side_effect=self._respond)

    async def _respond(
        self, method: str, url: Any, _data: Any
    ) -> AiohttpClientMockResponse:
        endpoint = url.path.rpartition("/")[2]
        self.log.append((dt_util.utcnow(), endpoint))
        answer = self._answers[endpoint]
        if "exc" in answer:
            raise answer["exc"]
        return AiohttpClientMockResponse(method, url, **answer)

    def answer(self, endpoint: str, **response: Any) -> None:
        """Answer an endpoint with the recorded response, or as given."""
        self._answers[endpoint] = response or {"json": self._bodies[endpoint]}

    def fail(self, endpoint: str, retry_after: int | None = None) -> None:
        """Answer an endpoint with 503, as when SkyLuma's budget is used up."""
        headers = {} if retry_after is None else {"Retry-After": str(retry_after)}
        self.answer(endpoint, status=503, headers=headers)

    def times(self, endpoint: str) -> list[datetime]:
        """Return when an endpoint was asked."""
        return [at for at, asked in self.log if asked == endpoint]

    def shortest_gap(self, endpoint: str) -> timedelta:
        """Return the shortest time between two requests to an endpoint."""
        times = self.times(endpoint)
        return min(
            (later - earlier for earlier, later in pairwise(times)),
            default=timedelta.max,
        )

    @property
    def requests(self) -> tuple[int, int]:
        """Return how often air quality and weather were asked for so far."""
        return len(self.times("environment")), len(self.times("weather"))


@pytest.fixture
def server(
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
) -> Server:
    """Return a SkyLuma server that answers and counts."""
    return Server(aioclient_mock, environment_response, weather_response)


@pytest.fixture
def entry() -> MockConfigEntry:
    """Return an entry that follows an indoor PM2.5 sensor."""
    return make_entry({CONF_INDOOR_PM25: INDOOR})


def outdoor(entry: MockConfigEntry) -> Any:
    """Return the outdoor part of the entry's snapshot."""
    return entry.runtime_data.context.snapshot.outdoor


def received(entry: MockConfigEntry) -> Any:
    """Return when the air quality in use arrived."""
    return entry.runtime_data.coordinator.data.environment_received_at


def stamp(moment: datetime) -> str:
    """Return a time as SkyLuma writes it."""
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def warm(weather: dict[str, Any], temperature: float = 18.0) -> None:
    """Make the weather answer warm enough to ventilate."""
    weather["current"]["temperature"] = temperature
    for hour in weather["hourly"]:
        hour["temperature"] = temperature


async def recommendation(hass: HomeAssistant) -> str:
    """Return the recommendation once the indoor sensor has reported again."""
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES, force_update=True)
    await hass.async_block_till_done()
    state = hass.states.get(RECOMMENDATION)
    assert state is not None
    return state.state


async def steps(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, count: int
) -> None:
    """Let `count` regular updates pass."""
    for _ in range(count):
        await advance(hass, freezer, STEP)


async def test_weather_every_thirty_minutes_air_quality_every_sixty(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    assert server.requests == (1, 1)

    await steps(hass, recorded_time, 1)
    assert server.requests == (1, 2)

    await steps(hass, recorded_time, 1)
    assert server.requests == (2, 3)

    # Two hours after the setup: 5 weather requests and 3 for air quality,
    # where asking every ten and thirty minutes made 13 and 5.
    await steps(hass, recorded_time, 2)
    assert server.requests == (3, 5)
    assert server.shortest_gap("environment") >= HOUR
    assert server.shortest_gap("weather") >= HALF_HOUR


async def test_answers_keep_the_time_they_arrived(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    """An update that does not ask for air quality does not make it newer."""
    await setup_integration(hass, entry)
    data = entry.runtime_data.coordinator.data
    assert data.environment_received_at == RECORDED_AT

    await steps(hass, recorded_time, 1)

    data = entry.runtime_data.coordinator.data
    assert data.environment_received_at == RECORDED_AT
    assert data.weather_received_at == RECORDED_AT + STEP
    assert outdoor(entry).pm25.retrieved_at == RECORDED_AT
    assert outdoor(entry).temperature.retrieved_at == RECORDED_AT + STEP


async def test_retry_after_is_followed_after_earlier_answers(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    server.fail("environment", retry_after=3600)
    await steps(hass, recorded_time, 2)
    assert server.requests == (2, 3)

    # For an hour air quality is left alone: by the retry that would follow
    # a failure after half an hour, and also when the user asks. The weather
    # is not held back by it.
    server.answer("environment")
    await steps(hass, recorded_time, 1)
    recorded_time.tick(timedelta(seconds=90))
    await entry.runtime_data.context.async_request_refresh()
    await advance(hass, recorded_time, timedelta(minutes=28))
    assert server.requests == (2, 5)

    # The cached forecast was used in the meantime, with its real age.
    assert outdoor(entry).pm25.status is Status.FRESH
    assert outdoor(entry).pm25.retrieved_at == RECORDED_AT

    await advance(hass, recorded_time, timedelta(seconds=30))
    assert server.requests[0] == 3
    assert received(entry) == RECORDED_AT + 2 * STEP + timedelta(hours=1, seconds=2)


async def test_retry_after_for_the_weather_alone(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    server.fail("weather", retry_after=2700)
    await steps(hass, recorded_time, 1)
    assert server.requests == (1, 2)

    # Asked not to call for 45 minutes: the next update leaves it out, while
    # air quality is asked for on its own schedule.
    server.answer("weather")
    await steps(hass, recorded_time, 1)
    assert server.requests == (2, 2)

    # The 45 minutes end between two regular updates, and it is asked then.
    await advance(hass, recorded_time, timedelta(minutes=14, seconds=50))
    assert server.requests == (2, 2)
    await advance(hass, recorded_time, timedelta(seconds=10))
    assert server.requests == (2, 3)
    assert outdoor(entry).temperature.status is Status.FRESH


async def test_retry_after_shorter_than_the_usual_wait_changes_nothing(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    server.fail("environment", retry_after=60)
    server.fail("weather", retry_after=60)
    await steps(hass, recorded_time, 2)
    assert server.requests == (2, 3)
    server.answer("environment")
    server.answer("weather")

    # A minute was asked for. Neither is asked again before its half hour.
    await advance(hass, recorded_time, timedelta(minutes=29))
    assert server.requests == (2, 3)
    await advance(hass, recorded_time, timedelta(minutes=1, seconds=2))
    assert server.requests == (3, 4)


async def test_retry_after_is_not_followed_forever(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    server.fail("weather", retry_after=10**9)
    await steps(hass, recorded_time, 1)
    server.answer("weather")

    await advance(hass, recorded_time, timedelta(hours=23, minutes=59))
    assert server.requests[1] == 2

    await advance(hass, recorded_time, timedelta(minutes=2))
    assert server.requests[1] == 3


async def test_one_endpoint_failing_does_not_hold_back_the_other(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    weather_response: dict[str, Any],
    entry: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    await setup_integration(hass, entry)
    server.fail("environment")
    weather_response["current"]["temperature"] = 3.5
    server.answer("weather")

    await steps(hass, recorded_time, 2)

    assert server.requests == (2, 3)
    assert outdoor(entry).temperature.value == 3.5
    # The forecast from before the failure is still used, as old as it is:
    # its second hour is the present one by now.
    assert outdoor(entry).pm25.value == 4.5
    assert outdoor(entry).pm25.retrieved_at == RECORDED_AT
    assert caplog.text.count("air quality forecast is unavailable") == 1

    # A failed request is repeated after half an hour, not after the hour
    # that follows an answer.
    server.answer("environment")
    await steps(hass, recorded_time, 1)
    assert server.requests == (3, 4)
    assert received(entry) == RECORDED_AT + 3 * STEP
    assert "air quality forecast is available again" in caplog.text
    assert caplog.text.count("air quality forecast is unavailable") == 1

    # Answered again, it is back to once an hour.
    await steps(hass, recorded_time, 1)
    assert server.requests == (3, 5)
    await steps(hass, recorded_time, 1)
    assert server.requests == (4, 6)
    assert server.shortest_gap("environment") >= HALF_HOUR
    assert server.shortest_gap("weather") >= HALF_HOUR


async def test_air_quality_that_keeps_failing_is_asked_every_half_hour(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
    entry: MockConfigEntry,
) -> None:
    warm(weather_response)
    await setup_integration(hass, entry)
    server.fail("environment")

    # Asked after an hour, and again half an hour later: the answer from the
    # setup is 90 minutes old by then and still in use.
    await steps(hass, recorded_time, 3)
    assert server.requests == (3, 4)
    assert outdoor(entry).pm25.status is Status.FRESH
    assert await recommendation(hass) == "ventilate"

    # A third failure, two hours after the last answer: it is too old now.
    await steps(hass, recorded_time, 1)
    assert server.requests == (4, 5)
    pm25 = outdoor(entry).pm25
    assert (pm25.status, pm25.reason) == (Status.STALE, Reason.TOO_OLD)
    assert await recommendation(hass) == "insufficient_data"

    # The next request is answered, and the recommendation is back.
    environment_response["fetchedAt"] = stamp(RECORDED_AT + 5 * STEP)
    server.answer("environment")
    await steps(hass, recorded_time, 1)
    assert server.requests == (5, 6)
    assert outdoor(entry).pm25.status is Status.FRESH
    assert await recommendation(hass) == "ventilate"
    assert server.shortest_gap("environment") >= HALF_HOUR


async def test_weather_failing_does_not_hold_back_air_quality(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    environment_response: dict[str, Any],
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    server.fail("weather")
    for hour in environment_response["hourly"]:
        hour["pm25"] = 9.5
    environment_response["current"]["pm25"] = 9.5

    await steps(hass, recorded_time, 2)

    assert server.requests == (2, 3)
    assert outdoor(entry).pm25.value == 9.5
    assert received(entry) == RECORDED_AT + 2 * STEP
    # The weather from before the failure keeps the time it arrived.
    assert entry.runtime_data.coordinator.data.weather_received_at == RECORDED_AT


async def test_complete_outage_is_asked_about_every_half_hour(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    environment_response: dict[str, Any],
    entry: MockConfigEntry,
) -> None:
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    await setup_integration(hass, entry)
    server.fail("environment")
    server.fail("weather")

    # Ninety minutes of failures. The weather is asked as often as when
    # SkyLuma answers; air quality after its hour and then every half hour.
    await steps(hass, recorded_time, 3)
    assert server.requests == (3, 4)
    assert server.shortest_gap("environment") >= HALF_HOUR
    assert server.shortest_gap("weather") >= HALF_HOUR
    data = entry.runtime_data.coordinator.data
    assert data.environment_received_at == RECORDED_AT
    assert data.weather_received_at == RECORDED_AT
    assert outdoor(entry).pm25.status is Status.FRESH

    await steps(hass, recorded_time, 1)
    pm25 = outdoor(entry).pm25
    assert (pm25.status, pm25.reason) == (Status.STALE, Reason.TOO_OLD)
    state = hass.states.get("sensor.skyluma_home_outdoor_pm2_5")
    assert state is not None
    assert state.state == "unavailable"

    # SkyLuma is back: both are there with the next update, at most half an
    # hour later.
    environment_response["fetchedAt"] = stamp(RECORDED_AT + 5 * STEP)
    server.answer("environment")
    server.answer("weather")
    await steps(hass, recorded_time, 1)
    assert entry.state is ConfigEntryState.LOADED
    assert server.requests == (5, 6)
    assert outdoor(entry).temperature.status is Status.FRESH
    assert outdoor(entry).temperature.retrieved_at == RECORDED_AT + 5 * STEP
    assert outdoor(entry).pm25.status is Status.FRESH
    assert received(entry) == RECORDED_AT + 5 * STEP
    assert server.shortest_gap("environment") >= HALF_HOUR


async def test_invalid_answer_keeps_the_previous_one(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    server.answer("environment", text="<html>Maintenance</html>")
    server.answer("weather", json={"provider": "openmeteo", "hourly": "none"})

    await steps(hass, recorded_time, 2)

    assert server.requests == (2, 3)
    # The second hour of the forecast that was kept is the present one now.
    assert outdoor(entry).pm25.value == 4.5
    assert outdoor(entry).pm25.retrieved_at == RECORDED_AT
    assert outdoor(entry).temperature.retrieved_at == RECORDED_AT

    # Like other failures: both are asked again after thirty minutes.
    await steps(hass, recorded_time, 1)
    assert server.requests == (3, 4)


@pytest.mark.parametrize(
    "failure", [{"exc": TimeoutError()}, {"exc": ConnectionResetError()}]
)
async def test_unreachable_server_counts_as_an_attempt(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
    failure: dict[str, Any],
) -> None:
    await setup_integration(hass, entry)
    server.answer("environment", **failure)
    server.answer("weather", **failure)

    await steps(hass, recorded_time, 3)

    assert server.requests == (3, 4)
    assert server.shortest_gap("environment") >= HALF_HOUR
    assert server.shortest_gap("weather") >= HALF_HOUR


async def test_requests_at_the_same_time_are_one_request(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    runtime = entry.runtime_data
    recorded_time.tick(timedelta(seconds=31))

    await asyncio.gather(
        runtime.coordinator.async_refresh(),
        *(runtime.context.async_request_refresh() for _ in range(5)),
        runtime.coordinator.async_refresh(),
    )

    assert server.requests == (1, 2)

    # A regular update and the user's request that meet do not add up either.
    # After half an hour the user's request reaches air quality as well.
    recorded_time.tick(STEP)
    await asyncio.gather(
        runtime.coordinator.async_refresh(), runtime.context.async_request_refresh()
    )
    assert server.requests == (2, 3)


async def test_request_of_the_user_does_not_get_around_a_failure(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    server.fail("environment")
    server.fail("weather")
    await steps(hass, recorded_time, 2)
    assert server.requests == (2, 3)
    server.answer("environment")
    server.answer("weather")

    # While healthy the user gets the weather after 30 seconds. After a
    # failure the user waits like the schedule does.
    for _ in range(29):
        recorded_time.tick(timedelta(seconds=61))
        await asyncio.gather(
            *(entry.runtime_data.context.async_request_refresh() for _ in range(3))
        )
    assert server.requests == (2, 3)

    recorded_time.tick(timedelta(seconds=61))
    await entry.runtime_data.context.async_request_refresh()
    assert server.requests == (3, 4)

    # Healthy again, the weather can be asked for after 30 seconds. Air
    # quality stays with its half hour.
    recorded_time.tick(timedelta(seconds=31))
    await entry.runtime_data.context.async_request_refresh()
    assert server.requests == (3, 5)
    assert server.shortest_gap("environment") >= HALF_HOUR


async def test_user_cannot_ask_for_air_quality_within_half_an_hour(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)

    for _ in range(4):
        recorded_time.tick(timedelta(seconds=31))
        await entry.runtime_data.context.async_request_refresh()

    assert server.requests == (1, 5)

    # After half an hour the user's request reaches air quality too, as
    # before: the schedule alone would wait for the hour.
    recorded_time.tick(timedelta(minutes=28))
    await entry.runtime_data.context.async_request_refresh()
    assert server.requests == (2, 6)
    assert server.shortest_gap("environment") >= HALF_HOUR


async def test_repeated_setup_does_not_get_around_a_failure(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    server.fail("environment")
    server.fail("weather")
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert server.requests == (1, 1)
    server.answer("environment")
    server.answer("weather")

    # Home Assistant repeats a failed setup, and the user may reload it by
    # hand. Neither reaches SkyLuma before the weather may be asked again.
    for _ in range(29):
        recorded_time.tick(timedelta(minutes=1))
        await hass.config_entries.async_reload(entry.entry_id)
        assert entry.state is ConfigEntryState.SETUP_RETRY
    assert server.requests == (1, 1)

    # After half an hour both are asked and the entry starts.
    recorded_time.tick(timedelta(seconds=62))
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert server.requests == (2, 2)
    assert outdoor(entry).temperature.status is Status.FRESH
    assert outdoor(entry).pm25.value == 4.3

    await steps(hass, recorded_time, 2)
    assert server.requests == (3, 4)
    assert server.shortest_gap("environment") >= HALF_HOUR
    assert server.shortest_gap("weather") >= HALF_HOUR


async def test_setup_that_keeps_failing_is_retried_by_home_assistant_at_our_pace(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    """Home Assistant alone would repeat the setup after 5, 10, 20… seconds."""
    server.fail("environment")
    server.fail("weather")
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)

    for _ in range(720):
        await advance(hass, recorded_time, timedelta(seconds=10))

    assert entry.state is ConfigEntryState.SETUP_RETRY
    # Two hours: never more than one of each in half an hour. It can be
    # less: Home Assistant waits some time of its own between two attempts.
    environment, weather = server.requests
    assert 3 <= environment <= 5
    assert 3 <= weather <= 5
    assert server.shortest_gap("environment") >= HALF_HOUR
    assert server.shortest_gap("weather") >= HALF_HOUR


async def test_retry_after_at_startup(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    server.fail("environment", retry_after=3300)
    server.fail("weather", retry_after=2400)
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert server.requests == (1, 1)
    server.answer("environment")
    server.answer("weather")

    recorded_time.tick(timedelta(minutes=39))
    await hass.config_entries.async_reload(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert server.requests == (1, 1)

    # Each endpoint is asked when its own time is over.
    recorded_time.tick(timedelta(minutes=1, seconds=1))
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert server.requests == (1, 2)

    await advance(hass, recorded_time, timedelta(minutes=14))
    assert server.requests[0] == 1
    await advance(hass, recorded_time, timedelta(minutes=1, seconds=2))
    assert server.requests[0] == 2


async def test_setup_with_one_endpoint_down(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    server.fail("environment")
    await setup_integration(hass, entry)

    assert entry.state is ConfigEntryState.LOADED
    assert outdoor(entry).temperature.status is Status.FRESH
    assert outdoor(entry).pm25.reason is Reason.NO_DATA

    # It is asked again after half an hour, not after the hour that follows
    # an answer.
    server.answer("environment")
    await advance(hass, recorded_time, timedelta(minutes=29))
    assert server.requests == (1, 1)
    await advance(hass, recorded_time, timedelta(minutes=1, seconds=2))
    assert server.requests == (2, 2)
    assert outdoor(entry).pm25.value == 4.3


async def test_reload_keeps_the_answers_and_the_schedule(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    await advance(hass, recorded_time, timedelta(minutes=4))

    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert server.requests == (1, 1)
    assert outdoor(entry).pm25.retrieved_at == RECORDED_AT
    assert outdoor(entry).temperature.retrieved_at == RECORDED_AT

    # The updates continue as if nothing had happened.
    await advance(hass, recorded_time, timedelta(minutes=26, seconds=2))
    assert server.requests == (1, 2)
    await steps(hass, recorded_time, 1)
    assert server.requests == (2, 3)


async def test_reload_does_not_forget_retry_after(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    server.fail("weather", retry_after=3600)
    await steps(hass, recorded_time, 1)
    server.answer("weather")

    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await steps(hass, recorded_time, 1)

    # Air quality had its regular turn; the weather was left alone.
    assert server.requests == (2, 2)


async def test_repeated_reloads_cause_no_request(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)

    for _ in range(20):
        recorded_time.tick(timedelta(seconds=20))
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert entry.state is ConfigEntryState.LOADED

    assert server.requests == (1, 1)
    await steps(hass, recorded_time, 3)
    assert server.shortest_gap("environment") >= HOUR
    assert server.shortest_gap("weather") >= HALF_HOUR


async def test_repeated_reloads_during_an_outage_cause_no_request(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    server.fail("environment")
    server.fail("weather")
    await steps(hass, recorded_time, 2)
    assert server.requests == (2, 3)

    for _ in range(20):
        recorded_time.tick(timedelta(seconds=20))
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        assert entry.state is ConfigEntryState.LOADED

    assert server.requests == (2, 3)
    # What was received before the outage is still what is shown.
    assert outdoor(entry).pm25.retrieved_at == RECORDED_AT


async def configure(
    hass: HomeAssistant, latitude: float = 37.98, longitude: float = 23.73
) -> Any:
    """Submit the first step of a new configuration."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    return await configure_flow(
        hass,
        result["flow_id"],
        {
            CONF_LOCATION: {CONF_LATITUDE: latitude, CONF_LONGITUDE: longitude},
            CONF_URL: URL,
        },
    )


async def test_configuration_and_first_setup_ask_once(
    hass: HomeAssistant, server: Server
) -> None:
    """The answer that showed the server to be one is the first one used."""
    result = await configure(hass)
    assert server.requests == (1, 0)

    result = await configure_flow(hass, result["flow_id"], {})
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    entry = result["result"]
    assert entry.state is ConfigEntryState.LOADED
    assert server.requests == (1, 1)
    assert outdoor(entry).pm25.value == 4.3
    assert outdoor(entry).pm25.retrieved_at == RECORDED_AT


async def test_configuration_started_again_asks_no_second_time(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, server: Server
) -> None:
    await configure(hass)
    recorded_time.tick(timedelta(minutes=5))

    result = await configure(hass)

    assert result["step_id"] == "indoor"
    assert server.requests == (1, 0)


async def test_configuration_that_failed_is_not_asked_again_at_once(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, server: Server
) -> None:
    server.fail("environment")
    result = await configure(hass)
    assert result["errors"] == {"base": "cannot_connect"}
    server.answer("environment")

    recorded_time.tick(timedelta(minutes=29))
    result = await configure(hass)
    assert result["errors"] == {"base": "asked_recently"}
    assert server.requests == (1, 0)

    # Another location is another matter.
    result = await configure(hass, 40.64, 22.94)
    assert result["step_id"] == "indoor"
    assert server.requests == (2, 0)

    recorded_time.tick(timedelta(minutes=1, seconds=1))
    result = await configure(hass)
    assert result["step_id"] == "indoor"
    assert server.requests == (3, 0)


async def test_configuration_follows_retry_after(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, server: Server
) -> None:
    server.fail("environment", retry_after=3600)
    await configure(hass)
    server.answer("environment")

    recorded_time.tick(timedelta(minutes=59))
    assert (await configure(hass))["errors"] == {"base": "asked_recently"}
    recorded_time.tick(timedelta(minutes=1, seconds=1))
    assert (await configure(hass))["step_id"] == "indoor"
    assert server.requests == (2, 0)


async def test_failed_check_says_when_it_can_be_repeated(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, server: Server
) -> None:
    await hass.config.async_set_time_zone("Europe/Athens")
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "skyluma"}
    )
    # Nothing failed yet, so there is nothing to wait for.
    assert result["description_placeholders"] == {
        "retry_time": "",
        "retry_minutes": "0",
    }
    server.fail("environment")

    # 14:18:41 local time; the next check is possible half an hour later.
    result = await configure(hass)
    assert result["errors"] == {"base": "cannot_connect"}
    assert result["description_placeholders"] == {
        "retry_time": "14:48",
        "retry_minutes": "30",
    }

    # Trying again does not move the time, and the wait is counted down.
    recorded_time.tick(timedelta(minutes=12, seconds=30))
    result = await configure(hass)
    assert result["errors"] == {"base": "asked_recently"}
    assert result["description_placeholders"] == {
        "retry_time": "14:48",
        "retry_minutes": "18",
    }
    recorded_time.tick(timedelta(minutes=17, seconds=20))
    result = await configure(hass)
    assert result["description_placeholders"]["retry_minutes"] == "1"
    assert server.requests == (1, 0)


async def test_failed_check_tells_the_time_skyluma_asked_for(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, server: Server
) -> None:
    await hass.config.async_set_time_zone("UTC")
    server.fail("environment", retry_after=5400)

    result = await configure(hass)

    assert result["description_placeholders"] == {
        "retry_time": "13:48",
        "retry_minutes": "90",
    }


async def test_failed_reconfiguration_says_when_it_can_be_repeated(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await hass.config.async_set_time_zone("UTC")
    await setup_integration(hass, entry)
    server.answer("environment", text="<html>Not SkyLuma</html>")

    result = await entry.start_reconfigure_flow(hass)
    result = await configure_flow(
        hass,
        result["flow_id"],
        {
            CONF_LOCATION: {CONF_LATITUDE: 40.64, CONF_LONGITUDE: 22.94},
            CONF_URL: URL,
        },
    )

    assert result["errors"] == {"base": "invalid_response"}
    assert result["description_placeholders"] == {
        "retry_time": "12:48",
        "retry_minutes": "30",
    }


async def test_other_location_is_asked_for_once(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    recorded_time.tick(timedelta(minutes=3))

    async def reconfigure(latitude: float, longitude: float) -> None:
        result = await entry.start_reconfigure_flow(hass)
        result = await configure_flow(
            hass,
            result["flow_id"],
            {
                CONF_LOCATION: {CONF_LATITUDE: latitude, CONF_LONGITUDE: longitude},
                CONF_URL: URL,
            },
        )
        await hass.async_block_till_done()
        assert result["reason"] == "reconfigure_successful"
        assert entry.state is ConfigEntryState.LOADED

    # The check of the flow is the air-quality request of the new location.
    await reconfigure(40.64, 22.94)
    assert server.requests == (2, 2)
    assert received(entry) == RECORDED_AT + timedelta(minutes=3)

    # Back at the first location within the half hour: what is known about
    # it is used, and nothing has become due.
    recorded_time.tick(timedelta(minutes=12))
    await reconfigure(37.98, 23.73)
    assert server.requests == (2, 2)
    assert received(entry) == RECORDED_AT


async def test_removing_and_adding_again_does_not_get_around_the_limit(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    recorded_time.tick(timedelta(minutes=2))

    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    again = make_entry()
    await setup_integration(hass, again)

    assert server.requests == (1, 1)
    assert outdoor(again).pm25.retrieved_at == RECORDED_AT


async def test_what_is_kept_goes_when_nothing_is_held_back_any_more(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    await configure(hass, 40.64, 22.94)
    await setup_integration(hass, entry)
    kept = hass.data[f"{DOMAIN}_outdoor"]
    assert len(kept) == 2

    # A location nobody uses is dropped once it could be asked again anyway.
    # The one in use stays, whatever its times say.
    await advance(hass, recorded_time, timedelta(minutes=61))
    await configure(hass, 52.37, 4.89)

    assert sorted(latitude for _url, latitude, _longitude in kept) == [37.98, 52.37]


async def test_sensor_reports_and_time_cause_no_request(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    entry: MockConfigEntry,
) -> None:
    """The snapshot is rebuilt from what is here; only the schedule asks."""
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    await setup_integration(hass, entry)

    for value in range(20):
        recorded_time.tick(timedelta(seconds=20))
        hass.states.async_set(INDOOR, str(30 + value), PM25_ATTRIBUTES)
        await hass.async_block_till_done()

    assert server.requests == (1, 1)
    assert entry.runtime_data.context.snapshot.indoor.pm25.value == 49.0


async def test_runtime_answer_without_current_air_quality(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
    entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, entry)
    environment_response["current"] = dict.fromkeys(environment_response["current"])
    # An hour later the second forecast hour is the present one.
    environment_response["hourly"][1]["pm25"] = 9.5
    weather_response["current"] = None
    server.answer("environment")
    server.answer("weather")

    await steps(hass, recorded_time, 2)

    assert outdoor(entry).pm25.value == 9.5
    temperature = outdoor(entry).temperature
    assert temperature.status is Status.FRESH
    assert temperature.value == weather_response["hourly"][1]["temperature"]
    assert temperature.source is Source.WEATHER_FORECAST


# --- A day of regular operation ----------------------------------------------------


class LiveServer(Server):
    """A SkyLuma server whose forecasts move with the clock.

    Air quality is answered as fetched `cached_for` ago, as SkyLuma does when
    another of its users asked for the same place before.
    """

    cached_for = timedelta()

    async def _respond(
        self, method: str, url: Any, _data: Any
    ) -> AiohttpClientMockResponse:
        now = dt_util.utcnow()
        hour = now.replace(minute=0, second=0, microsecond=0)
        environment, weather = self._bodies["environment"], self._bodies["weather"]
        environment["fetchedAt"] = stamp(now - self.cached_for)
        environment["current"]["time"] = stamp(hour)
        for body in (environment, weather):
            for ahead, entry in enumerate(body["hourly"]):
                entry["time"] = stamp(hour + ahead * HOUR)
        return await super()._respond(method, url, _data)


@pytest.fixture
def live(
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
) -> LiveServer:
    """Return a server with a present forecast, warm enough to ventilate."""
    # Eight forecast hours, where the recorded answer was cut to three.
    weather_response["hourly"] = [
        dict(weather_response["hourly"][number % 3]) for number in range(8)
    ]
    warm(weather_response)
    return LiveServer(aioclient_mock, environment_response, weather_response)


def watch(hass: HomeAssistant, entity_id: str) -> list[str]:
    """Return a list that receives every state the entity takes from now on."""
    seen: list[str] = []

    @callback
    def note(event: Event[EventStateChangedData]) -> None:
        if (state := event.data["new_state"]) is not None:
            seen.append(state.state)

    async_track_state_change_event(hass, entity_id, note)
    return seen


async def live_steps(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, count: int
) -> None:
    """Let `count` regular updates pass, the indoor sensor reporting meanwhile."""
    for _ in range(count):
        for part in (TEN_MINUTES, TEN_MINUTES, STEP - 2 * TEN_MINUTES):
            await advance(hass, freezer, part)
            hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES, force_update=True)
            await hass.async_block_till_done()


@pytest.mark.parametrize("cached_for", [timedelta(), timedelta(minutes=30)])
async def test_a_day_of_regular_operation(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    live: LiveServer,
    entry: MockConfigEntry,
    cached_for: timedelta,
) -> None:
    live.cached_for = cached_for
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    await setup_integration(hass, entry)
    assert live.requests == (1, 1)
    recommendations = watch(hass, RECOMMENDATION)
    services = watch(hass, SERVICE_STATUS)
    assert hass.states.get(RECOMMENDATION).state == "ventilate"

    for _ in range(48):
        await live_steps(hass, recorded_time, 1)
        assert outdoor(entry).pm25.status is Status.FRESH
        assert outdoor(entry).temperature.status is Status.FRESH
        assert outdoor(entry).temperature.source is Source.WEATHER_CURRENT

    # 24 hours: 48 scheduled weather requests and 24 for air quality, after
    # the one of each at the setup. Every ten and thirty minutes it was 144
    # and 48.
    environment, weather = live.requests
    assert (environment - 1, weather - 1) == (24, 48)
    assert live.shortest_gap("environment") >= HOUR
    assert live.shortest_gap("weather") >= HALF_HOUR
    # The recommendation never left "ventilate", and nothing was reported
    # as a problem with SkyLuma.
    assert set(recommendations) <= {"ventilate"}
    assert set(services) <= {"operational"}
    assert hass.states.get(RECOMMENDATION).state == "ventilate"
    assert hass.states.get(SERVICE_STATUS).state == "operational"


async def test_the_recommendation_names_the_provider_of_its_weather(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    live: LiveServer,
    entry: MockConfigEntry,
) -> None:
    """The dashboard card credits it, so a change must be written at once."""
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    await setup_integration(hass, entry)

    def provider() -> str | None:
        found: str | None = hass.states.get(RECOMMENDATION).attributes[
            "weather_provider"
        ]
        return found

    assert provider() == "openmeteo"
    for name in ("openweather", "another", "openmeteo"):
        live._bodies["weather"]["provider"] = name
        await live_steps(hass, recorded_time, 1)
        assert provider() == name

    # Weather that is no longer in use has no provider either.
    live.fail("weather")
    await live_steps(hass, recorded_time, 13)
    assert provider() is None


async def test_one_failed_weather_request_is_bridged_by_the_forecast(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    live: LiveServer,
    entry: MockConfigEntry,
) -> None:
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    await setup_integration(hass, entry)
    recommendations = watch(hass, RECOMMENDATION)
    live.fail("weather")
    await live_steps(hass, recorded_time, 1)
    assert live.requests == (1, 2)
    live.answer("weather")

    # An hour after the last answer the estimate for the present is too old,
    # and the forecast for this hour is used until the next request.
    for part in (TEN_MINUTES, TEN_MINUTES, timedelta(minutes=9, seconds=59)):
        await advance(hass, recorded_time, part)
        assert await recommendation(hass) == "ventilate"
    temperature = outdoor(entry).temperature
    assert temperature.status is Status.FRESH
    assert temperature.source is Source.WEATHER_FORECAST
    assert await recommendation(hass) == "ventilate"

    await advance(hass, recorded_time, timedelta(seconds=3))
    assert live.requests == (2, 3)
    assert outdoor(entry).temperature.source is Source.WEATHER_CURRENT
    assert set(recommendations) <= {"ventilate"}


async def test_weather_that_keeps_failing_is_asked_every_half_hour(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    live: LiveServer,
    entry: MockConfigEntry,
) -> None:
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    await setup_integration(hass, entry)
    recommendations = watch(hass, RECOMMENDATION)
    live.fail("weather")

    # Five and a half hours of failures: the forecast of the last answer
    # still covers the present hour, and the recommendation stands.
    await live_steps(hass, recorded_time, 11)
    assert live.requests[1] == 12
    assert live.shortest_gap("weather") >= HALF_HOUR
    assert set(recommendations) <= {"ventilate"}

    # Six hours after the last answer nothing of it is used any more.
    await live_steps(hass, recorded_time, 1)
    assert outdoor(entry).temperature.status is not Status.FRESH
    assert await recommendation(hass) == "insufficient_data"

    live.answer("weather")
    await live_steps(hass, recorded_time, 1)
    assert outdoor(entry).temperature.status is Status.FRESH
    assert await recommendation(hass) == "ventilate"


async def test_one_failed_air_quality_request_after_a_fresh_answer(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    live: LiveServer,
    entry: MockConfigEntry,
) -> None:
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    await setup_integration(hass, entry)
    recommendations = watch(hass, RECOMMENDATION)
    live.fail("environment")
    await live_steps(hass, recorded_time, 2)
    assert live.requests == (2, 3)

    live.answer("environment")
    await live_steps(hass, recorded_time, 1)

    assert live.requests == (3, 4)
    assert outdoor(entry).pm25.status is Status.FRESH
    assert set(recommendations) <= {"ventilate"}


async def test_one_failed_air_quality_request_after_an_answer_from_the_cache(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    live: LiveServer,
    entry: MockConfigEntry,
) -> None:
    """The oldest answer SkyLuma gives, then a failure: two hours are over."""
    live.cached_for = timedelta(minutes=30)
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    await setup_integration(hass, entry)
    live.fail("environment")
    await live_steps(hass, recorded_time, 2)
    live.answer("environment")

    # The answer was fetched half an hour before it came, so it is two hours
    # old a moment before the request that follows the failure.
    await advance(hass, recorded_time, timedelta(minutes=29, seconds=58))
    pm25 = outdoor(entry).pm25
    assert (pm25.status, pm25.reason) == (Status.STALE, Reason.TOO_OLD)
    assert await recommendation(hass) == "insufficient_data"

    await advance(hass, recorded_time, timedelta(seconds=4))
    assert live.requests == (3, 4)
    assert outdoor(entry).pm25.status is Status.FRESH
    assert await recommendation(hass) == "ventilate"
