"""Tests for indoor sensors that report rarely, late or not at all.

Hours pass here, so the forecast moves with the clock. What reaches the phone is
asked of the real blueprint, see `test_blueprint.py`.
"""

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import (
    CONF_INDOOR_HUMIDITY,
    CONF_INDOOR_HUMIDITY_THRESHOLD,
    CONF_INDOOR_TEMPERATURE,
    DOMAIN,
)

from .conftest import advance, reported_earlier
from .test_blueprint import (  # noqa: F401
    HOME,
    HUMIDITY,
    TEMPERATURE,
    Pushed,
    add_phone,
    announcements,
    automate,
    blueprints,
    button,
    pushed,
    report_climate,
    report_room,
    silence,
    start_hot,
    tap,
)
from .test_feedback import (
    FEEDBACK,
    INDOOR,
    MINIMUM,
    PM25_ATTRIBUTES,
    RATINGS,
    RESET,
    press,
    rate_new_recommendations,
    set_indoor,
    start,
    state,
)
from .test_polling import LiveServer, warm

pytestmark = pytest.mark.usefixtures("recorded_time")


@pytest.fixture
def phone(
    pushed: Pushed,  # noqa: F811
    aioclient_mock: AiohttpClientMocker,
    environment_response: dict[str, Any],
    weather_response: dict[str, Any],
) -> Pushed:
    """Return what is sent to the phone, with forecasts that follow the clock."""
    aioclient_mock.clear_requests()
    weather_response["hourly"] = [
        dict(weather_response["hourly"][number % 3]) for number in range(12)
    ]
    warm(weather_response)
    LiveServer(aioclient_mock, environment_response, weather_response)
    return pushed


async def follow(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    phone: Pushed,
    reports: list[tuple[int, str]],
) -> list[str]:
    """Let the sensor report at these minutes, and rate every notification.

    Returns the states of the recommendation, each minute's in turn.
    """
    await start(hass, indoor="10")
    await automate(hass, {**HOME, "phone": await add_phone(hass)})
    seen: list[str] = []
    now = 0
    for at, value in reports:
        while now < at:
            await advance(hass, freezer, timedelta(minutes=1))
            now += 1
            seen.append(state(hass).state)
        hass.states.async_set(INDOOR, value, PM25_ATTRIBUTES)
        await hass.async_block_till_done()
        if announcements(phone):
            await tap(hass, button(announcements(phone)[-1]))
    return seen


HIGH, CLEAN, GONE = "40", "8", "unavailable"


@pytest.mark.parametrize(
    ("reports", "episodes"),
    [
        pytest.param([(at, HIGH) for at in range(0, 301, 60)], 1, id="hourly"),
        pytest.param([(at, HIGH) for at in range(0, 361, 90)], 1, id="90 minutes"),
        pytest.param([(0, HIGH), (60, HIGH), (181, HIGH)], 1, id="one missed"),
        # Two hours the reading counts, one hour the recommendation waits.
        pytest.param([(0, HIGH), (175, HIGH)], 1, id="late"),
        pytest.param([(0, HIGH), (185, HIGH)], 2, id="too late"),
        pytest.param([(0, HIGH), (10, GONE), (65, HIGH)], 1, id="offline"),
        pytest.param([(0, HIGH), (10, GONE), (75, HIGH)], 2, id="long offline"),
        pytest.param(
            [
                (at + later, value)
                for at in range(0, 150, 30)
                for later, value in ((0, HIGH), (5, GONE))
            ]
            + [(150, HIGH)],
            1,
            id="flapping",
        ),
        # A clean reading ends the episode, whatever is missing around it.
        pytest.param([(0, HIGH), (60, CLEAN), (120, HIGH)], 2, id="two events"),
        pytest.param([(0, HIGH), (5, CLEAN), (6, HIGH)], 2, id="two short events"),
        pytest.param(
            [(0, HIGH), (5, GONE), (10, CLEAN), (15, GONE), (20, HIGH)],
            2,
            id="two events, offline between",
        ),
    ],
)
async def test_an_episode_is_announced_and_rated_once(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    phone: Pushed,
    reports: list[tuple[int, str]],
    episodes: int,
) -> None:
    await follow(hass, recorded_time, phone, reports)

    assert state(hass).state == "ventilate"
    assert len(announcements(phone)) == episodes
    assert state(hass, RATINGS).state == str(episodes)
    assert state(hass, MINIMUM).state == "12.0"


