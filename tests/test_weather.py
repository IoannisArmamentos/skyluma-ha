"""Tests for the weather entity and its forecasts."""

from collections.abc import AsyncGenerator
from copy import deepcopy
from datetime import UTC, datetime, timedelta
import itertools
from typing import Any
from zoneinfo import ZoneInfo

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.weather.const import DATA_COMPONENT
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import (
    ATTR_ENTITY_ID,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_URL,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.event import async_track_state_report_event
from homeassistant.util.unit_system import US_CUSTOMARY_SYSTEM
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker
from pytest_homeassistant.typing import WebSocketGenerator

from custom_components.skyluma.const import DOMAIN

from .conftest import (
    RECORDED_AT,
    URL,
    advance,
    load_fixture,
    setup_integration,
)
from .inventory import ENABLED_BY_DEFAULT
from .weather_data import HOUR, environment_answer, stamp, weather_answer

WEATHER = "weather.skyluma_home"
START = datetime(2026, 12, 26, 12, tzinfo=UTC)
NOW = START + timedelta(minutes=18, seconds=41)
MINUTE = timedelta(minutes=1)

pytestmark = pytest.mark.usefixtures("recorded_time")

assert NOW == RECORDED_AT


class Server:
    """A SkyLuma server whose two answers can be replaced at any time."""

    def __init__(self, mock: AiohttpClientMocker, url: str = URL) -> None:
        """Start with full answers: 48 hours and 7 days from 12:00."""
        self._mock = mock
        self._url = url
        self.weather: dict[str, Any] | None = weather_answer(START)
        self.environment: dict[str, Any] | None = environment_answer(START)
        self.environment["fetchedAt"] = stamp(NOW)
        self.serve()

    def serve(self) -> None:
        """Answer with what `weather` and `environment` hold; None fails."""
        self._mock.clear_requests()
        for path, answer in (
            ("weather", self.weather),
            ("environment", self.environment),
        ):
            url = f"{self._url}/api/{path}"
            if answer is None:
                self._mock.get(url, status=503)
            else:
                self._mock.get(url, json=deepcopy(answer))

    @property
    def requests(self) -> int:
        """Return how many requests were made since the answers were set."""
        return len(self._mock.mock_calls)


@pytest.fixture
def server(aioclient_mock: AiohttpClientMocker) -> Server:
    """Return a server with full answers."""
    return Server(aioclient_mock)


def state(hass: HomeAssistant, entity_id: str = WEATHER) -> State:
    found = hass.states.get(entity_id)
    assert found is not None
    return found


async def forecasts(
    hass: HomeAssistant, kind: str, entity_id: str = WEATHER
) -> list[dict[str, Any]]:
    """Return a forecast the way an automation gets it."""
    response = await hass.services.async_call(
        "weather",
        "get_forecasts",
        {ATTR_ENTITY_ID: entity_id, "type": kind},
        blocking=True,
        return_response=True,
    )
    assert response is not None
    found: Any = response[entity_id]
    forecast: list[dict[str, Any]] = found["forecast"]
    return forecast


async def refresh(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Let the next regular weather request happen."""
    await advance(hass, freezer, timedelta(minutes=30, seconds=2))


async def ten_minutes(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> None:
    """Let ten minutes pass, with the requests that fall into them."""
    await advance(hass, freezer, timedelta(minutes=10, seconds=2))


# --- The entity ---------------------------------------------------------------


async def test_weather_from_the_recorded_answers(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    device_registry: dr.DeviceRegistry,
    mock_skyluma: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)

    found = state(hass)
    assert found.state == "rainy"
    assert dict(found.attributes) == {
        "temperature": 11.3,
        "apparent_temperature": 9.2,
        # Forecast for the start of the present hour: the current
        # conditions have neither dew point nor visibility.
        "dew_point": 7.7,
        "temperature_unit": "°C",
        "humidity": 80,
        "uv_index": 0.35,
        "pressure": 1016.3,
        "pressure_unit": "hPa",
        "wind_bearing": 14.0,
        "wind_gust_speed": 28.08,
        "wind_speed": 10.73,
        "wind_speed_unit": "km/h",
        # 2740 m.
        "visibility": 2.74,
        "visibility_unit": "km",
        "precipitation_unit": "mm",
        "attribution": (
            "Weather data by Open-Meteo.com (CC BY 4.0), adapted by SkyLuma. "
            "UV index from CAMS by Open-Meteo.com (CC BY 4.0), adapted by SkyLuma."
        ),
        "friendly_name": "SkyLuma Home",
        # Hourly and daily forecasts, no twice-daily one.
        "supported_features": 3,
    }

    entry = entity_registry.async_get(WEATHER)
    assert entry is not None
    assert entry.unique_id == f"{mock_config_entry.entry_id}_weather"
    assert entry.translation_key == "weather"
    assert entry.disabled_by is None
    assert entry.entity_category is None
    device = device_registry.async_get(entry.device_id or "")
    assert device is not None
    assert device.identifiers == {(DOMAIN, mock_config_entry.entry_id)}
    assert (
        len(er.async_entries_for_device(entity_registry, device.id))
        == ENABLED_BY_DEFAULT
    )


async def test_the_state_holds_no_forecast_and_no_value_skyluma_lacks(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)

    attributes = state(hass).attributes
    assert "forecast" not in attributes
    # Cloud cover is not in SkyLuma's answer, and its ozone is a
    # concentration at the ground, not the column the entity means.
    assert "cloud_coverage" not in attributes
    assert "ozone" not in attributes
    assert all(not isinstance(value, (list, dict)) for value in attributes.values())


async def test_the_weather_agrees_with_the_sensors(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)

    attributes = state(hass).attributes
    assert attributes["temperature"] == float(
        state(hass, "sensor.skyluma_home_outdoor_temperature").state
    )
    assert attributes["humidity"] == float(
        state(hass, "sensor.skyluma_home_outdoor_humidity").state
    )
    assert attributes["pressure"] == float(
        state(hass, "sensor.skyluma_home_outdoor_pressure").state
    )


async def test_imperial_units_are_home_assistants_doing(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    hass.config.units = US_CUSTOMARY_SYSTEM
    assert server.weather is not None
    server.weather["hourly"][0].update(precipitationAmount=25.4)
    server.weather["daily"][0].update(precipitationSum=50.8)
    server.serve()
    await setup_integration(hass, mock_config_entry)

    attributes = state(hass).attributes
    assert {
        key: attributes[key]
        for key in (
            "temperature",
            "apparent_temperature",
            "dew_point",
            "temperature_unit",
            "pressure",
            "pressure_unit",
            "wind_speed",
            "wind_gust_speed",
            "wind_speed_unit",
            "visibility",
            "visibility_unit",
            "precipitation_unit",
        )
    } == {
        # 10.5 °C, 9.0 °C and 4.8 °C.
        "temperature": 51,
        "apparent_temperature": 48,
        "dew_point": 41,
        "temperature_unit": "°F",
        # 1015.5 hPa.
        "pressure": 29.99,
        "pressure_unit": "inHg",
        # 3.2 m/s and 6.5 m/s.
        "wind_speed": 7.16,
        "wind_gust_speed": 14.54,
        "wind_speed_unit": "mph",
        # 20 km.
        "visibility": 12.43,
        "visibility_unit": "mi",
        "precipitation_unit": "in",
    }
    # Humidity, bearing and UV index have no other unit.
    assert (attributes["humidity"], attributes["wind_bearing"]) == (71, 190.0)

    hour = (await forecasts(hass, "hourly"))[0]
    assert (hour["temperature"], hour["precipitation"], hour["wind_speed"]) == (
        50.0,
        1.0,
        6.71,
    )
    day = (await forecasts(hass, "daily"))[0]
    # Home Assistant shows whole degrees Fahrenheit: 12 °C is 53.6 °F.
    assert (day["temperature"], day["templow"], day["precipitation"]) == (
        54,
        41,
        2.0,
    )


async def test_the_unit_system_changing_is_shown_at_once(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)
    assert state(hass).attributes["temperature_unit"] == "°C"

    await hass.config.async_update(unit_system="us_customary")
    await hass.async_block_till_done()

    assert state(hass).attributes["temperature_unit"] == "°F"
    assert state(hass).attributes["temperature"] == 51
    assert server.requests == 2


@pytest.mark.parametrize(
    ("provider", "icon", "expected", "source"),
    [
        ("openmeteo", "3", "cloudy", "Weather data by Open-Meteo.com (CC BY 4.0)"),
        ("openweather", "04d", "cloudy", "Weather data by OpenWeather, provided"),
        # A server with a provider this version does not know: its values
        # are shown, its codes are not guessed at.
        ("metno", "cloudy", STATE_UNKNOWN, "Weather data provided through SkyLuma."),
    ],
)
async def test_attribution_names_the_provider_the_server_uses(
    hass: HomeAssistant,
    server: Server,
    mock_config_entry: MockConfigEntry,
    provider: str,
    icon: str,
    expected: str,
    source: str,
) -> None:
    assert server.weather is not None
    server.weather["provider"] = provider
    server.weather["current"]["icon"] = icon
    server.environment = None
    server.serve()
    await setup_integration(hass, mock_config_entry)

    found = state(hass)
    assert found.state == expected
    assert found.attributes["temperature"] == 10.5
    assert found.attributes["attribution"].startswith(source)
    # No UV index is shown, so CAMS is not credited for one.
    assert "uv_index" not in found.attributes
    assert "CAMS" not in found.attributes["attribution"]


@pytest.mark.parametrize("icon", [None, "4", "abc", 61, ["61"]])
async def test_a_code_that_is_not_known_is_no_condition(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry, icon: Any
) -> None:
    assert server.weather is not None
    server.weather["current"]["icon"] = icon
    server.serve()
    await setup_integration(hass, mock_config_entry)

    found = state(hass)
    assert found.state == STATE_UNKNOWN
    assert found.attributes["temperature"] == 10.5


async def test_weather_of_an_openweather_backed_server(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    freezer.move_to(datetime(2026, 11, 1, 9, 0, tzinfo=UTC))
    server.weather = load_fixture("weather_openweather.json")
    server.environment = None
    server.serve()
    await setup_integration(hass, mock_config_entry)

    found = state(hass)
    assert found.state == "rainy"
    assert (found.attributes["temperature"], found.attributes["wind_bearing"]) == (
        18.5,
        270.0,
    )
    hourly = await forecasts(hass, "hourly")
    assert [hour.get("condition") for hour in hourly] == [
        "rainy",
        "snowy",
        None,
        None,
        None,
    ]
    assert [hour["datetime"] for hour in hourly][:2] == [
        "2026-11-01T08:30:00+00:00",
        "2026-11-01T09:30:00+00:00",
    ]
    # What OpenWeather leaves out is left out here, not filled in.
    assert "precipitation" not in hourly[4]
    assert "wind_speed" not in hourly[2]
    (day,) = await forecasts(hass, "daily")
    assert day == {
        "datetime": "2026-11-01T20:00:00+00:00",
        "condition": "rainy",
        "temperature": 22.0,
        "templow": 13.0,
    }


# --- Day and night, and other time zones ------------------------------------------


@pytest.mark.parametrize("home_zone", ["UTC", "Pacific/Auckland", "America/Anchorage"])
async def test_night_falls_at_the_location_not_at_home(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
    home_zone: str,
) -> None:
    """Sunset in Athens is at 15:00 UTC, wherever Home Assistant runs."""
    await hass.config.async_set_time_zone(home_zone)
    assert server.weather is not None
    server.weather["current"]["icon"] = "0"
    for hour in server.weather["hourly"]:
        hour["icon"] = "0"
    server.serve()
    await setup_integration(hass, mock_config_entry)
    assert state(hass).state == "sunny"
    written: list[str] = []
    hass.bus.async_listen(
        "state_changed",
        lambda event: (
            written.append(event.data["new_state"].state)
            if event.data["entity_id"] == WEATHER
            else None
        ),
    )

    # To 14:59:59: still day.
    await advance(hass, recorded_time, START + 3 * HOUR - NOW - timedelta(seconds=1))
    assert state(hass).state == "sunny"
    # Just past 15:00, without any request having brought it about.
    recorded_time.tick(timedelta(seconds=2))
    requests = server.requests
    async_fire_time_changed(hass)
    await hass.async_block_till_done()

    assert state(hass).state == "clear-night"
    assert server.requests == requests
    assert written[-1] == "clear-night"
    hourly = await forecasts(hass, "hourly")
    assert [hour["condition"] for hour in hourly[:15]] == ["clear-night"] * 14 + [
        "sunny"
    ]


@pytest.mark.parametrize(
    ("zone", "first_day", "first_noon"),
    [
        # Ahead of the installation, behind it, and by a quarter of an hour.
        ("Pacific/Kiritimati", "2026-12-27", "2026-12-26T22:00:00+00:00"),
        ("Pacific/Honolulu", "2026-12-26", "2026-12-26T22:00:00+00:00"),
        ("Asia/Kathmandu", "2026-12-26", "2026-12-26T06:15:00+00:00"),
        ("Australia/Sydney", "2026-12-26", "2026-12-26T01:00:00+00:00"),
    ],
)
@pytest.mark.parametrize("home_zone", ["Europe/Athens", "America/Los_Angeles"])
async def test_daily_forecast_keeps_the_dates_of_the_location(
    hass: HomeAssistant,
    server: Server,
    mock_config_entry: MockConfigEntry,
    zone: str,
    first_day: str,
    first_noon: str,
    home_zone: str,
) -> None:
    await hass.config.async_set_time_zone(home_zone)
    server.weather = weather_answer(START, zone=zone)
    server.serve()
    await setup_integration(hass, mock_config_entry)

    daily = await forecasts(hass, "daily")

    assert daily[0]["datetime"] == first_noon
    assert len(daily) == 7
    local = [
        datetime.fromisoformat(day["datetime"]).astimezone(ZoneInfo(zone))
        for day in daily
    ]
    assert local[0].date().isoformat() == first_day
    assert [(moment.hour, moment.minute) for moment in local] == [(12, 0)] * 7
    assert [(b.date() - a.date()).days for a, b in itertools.pairwise(local)] == [1] * 6


@pytest.mark.parametrize(
    ("name", "offset", "days"),
    [
        ("Mars/Olympus_Mons", 7200, 7),
        ("../../etc/passwd", 7200, 7),
        ("x" * 300, 7200, 7),
        (None, 7200, 7),
        (12, 7200, 7),
        # Nothing says where the days begin: there is no daily forecast.
        ("Mars/Olympus_Mons", None, 0),
        (None, "7200", 0),
    ],
)
async def test_a_time_zone_that_is_missing_or_not_known(
    hass: HomeAssistant,
    server: Server,
    mock_config_entry: MockConfigEntry,
    name: Any,
    offset: Any,
    days: int,
) -> None:
    assert server.weather is not None
    server.weather.update(timezone=name, utcOffsetSeconds=offset)
    server.serve()
    await setup_integration(hass, mock_config_entry)

    assert state(hass).state == "cloudy"
    daily = await forecasts(hass, "daily")
    assert len(daily) == days
    assert len(await forecasts(hass, "hourly")) == 48
    if days:
        # The offset of the answer stands in: noon at UTC+2.
        assert daily[0]["datetime"] == "2026-12-26T10:00:00+00:00"


# --- Forecasts ---------------------------------------------------------------------


async def test_hourly_forecast(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    assert server.weather is not None
    server.weather["hourly"][1].update(
        icon="65", precipitationAmount=7.5, precipitationProbability=88, windGusts=19.0
    )
    server.serve()
    await setup_integration(hass, mock_config_entry)
    requests = server.requests

    hourly = await forecasts(hass, "hourly")

    assert len(hourly) == 48
    assert hourly[0] == {
        "datetime": "2026-12-26T12:00:00+00:00",
        "condition": "cloudy",
        "temperature": 10.0,
        "apparent_temperature": 8.5,
        "dew_point": 4.8,
        "humidity": 70.0,
        "pressure": 1015.0,
        "precipitation": 0.0,
        "precipitation_probability": 0,
        "wind_speed": 10.8,
        "wind_gust_speed": 21.6,
        "wind_bearing": 180.0,
        "uv_index": 1.0,
    }
    # The wet hour is the one from 13:00, and only that one.
    assert [
        (hour["datetime"][11:16], hour["condition"], hour["precipitation"])
        for hour in hourly[:3]
    ] == [("12:00", "cloudy", 0.0), ("13:00", "pouring", 7.5), ("14:00", "cloudy", 0.0)]
    assert hourly[1]["precipitation_probability"] == 88
    assert hourly[1]["wind_gust_speed"] == 68.4
    assert hourly[-1]["datetime"] == "2026-12-28T11:00:00+00:00"
    # Asking for a forecast asks SkyLuma for nothing.
    assert server.requests == requests


async def test_daily_forecast(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, mock_config_entry)
    requests = server.requests

    daily = await forecasts(hass, "daily")

    assert len(daily) == 7
    assert daily[0] == {
        # Noon in Athens on the 26th.
        "datetime": "2026-12-26T10:00:00+00:00",
        "condition": "cloudy",
        "temperature": 12.0,
        "templow": 5.0,
        "precipitation": 0.0,
        "precipitation_probability": 10,
        "wind_speed": 18.0,
        "wind_gust_speed": 39.6,
        "uv_index": 3.0,
    }
    # The air-quality forecast has five days of UV index.
    assert ["uv_index" in day for day in daily] == [True] * 5 + [False] * 2
    assert server.requests == requests


async def test_a_forecast_read_leaves_out_what_has_passed(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Cut to the moment of asking, even if nothing has woken up since."""
    await setup_integration(hass, mock_config_entry)

    recorded_time.move_to(START + HOUR - timedelta(seconds=1))
    assert (await forecasts(hass, "hourly"))[0]["datetime"][11:16] == "12:00"
    recorded_time.move_to(START + HOUR)
    hourly = await forecasts(hass, "hourly")
    assert hourly[0]["datetime"][11:16] == "13:00"
    assert len(hourly) == 47

    # 21:59:59 UTC is the last second of the 26th in Athens.
    recorded_time.move_to(START + 10 * HOUR - timedelta(seconds=1))
    assert server.weather is not None
    daily = await forecasts(hass, "daily")
    # The answer is older than six hours by now: nothing of it is shown.
    assert daily == []
    assert await forecasts(hass, "hourly") == []
    assert server.requests == 2


async def test_today_stays_in_the_daily_forecast_until_midnight_there(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)

    # Kept current by the regular requests until 21:58 UTC, 23:58 in Athens.
    for _ in range(57):
        await ten_minutes(hass, recorded_time)
    assert dt(recorded_time) < START + 10 * HOUR
    assert (await forecasts(hass, "daily"))[0]["datetime"][:10] == "2026-12-26"

    recorded_time.move_to(START + 10 * HOUR)
    daily = await forecasts(hass, "daily")
    assert daily[0]["datetime"][:10] == "2026-12-27"
    assert len(daily) == 6


def dt(freezer: FrozenDateTimeFactory) -> datetime:
    """Return the frozen time."""
    moment: datetime = freezer().replace(tzinfo=UTC)
    return moment


async def test_no_forecast_without_weather(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    server.weather = None
    server.serve()
    await setup_integration(hass, mock_config_entry)

    assert state(hass).state == STATE_UNAVAILABLE
    # Home Assistant does not ask an unavailable entity for anything.
    with pytest.raises(HomeAssistantError, match="did not match any entities"):
        await forecasts(hass, "hourly")
    # The air quality is there all the same.
    assert state(hass, "sensor.skyluma_home_outdoor_pm2_5").state == "5.0"


# --- Subscriptions --------------------------------------------------------------------


class Subscriber:
    """Follows forecasts the way the frontend's subscription does."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Follow nothing yet."""
        self._hass = hass
        self._stop: dict[int, Any] = {}
        self.received: dict[int, list[Any]] = {}

    async def subscribe(self, kind: Any, entity_id: str = WEATHER) -> int:
        """Subscribe and return the subscription's number.

        Like the `weather/subscribe_forecast` command, this has the entity
        push its forecast at once, to everyone following that kind.
        """
        entity = self._hass.data[DATA_COMPONENT].get_entity(entity_id)
        assert entity is not None
        number = len(self.received) + 1
        self.received[number] = []
        self._stop[number] = entity.async_subscribe_forecast(
            kind, self.received[number].append
        )
        await entity.async_update_listeners({kind})
        return number

    def unsubscribe(self, subscription: int) -> None:
        """Stop following a forecast."""
        self._stop.pop(subscription)()

    def stop(self) -> None:
        """Stop following everything."""
        for subscription in list(self._stop):
            self.unsubscribe(subscription)


@pytest.fixture
async def subscriber(hass: HomeAssistant) -> AsyncGenerator[Subscriber]:
    """Return something that follows forecasts."""
    following = Subscriber(hass)
    yield following
    following.stop()


async def test_forecast_subscription_over_the_websocket(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    hass_ws_client: WebSocketGenerator,
    mock_config_entry: MockConfigEntry,
) -> None:
    """The command the weather cards use."""
    await setup_integration(hass, mock_config_entry)
    client = await hass_ws_client(hass)

    async def subscribe(number: int, kind: str) -> list[dict[str, Any]]:
        await client.send_json(
            {
                "id": number,
                "type": "weather/subscribe_forecast",
                "entity_id": WEATHER,
                "forecast_type": kind,
            }
        )
        result = await client.receive_json()
        assert result["success"], result
        return await pushed(number, kind)

    async def pushed(number: int, kind: str) -> list[dict[str, Any]]:
        message = await client.receive_json()
        assert (message["id"], message["type"]) == (number, "event")
        assert message["event"]["type"] == kind
        forecast: list[dict[str, Any]] = message["event"]["forecast"]
        return forecast

    hourly = await subscribe(1, "hourly")
    daily = await subscribe(2, "daily")
    assert hourly == await forecasts(hass, "hourly")
    assert daily == await forecasts(hass, "daily")
    assert (len(hourly), len(daily)) == (48, 7)

    assert server.weather is not None
    server.weather["hourly"][5]["temperature"] = -2.0
    server.serve()
    await refresh(hass, recorded_time)

    # Only the forecast that changed is pushed again: the next message is
    # the answer to the next command, not a daily forecast.
    assert (await pushed(1, "hourly"))[5]["temperature"] == -2.0
    # A twice-daily forecast is not offered.
    await client.send_json(
        {
            "id": 3,
            "type": "weather/subscribe_forecast",
            "entity_id": WEATHER,
            "forecast_type": "twice_daily",
        }
    )
    refused = await client.receive_json()
    assert refused["error"]["code"] == "forecast_not_supported"


async def test_subscribers_get_the_forecasts_and_every_change(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    subscriber: Subscriber,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    hourly = await subscriber.subscribe("hourly")
    daily = await subscriber.subscribe("daily")
    assert len(subscriber.received[hourly][0]) == 48
    assert len(subscriber.received[daily][0]) == 7
    assert subscriber.received[hourly][0] == await forecasts(hass, "hourly")
    assert subscriber.received[daily][0] == await forecasts(hass, "daily")

    # Only tomorrow changes: the present and every sensor stay as they are.
    before = {s.entity_id: s for s in hass.states.async_all()}
    assert server.weather is not None
    server.weather["daily"][1].update(maxTemperature=21.0, icon="95")
    server.serve()
    await refresh(hass, recorded_time)

    assert subscriber.received[daily][1][1]["temperature"] == 21.0
    assert subscriber.received[daily][1][1]["condition"] == "lightning"
    assert subscriber.received[daily][1][0] == subscriber.received[daily][0][0]
    # The hours are as they were, so they are not sent again.
    assert len(subscriber.received[hourly]) == 1
    changed = {
        s.entity_id
        for s in hass.states.async_all()
        if s.last_changed != before[s.entity_id].last_changed
    }
    assert changed == {"sensor.skyluma_home_weather_last_update"}


async def test_subscribers_hear_when_only_the_uv_index_changes(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    subscriber: Subscriber,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    hourly = await subscriber.subscribe("hourly")
    assert server.environment is not None
    for hour in server.environment["hourly"]:
        hour["uvIndex"] = 6.5
    server.environment["current"]["uvIndex"] = 6.5
    server.serve()

    # 13:00 comes first, and with it the next forecast hour.
    await refresh(hass, recorded_time)
    await advance(hass, recorded_time, timedelta(minutes=12))
    assert len(subscriber.received[hourly]) == 2

    # Air quality is asked for every hour; the weather answers the same.
    await advance(hass, recorded_time, timedelta(minutes=18, seconds=2))

    assert subscriber.received[hourly][-1][0]["uv_index"] == 6.5
    assert state(hass).attributes["uv_index"] == 6.5
    assert len(subscriber.received[hourly]) == 3


async def test_subscribers_hear_when_an_hour_has_passed(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    subscriber: Subscriber,
    mock_config_entry: MockConfigEntry,
) -> None:
    """Without any answer: SkyLuma is down, the clock alone moves on."""
    await setup_integration(hass, mock_config_entry)
    hourly = await subscriber.subscribe("hourly")
    server.weather = server.environment = None
    server.serve()

    await advance(hass, recorded_time, START + HOUR - NOW + timedelta(seconds=2))

    pushed = subscriber.received[hourly][-1]
    assert pushed[0]["datetime"] == "2026-12-26T13:00:00+00:00"
    assert len(pushed) == 47
    assert len(subscriber.received[hourly]) == 2


async def test_subscribers_hear_when_night_falls(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    subscriber: Subscriber,
    mock_config_entry: MockConfigEntry,
) -> None:
    assert server.weather is not None
    zone = ZoneInfo("Europe/Athens")
    # The sun sets at 14:30 UTC, in the middle of an hour.
    sunset = stamp(datetime(2026, 12, 26, 16, 30, tzinfo=zone))
    server.weather["daylight"][0]["sunset"] = sunset
    server.weather["current"].update(icon="1", sunset=sunset)
    # No UV index, which would leave the days after two hours.
    server.environment = None
    server.serve()
    await setup_integration(hass, mock_config_entry)
    daily = await subscriber.subscribe("daily")
    assert state(hass).state == "sunny"

    for _ in range(13):
        await ten_minutes(hass, recorded_time)
    # 14:29:07: the hour from 14:00 has been pushed, the sun is still up.
    assert state(hass).state == "sunny"
    await advance(hass, recorded_time, timedelta(seconds=55))

    assert state(hass).state == "clear-night"
    # The day's own forecast is not affected by the hour of the day.
    assert len(subscriber.received[daily]) == 1


async def test_subscribers_hear_when_a_cached_answer_gets_too_old_and_recovers(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    subscriber: Subscriber,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    hourly = await subscriber.subscribe("hourly")
    daily = await subscriber.subscribe("daily")
    weather, environment = server.weather, server.environment
    server.weather = server.environment = None
    server.serve()

    # Two hours on, the UV index is gone with the air quality it came with.
    await advance(hass, recorded_time, 2 * HOUR + timedelta(seconds=2))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert "uv_index" not in state(hass).attributes
    # One hour in, the forecast hour has taken over from the current block.
    assert state(hass).attributes["temperature"] == 10.0
    assert state(hass).state == "cloudy"

    # Six hours on, the weather is too old to be shown at all.
    await advance(hass, recorded_time, 4 * HOUR)
    assert state(hass).state == STATE_UNAVAILABLE
    assert subscriber.received[hourly][-1] is None
    assert subscriber.received[daily][-1] is None
    # Each was sent three times: at first, without UV index, and gone.
    assert "uv_index" not in subscriber.received[hourly][1][0]
    assert "uv_index" not in subscriber.received[daily][1][0]
    assert len(subscriber.received[hourly]) == len(subscriber.received[daily]) == 3

    # SkyLuma answers again.
    server.weather = weather_answer(START + 6 * HOUR)
    assert weather is not None
    assert environment is not None
    server.environment = environment_answer(START + 6 * HOUR)
    server.environment["fetchedAt"] = stamp(dt(recorded_time))
    server.serve()
    # After a failure both are asked again within half an hour.
    await refresh(hass, recorded_time)

    assert state(hass).state == "cloudy"
    assert state(hass).attributes["uv_index"] == 1.0
    assert len(subscriber.received[hourly][-1]) == 48
    assert subscriber.received[hourly][-1][0]["datetime"] == "2026-12-26T18:00:00+00:00"
    assert subscriber.received[hourly][-1][0]["uv_index"] == 1.0
    assert len(subscriber.received[daily][-1]) == 7


async def test_nothing_is_pushed_when_nothing_changed(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    subscriber: Subscriber,
    mock_config_entry: MockConfigEntry,
) -> None:
    """The same answer again, and a sensor that keeps reporting."""
    await setup_integration(hass, mock_config_entry)
    hourly = await subscriber.subscribe("hourly")
    written: list[str] = []
    stop = async_track_state_report_event(
        hass, [WEATHER], lambda event: written.append(event.data["entity_id"])
    )

    await refresh(hass, recorded_time)

    stop()
    assert server.requests == 2 + 1
    assert written == []
    assert len(subscriber.received[hourly]) == 1


async def test_two_subscribers_one_leaves(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    subscriber: Subscriber,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    first = await subscriber.subscribe("hourly")
    second = await subscriber.subscribe("hourly")
    subscriber.unsubscribe(first)
    assert server.weather is not None
    server.weather["hourly"][3]["temperature"] = 3.0
    server.serve()

    await refresh(hass, recorded_time)

    # The first heard of the second one arriving, and nothing after it left.
    assert len(subscriber.received[first]) == 2
    assert subscriber.received[second][1][3]["temperature"] == 3.0
    assert len(subscriber.received[second]) == 2
    # Following a forecast never asks for one.
    assert server.requests == 1


async def test_reload_and_removal_leave_nothing_behind(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    subscriber: Subscriber,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    context = mock_config_entry.runtime_data.context
    await subscriber.subscribe("hourly")
    assert len(context._weather_listeners) == 1

    await hass.config_entries.async_reload(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    # The old context is followed by nothing and plans nothing.
    assert context._weather_listeners == []
    assert context._listeners == []
    assert context._cancel_timer is None
    reloaded = mock_config_entry.runtime_data.context
    assert reloaded is not context
    assert len(reloaded._weather_listeners) == 1
    assert state(hass).state == "cloudy"
    # A card subscribes anew after a reload, and gets forecasts again.
    again = await subscriber.subscribe("daily")
    assert len(subscriber.received[again][0]) == 7

    await hass.config_entries.async_remove(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get(WEATHER) is None
    assert reloaded._weather_listeners == []
    assert reloaded._cancel_timer is None
    assert mock_config_entry.state is ConfigEntryState.NOT_LOADED
    requests = server.requests
    await advance(hass, recorded_time, 2 * HOUR)
    assert server.requests == requests


async def test_two_locations_have_their_own_weather(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    subscriber: Subscriber,
) -> None:
    servers = {
        "home": Server(aioclient_mock, "https://one.test"),
        "cabin": Server(aioclient_mock, "https://two.test"),
    }
    cabin = servers["cabin"]
    cabin.weather = weather_answer(START, zone="America/Anchorage")
    assert cabin.weather is not None
    cabin.weather["current"].update(temperature=-20.0, icon="73")

    def serve() -> None:
        aioclient_mock.clear_requests()
        for url, server in (
            ("https://one.test", servers["home"]),
            ("https://two.test", cabin),
        ):
            assert server.weather is not None
            aioclient_mock.get(f"{url}/api/weather", json=deepcopy(server.weather))
            aioclient_mock.get(
                f"{url}/api/environment", json=deepcopy(server.environment)
            )

    serve()
    for title, url in (("Home", "https://one.test"), ("Cabin", "https://two.test")):
        entry = MockConfigEntry(
            domain=DOMAIN,
            title=title,
            data={CONF_URL: url, CONF_LATITUDE: 37.98, CONF_LONGITUDE: 23.73},
        )
        await setup_integration(hass, entry)

    assert state(hass).state == "cloudy"
    assert state(hass, "weather.skyluma_cabin").state == "snowy"
    assert state(hass, "weather.skyluma_cabin").attributes["temperature"] == -20.0
    home = await subscriber.subscribe("daily")
    away = await subscriber.subscribe("daily", "weather.skyluma_cabin")
    # 12:18 UTC is 03:18 in Anchorage: the same date, another noon.
    assert subscriber.received[home][0][0]["datetime"] == "2026-12-26T10:00:00+00:00"
    assert subscriber.received[away][0][0]["datetime"] == "2026-12-26T21:00:00+00:00"

    # One changes; the other hears nothing of it.
    cabin.weather["daily"][2]["maxTemperature"] = -31.0
    serve()
    await refresh(hass, recorded_time)

    assert subscriber.received[away][1][2]["temperature"] == -31.0
    assert len(subscriber.received[home]) == 1


# --- One endpoint failing -------------------------------------------------------------


async def test_weather_stays_when_air_quality_fails(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    server.environment = None
    server.serve()
    await setup_integration(hass, mock_config_entry)

    assert state(hass).state == "cloudy"
    assert "uv_index" not in state(hass).attributes
    assert len(await forecasts(hass, "hourly")) == 48
    assert all("uv_index" not in hour for hour in await forecasts(hass, "hourly"))
    assert len(await forecasts(hass, "daily")) == 7
    assert state(hass, "binary_sensor.skyluma_home_weather_connection").state == "on"
    assert state(hass, "sensor.skyluma_home_outdoor_pm2_5").state == STATE_UNAVAILABLE

    # And it goes on being renewed.
    assert server.weather is not None
    server.weather["current"]["temperature"] = 4.0
    server.serve()
    await refresh(hass, recorded_time)
    assert state(hass).attributes["temperature"] == 4.0


async def test_air_quality_stays_when_weather_fails(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    await setup_integration(hass, mock_config_entry)
    server.weather = None
    server.serve()

    # Sixty-one minutes of failing weather requests, air quality renewed once.
    for _ in range(2):
        await refresh(hass, recorded_time)
    await advance(hass, recorded_time, MINUTE)

    pm25 = state(hass, "sensor.skyluma_home_outdoor_pm2_5")
    assert pm25.state == "5.0"
    assert (
        state(hass, "binary_sensor.skyluma_home_air_quality_connection").state == "on"
    )
    assert state(hass, "binary_sensor.skyluma_home_weather_connection").state == "off"
    # The weather is shown from the answer of 12:18 for as long as it may be:
    # an hour on, its forecast hour has taken over from the current block.
    found = state(hass)
    assert found.state == "cloudy"
    assert found.attributes["temperature"] == 10.0
    # The UV index is that of the hour from 13:00, from the renewed answer.
    assert found.attributes["uv_index"] == 1.1
    # The hour from 12:00 is over.
    assert len(await forecasts(hass, "hourly")) == 47


async def test_weather_recovers(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    weather = server.weather
    server.weather = None
    server.serve()
    await setup_integration(hass, mock_config_entry)
    assert state(hass).state == STATE_UNAVAILABLE

    server.weather = weather
    server.serve()
    await refresh(hass, recorded_time)

    assert state(hass).state == "cloudy"
    assert len(await forecasts(hass, "daily")) == 7


async def test_partial_weather_shows_what_there_is(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    """A minimal answer: one hour with a temperature and nothing else."""
    server.weather = {
        "provider": "openmeteo",
        "current": None,
        "hourly": [{"time": stamp(START), "temperature": 7.0}],
    }
    server.environment = None
    server.serve()
    await setup_integration(hass, mock_config_entry)

    found = state(hass)
    assert found.state == STATE_UNKNOWN
    assert {
        key: value
        for key, value in found.attributes.items()
        if not key.endswith("_unit")
        and key not in ("friendly_name", "supported_features", "attribution")
    } == {"temperature": 7.0}
    assert await forecasts(hass, "hourly") == [
        {"datetime": "2026-12-26T12:00:00+00:00", "temperature": 7.0}
    ]
    assert await forecasts(hass, "daily") == []
    # What the rules need of the weather is there: nothing is wrong with it.
    assert state(hass, "sensor.skyluma_home_outdoor_temperature").state == "7.0"