async def test_hourly_reports_leave_no_gap(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, phone: Pushed
) -> None:
    seen = await follow(
        hass, recorded_time, phone, [(at, HIGH) for at in range(0, 301, 60)]
    )

    assert set(seen) == {"ventilate"}


async def test_silent_sensor_is_trusted_for_two_hours(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, phone: Pushed
) -> None:
    await follow(hass, recorded_time, phone, [(0, HIGH)])

    for _ in range(8):
        await advance(hass, recorded_time, timedelta(minutes=15))
    assert state(hass).state == "ventilate"
    await advance(hass, recorded_time, timedelta(seconds=2))

    assert state(hass).state == "insufficient_data"
    assert phone.all[-1]["message"] == "clear_notification"


@pytest.mark.parametrize("value", ["unavailable", "unknown", "broken", "-1"])
async def test_unusable_reading_counts_at_once(
    hass: HomeAssistant, phone: Pushed, value: str
) -> None:
    await start(hass)
    assert state(hass).state == "ventilate"

    await set_indoor(hass, value)

    assert state(hass).state == "insufficient_data"


async def test_restart_while_a_reading_is_missing(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, phone: Pushed
) -> None:
    await follow(hass, recorded_time, phone, [(0, HIGH), (5, GONE)])
    (entry,) = hass.config_entries.async_entries(DOMAIN)

    assert await hass.config_entries.async_reload(entry.entry_id)
    await advance(hass, recorded_time, timedelta(minutes=50))
    await set_indoor(hass, HIGH)

    assert state(hass, FEEDBACK).state == "already_rated"
    assert len(announcements(phone)) == 1


# --- Reset --------------------------------------------------------------------------


@pytest.mark.parametrize(("clean_between", "announced"), [(False, 0), (True, 1)])
async def test_reset_brings_back_the_rated_advice_and_no_new_one(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
    clean_between: bool,
    announced: int,
) -> None:
    serve(temperature=12.5)
    await start(hass, indoor="10")
    await automate(hass, {**HOME, "phone": await add_phone(hass)})
    await rate_new_recommendations(hass, 3)
    assert state(hass).state == "do_not_ventilate"
    assert state(hass, MINIMUM).state == "13.0"
    pushed.clear()

    await silence(hass, recorded_time, 40)
    await press(hass, RESET)
    if clean_between:
        await set_indoor(hass, "10")
        await set_indoor(hass, "40")

    assert state(hass).state == "ventilate"
    assert state(hass, MINIMUM).state == "12.0"
    assert state(hass, RATINGS).state == "0"
    assert state(hass, FEEDBACK).state == (
        "active" if clean_between else "already_rated"
    )
    assert len(announcements(pushed)) == announced


@pytest.mark.parametrize(
    ("clean_before", "announced", "feedback"),
    [(True, 1, "active"), (False, 0, "already_rated")],
)
async def test_reset_with_nothing_learned_while_a_reading_is_missing(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    clean_before: bool,
    announced: int,
    feedback: str,
) -> None:
    await start(hass, indoor="10")
    await automate(hass, {**HOME, "phone": await add_phone(hass)})
    await rate_new_recommendations(hass, 1)
    pushed.clear()

    if clean_before:
        await set_indoor(hass, "10")
    await set_indoor(hass, "unavailable")
    await press(hass, RESET)
    await advance(hass, recorded_time, timedelta(minutes=20))
    await set_indoor(hass, "40")

    assert state(hass).state == "ventilate"
    assert len(announcements(pushed)) == announced
    assert state(hass, FEEDBACK).state == feedback
    assert state(hass, RATINGS).state == "0"

    if announced:
        await tap(hass, button(announcements(pushed)[-1]))
    assert state(hass, RATINGS).state == str(announced)


# --- The heat -----------------------------------------------------------------------


async def test_old_reading_of_a_hot_room_ends_the_advice_by_itself(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
) -> None:
    """Nothing reports when the reading stops being of the present."""
    await start_hot(hass, serve, outside=36, room=39)
    assert state(hass).state == "ventilate"

    await advance(hass, recorded_time, timedelta(minutes=14, seconds=59))
    assert state(hass).state == "ventilate"
    await advance(hass, recorded_time, timedelta(seconds=3))

    shown = state(hass)
    assert shown.state == "no_recommendation"
    assert shown.attributes["summary"] == "Indoor PM2.5 40 μg/m³ · Hot outside"
    assert (
        "present temperature of the room is not known"
        in (shown.attributes["explanation"])
    )
    assert "39 °C" not in shown.attributes["explanation"]
    assert pushed.all[-1]["message"] == "clear_notification"

    await report_room(hass, 39)
    assert state(hass).state == "ventilate"
    assert len(announcements(pushed)) == 1


async def test_smoke_after_an_old_reading_of_a_hot_room_is_not_announced(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
) -> None:
    """The room may have been cooled since."""
    await start_hot(hass, serve, outside=36, room=39)
    await set_indoor(hass, "10")
    pushed.clear()
    reported_earlier(hass, TEMPERATURE, 60)

    await set_indoor(hass, "40")

    assert state(hass).state == "no_recommendation"
    assert announcements(pushed) == []


async def test_humid_room_in_great_heat_is_announced_once(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
) -> None:
    serve(temperature=36)
    await report_climate(hass, 50)
    await start(
        hass,
        indoor="10",
        **{
            CONF_INDOOR_TEMPERATURE: TEMPERATURE,
            CONF_INDOOR_HUMIDITY: HUMIDITY,
            CONF_INDOOR_HUMIDITY_THRESHOLD: 60.0,
        },
    )
    await automate(hass, {**HOME, "phone": await add_phone(hass)})
    await report_room(hass, 39)
    hass.states.async_set(HUMIDITY, "95", {"unit_of_measurement": "%"})
    await hass.async_block_till_done()
    assert state(hass).state == "ventilate"

    for _ in range(2):
        await silence(hass, recorded_time, 40)
        shown = state(hass)
        assert shown.state == "do_not_ventilate"
        assert "not known" in shown.attributes["explanation"]
        await report_room(hass, 39)
        assert state(hass).state == "ventilate"

    assert len(announcements(pushed)) == 1


async def test_pm25_falls_in_great_heat_while_the_room_stays_humid(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
) -> None:
    serve(temperature=35.5)
    await report_climate(hass, 50)
    await start(
        hass,
        indoor="10",
        **{
            CONF_INDOOR_TEMPERATURE: TEMPERATURE,
            CONF_INDOOR_HUMIDITY: HUMIDITY,
            CONF_INDOOR_HUMIDITY_THRESHOLD: 60.0,
        },
    )
    await automate(hass, {**HOME, "phone": await add_phone(hass)})
    await report_room(hass, 45)
    await set_indoor(hass, "40")
    hass.states.async_set(HUMIDITY, "95", {"unit_of_measurement": "%"})
    await hass.async_block_till_done()
    await silence(hass, recorded_time, 20)
    # High PM2.5 may go on up to 36 °C, as before.
    assert state(hass).state == "ventilate"

    await set_indoor(hass, "10")

    assert state(hass).state == "do_not_ventilate"
    assert "not known" in state(hass).attributes["explanation"]
    assert pushed.all[-1]["message"] == "clear_notification"

    await report_room(hass, 45)
    assert state(hass).state == "ventilate"
    assert len(announcements(pushed)) == 1


async def report_humidity(hass: HomeAssistant, value: float) -> None:
    """Let the room's humidity sensor report, and no other."""
    hass.states.async_set(
        HUMIDITY, str(value), {"unit_of_measurement": "%"}, force_update=True
    )
    await hass.async_block_till_done()


async def start_humid_in_great_heat(
    hass: HomeAssistant,
    serve: Any,
    weather: dict[str, Any],
    humidity: float = 70,
    *,
    outside: float = 35.5,
    room: float = 38,
) -> None:
    """Set up a hot home with drier air outside, a phone and the automation."""
    for hour in (weather["current"], *weather["hourly"]):
        hour["humidity"] = 40
    serve(temperature=outside)
    await report_climate(hass, 50)
    await start(
        hass,
        indoor="10",
        **{
            CONF_INDOOR_TEMPERATURE: TEMPERATURE,
            CONF_INDOOR_HUMIDITY: HUMIDITY,
            CONF_INDOOR_HUMIDITY_THRESHOLD: 60.0,
        },
    )
    await automate(hass, {**HOME, "phone": await add_phone(hass)})
    await report_room(hass, room)
    await report_humidity(hass, humidity)


@pytest.mark.parametrize("silent", [20, 55])
@pytest.mark.parametrize("humidity", [56, 58, 59.9])
async def test_humidity_that_wanders_in_great_heat_is_announced_once(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
    weather_response: dict[str, Any],
    humidity: float,
    silent: int,
) -> None:
    """Between the limits to begin and to end, an old thermometer ends nothing."""
    await start_humid_in_great_heat(hass, serve, weather_response)

    for _ in range(60 // silent):
        await silence(hass, recorded_time, silent)
        await report_humidity(hass, humidity)
        # What is shown stays: nothing is advised without a present reading.
        assert state(hass).state == "no_action_needed"
        await report_room(hass, 38)
        assert state(hass).state == "ventilate"
        await report_humidity(hass, 70)

    assert len(announcements(pushed)) == 1


@pytest.mark.parametrize(
    "between",
    [
        pytest.param({"humidity": 50}, id="the room has dried"),
        pytest.param({"room": 29}, id="the room was cooled"),
        pytest.param({"silent": 65}, id="silent for too long"),
    ],
)
async def test_humid_room_in_great_heat_is_announced_again(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
    weather_response: dict[str, Any],
    between: dict[str, float],
) -> None:
    await start_humid_in_great_heat(hass, serve, weather_response)

    await silence(hass, recorded_time, 20)
    await report_humidity(hass, 58)
    await silence(hass, recorded_time, int(between.get("silent", 5)))
    await report_humidity(hass, between.get("humidity", 58))
    await report_room(hass, between.get("room", 38))
    await report_room(hass, 38)
    await report_humidity(hass, 70)

    assert state(hass).state == "ventilate"
    assert len(announcements(pushed)) == 2


async def test_pm25_that_fell_in_great_heat_does_not_wait_for_humidity(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
    weather_response: dict[str, Any],
) -> None:
    """Humidity below its limit keeps only advice against humidity going."""
    await start_humid_in_great_heat(hass, serve, weather_response, humidity=58)
    await set_indoor(hass, "40")
    assert len(announcements(pushed)) == 1

    await silence(hass, recorded_time, 20)
    await set_indoor(hass, "10")
    await report_room(hass, 38)
    assert state(hass).state == "no_action_needed"
    await set_indoor(hass, "40")

    assert len(announcements(pushed)) == 2


async def outside_becomes(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, serve: Any, degrees: float
) -> None:
    """Let the next weather request find another temperature, with all sensors alive."""
    serve(temperature=degrees)
    room, humidity = (state(hass, name).state for name in (TEMPERATURE, HUMIDITY))
    for _ in range(7):
        await silence(hass, freezer, 5)
        await report_room(hass, float(room))
        await report_humidity(hass, float(humidity))
    assert state(hass).attributes["outdoor_temperature"] == degrees


@pytest.mark.parametrize("recovers", [False, True])
@pytest.mark.parametrize("reason", ["pm25", "humidity"])
async def test_day_that_gets_hotter_and_cooler_again_is_announced_once(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
    weather_response: dict[str, Any],
    reason: str,
    recovers: bool,
) -> None:
    """At 35.5 °C it is 5.1 °C hotter than the room: too hot to begin, not to go on."""
    await start_humid_in_great_heat(
        hass, serve, weather_response, humidity=50, outside=34, room=30.4
    )

    async def call_for_ventilation(calls: bool) -> None:
        if reason == "pm25":
            await set_indoor(hass, "40" if calls else "10")
        else:
            await report_humidity(hass, 75 if calls else 50)

    await call_for_ventilation(True)
    assert len(announcements(pushed)) == 1
    await outside_becomes(hass, recorded_time, serve, 35.5)
    assert state(hass).state == "ventilate"

    await silence(hass, recorded_time, 20)
    if reason == "pm25":
        await set_indoor(hass, GONE)
        await set_indoor(hass, "40")
    assert state(hass).state != "ventilate"
    if recovers:
        await call_for_ventilation(False)
        await call_for_ventilation(True)
    await report_room(hass, 30.4)
    # Too hot for the new one to begin with.
    assert (state(hass).state == "ventilate") is not recovers
    await outside_becomes(hass, recorded_time, serve, 34)

    assert state(hass).state == "ventilate"
    assert len(announcements(pushed)) == (2 if recovers else 1)
