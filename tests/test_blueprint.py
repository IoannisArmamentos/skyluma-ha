"""Tests for the ventilation blueprint: what reaches the phone, and what a tap does.

The blueprint in `blueprints/` is loaded as Home Assistant loads an imported
one. The phone is a stand-in: the mobile app itself needs packages this
repository does not install, so its one device action is replaced by one
that renders what it is given, as the real one does, and keeps it. What is
asserted is what the mobile app would be asked to send.
"""

import asyncio
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import PropertyMock, patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.blueprint.models import DomainBlueprints
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    template,
)
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    MockModule,
    mock_integration,
    mock_platform,
)

from custom_components.skyluma.const import (
    CONF_INDOOR_HUMIDITY,
    CONF_INDOOR_HUMIDITY_THRESHOLD,
    CONF_INDOOR_PM25,
    CONF_INDOOR_TEMPERATURE,
    CONF_MIN_OUTDOOR_TEMPERATURE,
    DOMAIN,
)
from custom_components.skyluma.languages import LANGUAGES, spoken

from .conftest import (
    UNKNOWN_LANGUAGES,
    URL,
    advance,
    blueprint_words,
    make_entry,
    setup_integration,
)
from .test_feedback import (
    FEEDBACK,
    INDOOR,
    MINIMUM,
    PM25_ATTRIBUTES,
    RATINGS,
    RECOMMENDATION,
    TOO_COLD,
    new_recommendation,
    overheated_room,
    set_indoor,
    start,
    state,
)

pytestmark = pytest.mark.usefixtures("recorded_time")

BLUEPRINTS = Path(__file__).parents[1] / "blueprints" / "automation"
HOME = {"recommendation": RECOMMENDATION, "feedback": FEEDBACK, "too_cold": TOO_COLD}
CABIN = {key: value.replace("home", "cabin") for key, value in HOME.items()}
CONDITIONS = "sensor.skyluma_home_ventilation_conditions"
HOME_TAG = f"skyluma_ventilation_{RECOMMENDATION}"


@pytest.fixture(autouse=True)
def blueprints():
    """Let Home Assistant find the blueprints of this repository."""
    with patch.object(
        DomainBlueprints,
        "blueprint_folder",
        new_callable=PropertyMock,
        return_value=BLUEPRINTS,
    ):
        yield


class Pushed:
    """What the phones were sent, in order."""

    def __init__(self) -> None:
        """Start with nothing sent."""
        self.all: list[dict[str, Any]] = []

    def to(self, phone: str) -> list[dict[str, Any]]:
        """Return what one phone was sent."""
        return [sent for sent in self.all if sent["phone"] == phone]

    def clear(self) -> None:
        """Forget what was sent so far."""
        self.all.clear()


def stand_in_phones(hass: HomeAssistant) -> Pushed:
    """Put a stand-in for the mobile app in place and return what it is sent."""
    pushed = Pushed()

    async def notify(_hass, config, variables, _context) -> None:
        """Do what the mobile app's "notify" does, up to the sending."""
        sent = {
            key: template.render_complex(config[key], variables)
            for key in ("message", "title", "data")
            if key in config
        }
        pushed.all.append({**sent, "phone": config["device_id"]})

    mock_integration(hass, MockModule("mobile_app"))
    mock_platform(
        hass,
        "mobile_app.device_action",
        SimpleNamespace(
            ACTION_SCHEMA=cv.DEVICE_ACTION_BASE_SCHEMA.extend(
                {
                    "type": "notify",
                    "message": cv.template,
                    "title": cv.template,
                    "data": cv.template_complex,
                },
                required=False,
            ),
            async_call_action_from_config=notify,
        ),
    )
    return pushed


@pytest.fixture
def pushed(hass: HomeAssistant, serve) -> Pushed:
    """Return what is sent to the phones, with SkyLuma answering at 18 °C."""
    serve(temperature=18)
    return stand_in_phones(hass)


async def add_phone(hass: HomeAssistant, name: str = "Phone") -> str:
    """Add a phone as a device of the mobile app and return its device ID."""
    entry = MockConfigEntry(domain="mobile_app", title=name)
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("mobile_app", name)}, name=name
    )
    return device.id


async def automate(hass: HomeAssistant, *inputs: dict[str, Any]) -> None:
    """Create one automation from the blueprint for each set of inputs."""
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": [
                {
                    "id": f"ventilation_{number}",
                    "alias": f"Ventilation {number}",
                    "use_blueprint": {
                        "path": "skyluma/ventilation_recommendation.yaml",
                        "input": given,
                    },
                }
                for number, given in enumerate(inputs)
            ]
        },
    )
    await hass.async_block_till_done()
    assert len(hass.states.async_entity_ids("automation")) == len(inputs)


async def tap(hass: HomeAssistant, action: str) -> None:
    """Tap a button of a notification, as the app reports it."""
    hass.bus.async_fire("mobile_app_notification_action", {"action": action})
    await hass.async_block_till_done()


def button(sent: dict[str, Any]) -> str:
    """Return the name of the one button of a notification."""
    (action,) = sent["data"]["actions"]
    assert action["title"] == "Too cold"
    found: str = action["action"]
    return found


async def start_without_recommendation(hass: HomeAssistant, **given: Any) -> None:
    """Set up the home with clean indoor air, a phone and the automation."""
    await start(hass, indoor="10")
    phone = await add_phone(hass)
    await automate(hass, {**HOME, "phone": phone, **given})
    assert state(hass).state == "no_action_needed"


# --- A recommendation begins and ends ---------------------------------------------


async def test_recommendation_is_one_notification(
    hass: HomeAssistant, pushed: Pushed
) -> None:
    await start_without_recommendation(hass)
    assert pushed.all == []

    await set_indoor(hass, "40")

    assert state(hass).state == "ventilate"
    (sent,) = pushed.all
    assert sent["title"] == "Ventilate now"
    assert sent["message"] == "High indoor PM2.5 · 40 μg/m³"
    assert sent["data"]["tag"] == HOME_TAG
    began = state(hass, FEEDBACK).attributes["recommended_at"]
    # The beginning to the microsecond, which is all there is of it.
    microseconds = round(began.timestamp() * 1_000_000)
    assert button(sent) == f"SKYLUMA_TOO_COLD_{TOO_COLD}_{microseconds}"


async def test_reports_during_a_recommendation_send_nothing_more(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed
) -> None:
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")
    assert len(pushed.all) == 1

    # The sensor reports, the value changes, SkyLuma is asked again.
    for value in ("41", "55", "55", "38"):
        await set_indoor(hass, value)
        await advance(hass, recorded_time, timedelta(minutes=10, seconds=2))

    assert state(hass).state == "ventilate"
    assert len(pushed.all) == 1


async def test_end_of_the_recommendation_clears_the_notification(
    hass: HomeAssistant, pushed: Pushed
) -> None:
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")
    pushed.clear()

    await set_indoor(hass, "10")

    (sent,) = pushed.all
    assert sent["message"] == "clear_notification"
    assert sent["data"] == {"tag": HOME_TAG}
    assert "title" not in sent


async def test_advice_against_ventilating_also_clears_it(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,
    serve,
) -> None:
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")
    pushed.clear()
    serve(outdoor_pm25=40.0)

    # The air quality is asked for every hour; the sensor reports on.
    for value in ("41", "42", "43", "44", "45", "46", "47"):
        await advance(hass, recorded_time, timedelta(minutes=10, seconds=2))
        await set_indoor(hass, value)

    assert state(hass).state == "do_not_ventilate"
    (sent,) = pushed.all
    assert (sent["message"], sent["data"]) == ("clear_notification", {"tag": HOME_TAG})


async def test_nothing_is_operated(hass: HomeAssistant, pushed: Pushed) -> None:
    """The automation calls the phone and the feedback button, nothing else."""
    await start_without_recommendation(hass)
    called: list[tuple[str, str]] = []
    hass.bus.async_listen(
        "call_service",
        lambda event: called.append((event.data["domain"], event.data["service"])),
    )

    await set_indoor(hass, "40")
    await tap(hass, button(pushed.all[0]))
    await set_indoor(hass, "10")

    # Two messages to the phone, and one service.
    assert len(pushed.all) == 2
    assert called == [("skyluma", "rate_too_cold")]


# --- Bad conditions outdoors ------------------------------------------------------

USUAL = ("Ventilate now", "High indoor PM2.5 · 40 μg/m³")


@pytest.fixture
def outdoors(
    pushed: Pushed,
    serve,
    weather_response: dict[str, Any],
    environment_response: dict[str, Any],
):
    """Return a function that changes every hour of the forecasts."""

    def change(**values: Any) -> None:
        for answer in (weather_response, environment_response):
            for hour in answer["hourly"]:
                hour.update({key: values[key] for key in values if key in hour})
        serve()

    change(icon="1", windSpeed=3.0, windGusts=6.0, europeanAqiCategory="good")
    return change


async def announced(hass: HomeAssistant, pushed: Pushed) -> tuple[str, str]:
    """Let a recommendation begin and return the title and message sent."""
    await set_indoor(hass, "40")
    assert state(hass).state == "ventilate"
    (sent,) = pushed.all
    assert sent["data"]["tag"] == HOME_TAG
    assert button(sent)
    return sent["title"], sent["message"]


@pytest.mark.parametrize(
    ("bad", "warning"),
    [
        ({"icon": "95"}, "Unfavourable · Thunder this hour"),
        ({"windGusts": 19.0}, "Unfavourable · Strong gusts · 68 km/h"),
        ({"europeanAqiCategory": "very-poor"}, "Unfavourable · Poor air quality"),
        ({"windGusts": 15.0}, "Less favourable · Strong gusts · 54 km/h"),
    ],
)
async def test_bad_conditions_outdoors_are_said_first(
    hass: HomeAssistant, pushed: Pushed, outdoors, bad: dict[str, Any], warning: str
) -> None:
    outdoors(**bad)
    await start_without_recommendation(hass, outdoors=CONDITIONS)
    assert await announced(hass, pushed) == (
        "Ventilate with caution",
        f"Outdoors now: {warning}\n{USUAL[1]}",
    )
    # A rating and the end are what they are without a warning.
    await tap(hass, button(pushed.all[0]))
    assert state(hass, RATINGS).state == "1"
    await set_indoor(hass, "10")
    assert pushed.all[1]["message"] == "clear_notification"
    assert len(pushed.all) == 2


@pytest.mark.parametrize("given", [{}, {"outdoors": ""}])
async def test_without_the_optional_sensor_nothing_is_different(
    hass: HomeAssistant, pushed: Pushed, outdoors, given: dict[str, Any]
) -> None:
    outdoors(icon="95")
    await start_without_recommendation(hass, **given)
    assert state(hass, CONDITIONS).state == "unfavourable"
    assert await announced(hass, pushed) == USUAL


@pytest.mark.parametrize("now", ["favourable", "unknown", "unavailable", None])
async def test_there_is_no_warning_unless_the_conditions_are_known_to_be_bad(
    hass: HomeAssistant,
    pushed: Pushed,
    outdoors,
    caplog: pytest.LogCaptureFixture,
    now: str | None,
) -> None:
    await start_without_recommendation(hass, outdoors=CONDITIONS)
    assert state(hass, CONDITIONS).state == "favourable"
    if now is None:
        hass.states.async_remove(CONDITIONS)
    else:
        hass.states.async_set(CONDITIONS, now, {"summary": "Not to be read"})
    assert await announced(hass, pushed) == USUAL
    assert "ERROR" not in caplog.text


async def test_a_change_of_the_conditions_sends_nothing(
    hass: HomeAssistant, pushed: Pushed, outdoors
) -> None:
    await start_without_recommendation(hass, outdoors=CONDITIONS)
    assert await announced(hass, pushed) == USUAL
    for now in ("unfavourable", "less_favourable", "favourable"):
        hass.states.async_set(CONDITIONS, now, {"summary": "Thunder this hour"})
        await hass.async_block_till_done()
    assert len(pushed.all) == 1


async def test_quiet_hours_hold_back_a_warning_as_well(
    hass: HomeAssistant, pushed: Pushed, outdoors
) -> None:
    outdoors(icon="95")
    await start_without_recommendation(
        hass, outdoors=CONDITIONS, quiet_from="00:00:00", quiet_until="23:59:59"
    )
    await set_indoor(hass, "40")
    assert state(hass).state == "ventilate"
    assert pushed.all == []


async def test_only_the_same_location_can_warn(
    hass: HomeAssistant, pushed: Pushed, outdoors
) -> None:
    outdoors(icon="95")
    await start(hass, indoor="10")
    cabin = MockConfigEntry(
        domain=DOMAIN,
        title="Cabin",
        data={CONF_URL: URL, CONF_LATITUDE: 46.0, CONF_LONGITUDE: 7.0},
    )
    await setup_integration(hass, cabin)
    elsewhere = CONDITIONS.replace("home", "cabin")
    assert state(hass, elsewhere).state == "unfavourable"
    wrong, right = await add_phone(hass, "Wrong"), await add_phone(hass, "Right")
    await automate(
        hass,
        {**HOME, "phone": wrong, "outdoors": elsewhere},
        {**HOME, "phone": right, "outdoors": CONDITIONS},
    )

    await set_indoor(hass, "40")

    (sent,) = pushed.to(wrong)
    assert (sent["title"], sent["message"]) == ("Ventilate now · Home", USUAL[1])
    (sent,) = pushed.to(right)
    assert sent["title"] == "Ventilate with caution · Home"
    assert sent["message"].startswith(
        "Outdoors now: Unfavourable · Thunder this hour\n"
    )


# --- Unknown and unavailable ------------------------------------------------------


async def test_reload_during_a_recommendation_is_not_a_new_one(
    hass: HomeAssistant, pushed: Pushed
) -> None:
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")
    pushed.clear()
    (entry,) = hass.config_entries.async_entries(DOMAIN)

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert state(hass).state == "unavailable"
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert state(hass).state == "ventilate"
    # Neither cleared nor sent again: it is the recommendation of before.
    assert pushed.all == []


async def test_recommendation_that_is_there_at_the_start_is_not_announced(
    hass: HomeAssistant, pushed: Pushed
) -> None:
    await start(hass)
    assert state(hass).state == "ventilate"
    phone = await add_phone(hass)

    await automate(hass, {**HOME, "phone": phone})

    assert pushed.all == []


async def test_missing_reading_ends_it_and_says_nothing_of_ventilating(
    hass: HomeAssistant, pushed: Pushed
) -> None:
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")
    pushed.clear()

    for value in ("unavailable", "unknown"):
        await set_indoor(hass, value)
        assert state(hass).state == "insufficient_data"

    # Cleared once; an unusable reading never sends "ventilate".
    assert [sent["message"] for sent in pushed.all] == ["clear_notification"]


# --- Too cold ---------------------------------------------------------------------


async def test_tap_is_counted_once(hass: HomeAssistant, pushed: Pushed) -> None:
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")
    action = button(pushed.all[0])
    assert state(hass, RATINGS).state == "0"

    await tap(hass, action)

    assert state(hass, RATINGS).state == "1"
    assert state(hass, FEEDBACK).state == "already_rated"

    # Tapped again, and again.
    await tap(hass, action)
    await tap(hass, action)

    assert state(hass, RATINGS).state == "1"


async def test_tap_after_the_recommendation_ended_counts_for_an_hour(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,
    caplog: pytest.LogCaptureFixture,
) -> None:
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")
    action = button(pushed.all[0])
    await set_indoor(hass, "10")

    await advance(hass, recorded_time, timedelta(minutes=61))
    assert state(hass, FEEDBACK).state == "expired"
    await tap(hass, action)

    assert state(hass, RATINGS).state == "0"
    assert "ERROR" not in caplog.text


async def test_tap_within_the_hour_after_the_end_is_counted(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed
) -> None:
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")
    action = button(pushed.all[0])
    await set_indoor(hass, "10")

    await advance(hass, recorded_time, timedelta(minutes=59))
    assert state(hass, FEEDBACK).state == "previous"
    await tap(hass, action)

    assert state(hass, RATINGS).state == "1"


async def test_tap_on_an_older_notification_does_not_rate_a_newer_recommendation(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed
) -> None:
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")
    older = button(pushed.all[0])
    await advance(hass, recorded_time, timedelta(minutes=20))
    pushed.clear()
    await new_recommendation(hass)
    newer = button(pushed.all[-1])
    assert newer != older
    assert state(hass, FEEDBACK).state == "active"

    await tap(hass, older)

    assert state(hass, RATINGS).state == "0"
    assert state(hass, FEEDBACK).state == "active"

    await tap(hass, newer)

    assert state(hass, RATINGS).state == "1"


@pytest.mark.parametrize(
    "action",
    ["", "SKYLUMA_TOO_COLD", f"SKYLUMA_TOO_COLD_{TOO_COLD}_0", "OTHER_AUTOMATION", 7],
)
async def test_other_taps_are_not_feedback(
    hass: HomeAssistant, pushed: Pushed, action: Any
) -> None:
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")

    await tap(hass, action)
    hass.bus.async_fire("mobile_app_notification_action", {})
    await hass.async_block_till_done()

    assert state(hass, RATINGS).state == "0"


async def test_no_button_when_nothing_can_be_rated(
    hass: HomeAssistant, pushed: Pushed, serve
) -> None:
    # The minimum is as high as it can get: a rating would change nothing.
    serve(temperature=40.5)
    options = {CONF_MIN_OUTDOOR_TEMPERATURE: 39.5, **overheated_room(hass)}
    await start(hass, indoor="10", **options)
    await automate(hass, {**HOME, "phone": await add_phone(hass)})

    await set_indoor(hass, "40")

    assert state(hass, FEEDBACK).state == "limit_reached"
    (sent,) = pushed.all
    assert sent["title"] == "Ventilate now"
    assert sent["data"] == {"tag": HOME_TAG, "actions": []}


async def test_rated_recommendation_that_goes_on_is_not_offered_again(
    hass: HomeAssistant, pushed: Pushed
) -> None:
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")
    await tap(hass, button(pushed.all[0]))
    pushed.clear()

    # The same recommendation after a reading was missing.
    await set_indoor(hass, "unavailable")
    await set_indoor(hass, "40")

    assert state(hass, FEEDBACK).state == "already_rated"
    assert [sent["message"] for sent in pushed.all] == ["clear_notification"]


# --- Two locations ----------------------------------------------------------------


async def test_two_locations_keep_to_themselves(
    hass: HomeAssistant, pushed: Pushed
) -> None:
    await start(hass, indoor="10")
    hass.states.async_set("sensor.cabin_pm25", "10", PM25_ATTRIBUTES)
    cabin = MockConfigEntry(
        domain=DOMAIN,
        title="Cabin",
        data={CONF_URL: URL, CONF_LATITUDE: 40.64, CONF_LONGITUDE: 22.94},
        options={CONF_INDOOR_PM25: "sensor.cabin_pm25"},
    )
    await setup_integration(hass, cabin)
    mine = await add_phone(hass, "Mine")
    yours = await add_phone(hass, "Yours")
    await automate(hass, {**HOME, "phone": mine}, {**CABIN, "phone": yours})
    cabin_ratings = "sensor.skyluma_cabin_too_cold_ratings"

    # Only the cabin.
    hass.states.async_set("sensor.cabin_pm25", "40", PM25_ATTRIBUTES)
    await hass.async_block_till_done()
    assert pushed.to(mine) == []
    (at_cabin,) = pushed.to(yours)
    assert at_cabin["title"] == "Ventilate now · Cabin"
    assert at_cabin["data"]["tag"] == f"skyluma_ventilation_{CABIN['recommendation']}"

    # Then the home too, in the same second.
    await set_indoor(hass, "40")
    (at_home,) = pushed.to(mine)
    assert at_home["title"] == "Ventilate now · Home"
    assert at_home["data"]["tag"] == HOME_TAG
    assert button(at_home) != button(at_cabin)
    assert len(pushed.to(yours)) == 1

    # A tap rates the location its notification is of.
    await tap(hass, button(at_cabin))
    assert (state(hass, RATINGS).state, state(hass, cabin_ratings).state) == ("0", "1")
    await tap(hass, button(at_home))
    assert (state(hass, RATINGS).state, state(hass, cabin_ratings).state) == ("1", "1")

    # The end at home clears nothing at the cabin.
    pushed.clear()
    await set_indoor(hass, "10")
    assert [sent["data"]["tag"] for sent in pushed.all] == [HOME_TAG]
    assert pushed.to(yours) == []
    assert state(hass, CABIN["recommendation"]).state == "ventilate"
    assert hass.states.get(INDOOR) is not None


# --- Quiet hours ------------------------------------------------------------------

NIGHT = {"quiet_from": "22:00:00", "quiet_until": "07:00:00"}


def quiet(start: str, end: str) -> dict[str, str]:
    return {"quiet_from": start, "quiet_until": end}


# The clock of the tests shows 12:18:41 UTC. What the clock at home shows
# then depends on where home is.
@pytest.mark.parametrize(
    ("zone", "given", "sent"),
    [
        # A night from 22:00 to 07:00, at 21:18, 23:18, 00:18, 02:18, 04:18,
        # 06:18, 07:18 and 14:18.
        ("Asia/Tokyo", NIGHT, True),
        ("Australia/Sydney", NIGHT, False),
        ("Asia/Kamchatka", NIGHT, False),
        ("Pacific/Honolulu", NIGHT, False),
        ("America/Los_Angeles", NIGHT, False),
        ("America/Chicago", NIGHT, False),
        ("America/New_York", NIGHT, True),
        ("Europe/Athens", NIGHT, True),
        # To the second, on either side of midnight. It is 00:18:41.
        ("Asia/Kamchatka", quiet("23:00:00", "00:18:40"), True),
        ("Asia/Kamchatka", quiet("23:00:00", "00:18:42"), False),
        ("Asia/Kamchatka", quiet("00:18:42", "00:10:00"), True),
        ("Asia/Kamchatka", quiet("00:18:40", "00:10:00"), False),
        # Within one day. It is 14:18:41.
        ("Europe/Athens", quiet("13:00:00", "15:00:00"), False),
        ("Europe/Athens", quiet("15:00:00", "16:00:00"), True),
        ("Europe/Athens", quiet("13:00:00", "14:00:00"), True),
        # The same time twice: no quiet hours.
        ("Europe/Athens", {}, True),
        ("Asia/Kamchatka", {}, True),
        ("Europe/Athens", quiet("14:18:41", "14:18:41"), True),
        ("Europe/Athens", quiet("03:00:00", "03:00:00"), True),
    ],
)
async def test_quiet_hours(
    hass: HomeAssistant,
    pushed: Pushed,
    zone: str,
    given: dict[str, str],
    sent: bool,
) -> None:
    await hass.config.async_set_time_zone(zone)
    await start_without_recommendation(hass, **given)

    await set_indoor(hass, "40")

    assert state(hass).state == "ventilate"
    assert [message["title"] for message in pushed.all] == (
        ["Ventilate now"] if sent else []
    )


async def test_recommendation_that_began_in_quiet_hours_is_not_sent_later(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed
) -> None:
    await hass.config.async_set_time_zone("UTC")
    await start_without_recommendation(hass, **quiet("12:00:00", "12:30:00"))
    await set_indoor(hass, "40")
    assert state(hass).state == "ventilate"

    # Past the end of the quiet hours, with the sensor still reporting.
    await advance(hass, recorded_time, timedelta(minutes=14))
    assert dt_util.utcnow().strftime("%H:%M") == "12:32"
    await set_indoor(hass, "41")

    assert state(hass).state == "ventilate"
    assert pushed.all == []
    # The end still clears, whatever the hour.
    await set_indoor(hass, "10")
    assert [sent["message"] for sent in pushed.all] == ["clear_notification"]


# --- One recommendation, one announcement ----------------------------------------


def announcements(pushed: Pushed) -> list[dict[str, Any]]:
    """Return the notifications that say to ventilate, without the clearings."""
    return [sent for sent in pushed.all if "title" in sent]


async def test_readings_that_drop_out_do_not_announce_the_recommendation_again(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed
) -> None:
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")
    began = state(hass, FEEDBACK).attributes["recommended_at"]
    assert len(announcements(pushed)) == 1

    # Five times a minute without a reading; rated after the second.
    for dropout in range(5):
        await set_indoor(hass, "unavailable")
        assert state(hass).state == "insufficient_data"
        await advance(hass, recorded_time, timedelta(minutes=1))
        await set_indoor(hass, "40")
        assert state(hass).state == "ventilate"
        if dropout == 1:
            await tap(hass, button(announcements(pushed)[0]))
            assert state(hass, RATINGS).state == "1"

    # The same recommendation all along.
    assert state(hass, FEEDBACK).attributes["recommended_at"] == began
    assert len(announcements(pushed)) == 1


async def test_restart_does_not_announce_the_recommendation_again(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed
) -> None:
    """After a restart the indoor sensor appears a moment later than SkyLuma."""
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")
    began = state(hass, FEEDBACK).attributes["recommended_at"]
    (entry,) = hass.config_entries.async_entries(DOMAIN)
    assert await hass.config_entries.async_unload(entry.entry_id)
    hass.states.async_remove(INDOOR)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert state(hass).state == "insufficient_data"

    await advance(hass, recorded_time, timedelta(seconds=15))
    await set_indoor(hass, "40")

    assert state(hass).state == "ventilate"
    assert state(hass, FEEDBACK).attributes["recommended_at"] == began
    assert len(announcements(pushed)) == 1


async def test_dropout_after_the_quiet_hours_does_not_announce_what_began_in_them(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed
) -> None:
    await hass.config.async_set_time_zone("UTC")
    await start_without_recommendation(hass, **quiet("12:00:00", "12:20:00"))
    await set_indoor(hass, "40")
    assert state(hass).state == "ventilate"
    assert announcements(pushed) == []

    # 12:21, a reading is missing for a minute.
    await advance(hass, recorded_time, timedelta(minutes=2, seconds=30))
    await set_indoor(hass, "unavailable")
    await advance(hass, recorded_time, timedelta(minutes=1))
    await set_indoor(hass, "40")

    assert state(hass).state == "ventilate"
    assert announcements(pushed) == []


async def test_recommendation_after_a_long_interruption_is_a_new_one(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed
) -> None:
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")
    began = state(hass, FEEDBACK).attributes["recommended_at"]

    # An hour without a reading: more than a recommendation lasts.
    await set_indoor(hass, "unavailable")
    await advance(hass, recorded_time, timedelta(hours=1, seconds=2))
    await set_indoor(hass, "40")

    assert state(hass).state == "ventilate"
    assert state(hass, FEEDBACK).attributes["recommended_at"] != began
    first, second = announcements(pushed)
    assert button(first) != button(second)


async def test_no_notification_is_left_while_readings_are_missing(
    hass: HomeAssistant, pushed: Pushed
) -> None:
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")

    await set_indoor(hass, "unavailable")

    # It says "ventilate now", which is not known any more.
    assert pushed.all[-1]["message"] == "clear_notification"


# --- Recommendations a fraction of a second apart ---------------------------------


async def test_recommendations_within_one_second_have_buttons_of_their_own(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed
) -> None:
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")
    first = state(hass, FEEDBACK).attributes["recommended_at"]
    older = button(announcements(pushed)[0])

    # It ends, and another begins 200 ms after the first began.
    await set_indoor(hass, "10")
    recorded_time.tick(timedelta(milliseconds=200))
    await set_indoor(hass, "40")
    second = state(hass, FEEDBACK).attributes["recommended_at"]
    assert second - first == timedelta(milliseconds=200)
    assert int(first.timestamp()) == int(second.timestamp())
    newer = button(announcements(pushed)[1])

    assert newer != older

    await tap(hass, older)
    assert state(hass, RATINGS).state == "0"
    assert state(hass, FEEDBACK).state == "active"

    await tap(hass, newer)
    await tap(hass, newer)
    assert state(hass, RATINGS).state == "1"


async def test_recommendations_at_the_same_instant_in_two_locations(
    hass: HomeAssistant, pushed: Pushed
) -> None:
    await start(hass, indoor="10")
    cabin = MockConfigEntry(
        domain=DOMAIN,
        title="Cabin",
        data={CONF_URL: URL, CONF_LATITUDE: 40.64, CONF_LONGITUDE: 22.94},
        options={CONF_INDOOR_PM25: INDOOR},
    )
    await setup_integration(hass, cabin)
    mine = await add_phone(hass, "Mine")
    yours = await add_phone(hass, "Yours")
    await automate(hass, {**HOME, "phone": mine}, {**CABIN, "phone": yours})

    # One sensor for both: they begin at the very same moment.
    await set_indoor(hass, "40")
    assert (
        state(hass, FEEDBACK).attributes["recommended_at"]
        == state(hass, CABIN["feedback"]).attributes["recommended_at"]
    )
    (at_home,) = pushed.to(mine)
    (at_cabin,) = pushed.to(yours)
    assert button(at_home) != button(at_cabin)

    await tap(hass, button(at_cabin))

    assert state(hass, RATINGS).state == "0"
    assert state(hass, "sensor.skyluma_cabin_too_cold_ratings").state == "1"


# --- Humidity sensors that report rarely -------------------------------------------


TEMPERATURE, HUMIDITY = "sensor.room_temperature", "sensor.room_humidity"


async def report_climate(hass: HomeAssistant, humidity: float | str) -> None:
    """Let the room's humidity and temperature sensors report."""
    for entity_id, value, unit in ((TEMPERATURE, 22, "°C"), (HUMIDITY, humidity, "%")):
        hass.states.async_set(
            entity_id, str(value), {"unit_of_measurement": unit}, force_update=True
        )
    await hass.async_block_till_done()


async def start_humid(hass: HomeAssistant, serve: Any, *, pm25: bool = True) -> None:
    """Set up a humid room with drier air outside, a phone and the automation."""
    serve(temperature=14)
    await report_climate(hass, 50)
    options: dict[str, Any] = {
        CONF_INDOOR_TEMPERATURE: TEMPERATURE,
        CONF_INDOOR_HUMIDITY: HUMIDITY,
        CONF_INDOOR_HUMIDITY_THRESHOLD: 60.0,
    }
    if pm25:
        await start(hass, indoor="10", **options)
    else:
        await setup_integration(hass, make_entry(options))
    await automate(hass, {**HOME, "phone": await add_phone(hass)})
    assert state(hass).state == "no_action_needed"


async def silence(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, minutes: int
) -> None:
    """Let time pass in which only the PM2.5 sensor, if any, reports."""
    for _ in range(minutes // 5):
        await advance(hass, freezer, timedelta(minutes=5))
        if (pm25 := hass.states.get(INDOOR)) is not None:
            hass.states.async_set(
                INDOOR, pm25.state, pm25.attributes, force_update=True
            )
            await hass.async_block_till_done()


@pytest.mark.parametrize("pm25", [True, False])
@pytest.mark.parametrize("every", [10, 20, 30, 60])
async def test_rare_reports_of_a_humid_room_are_one_recommendation(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,
    serve,
    every: int,
    pm25: bool,
) -> None:
    await start_humid(hass, serve, pm25=pm25)
    await report_climate(hass, 70)
    began = state(hass, FEEDBACK).attributes["recommended_at"]
    await tap(hass, button(announcements(pushed)[0]))

    for _ in range(120 // every):
        await silence(hass, recorded_time, every)
        assert state(hass).state == "ventilate"
        await report_climate(hass, 70)
        assert state(hass).state == "ventilate"
        await tap(hass, button(announcements(pushed)[-1]))

    assert state(hass, FEEDBACK).attributes["recommended_at"] == began
    assert len(announcements(pushed)) == 1
    assert state(hass, RATINGS).state == "1"
    assert state(hass, MINIMUM).state == "12.0"


async def test_humidity_that_recovered_and_rose_again_is_announced(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed, serve
) -> None:
    await start_humid(hass, serve)
    await report_climate(hass, 70)

    # The sensor is silent, and then reports that the room has recovered.
    await silence(hass, recorded_time, 20)
    await report_climate(hass, 50)
    await silence(hass, recorded_time, 20)
    await report_climate(hass, 70)

    assert state(hass).state == "ventilate"
    first, second = announcements(pushed)
    assert button(first) != button(second)
    await tap(hass, button(second))
    assert state(hass, RATINGS).state == "1"


async def test_humid_room_after_a_long_silence_is_announced(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed, serve
) -> None:
    """More than an hour after the advice was lost it can no longer be rated."""
    await start_humid(hass, serve)
    await report_climate(hass, 70)

    await report_climate(hass, "unavailable")
    await silence(hass, recorded_time, 65)
    await report_climate(hass, 70)

    assert len(announcements(pushed)) == 2


async def test_high_pm25_while_the_humidity_is_unknown_is_announced(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed, serve
) -> None:
    await start_humid(hass, serve)
    await report_climate(hass, 70)
    await tap(hass, button(announcements(pushed)[0]))
    await silence(hass, recorded_time, 20)

    await set_indoor(hass, "40")

    second = announcements(pushed)[-1]
    assert len(announcements(pushed)) == 2
    assert second["message"] == "High indoor PM2.5 · 40 μg/m³"
    await tap(hass, button(second))
    assert state(hass, RATINGS).state == "2"


async def test_pm25_that_fell_and_rose_while_humidity_is_unknown_is_announced(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed, serve
) -> None:
    """A recommendation because of PM2.5 ends with PM2.5, checked humidity or not."""
    await start_humid(hass, serve)
    await report_climate(hass, "unavailable")
    await set_indoor(hass, "40")

    await set_indoor(hass, "10")
    await advance(hass, recorded_time, timedelta(minutes=1))
    await set_indoor(hass, "40")

    assert len(announcements(pushed)) == 2


async def test_pm25_that_becomes_the_reason_is_announced(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed, serve
) -> None:
    """The advice because of humidity can go on for hours; this is news."""
    await start_humid(hass, serve)
    await report_climate(hass, 70)
    await tap(hass, button(announcements(pushed)[0]))
    await advance(hass, recorded_time, timedelta(minutes=5))

    await set_indoor(hass, "40")

    first, second = announcements(pushed)
    assert first["message"] == "High indoor humidity · 70%"
    assert second["message"] == "High indoor PM2.5 · 40 μg/m³"
    await tap(hass, button(second))
    assert state(hass, RATINGS).state == "2"

    # PM2.5 falls. The room is humid as before, which was told already.
    await advance(hass, recorded_time, timedelta(minutes=5))
    await set_indoor(hass, "10")
    assert state(hass).state == "ventilate"
    assert len(announcements(pushed)) == 2


@pytest.mark.parametrize("missing", [False, True])
async def test_wandering_humidity_that_is_reported_rarely_is_announced_once(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,
    serve,
    missing: bool,
) -> None:
    """Between the limits to begin and to end it goes on, over the gaps too."""
    await start_humid(hass, serve)

    for humidity in (62, 57, 63, 58, 56, 61):
        await report_climate(hass, humidity)
        assert state(hass).state == "ventilate"
        if missing:
            await report_climate(hass, "unavailable")
        await silence(hass, recorded_time, 20)
        assert state(hass).state == ("no_action_needed" if missing else "ventilate")

    assert len(announcements(pushed)) == 1


# --- The heat outside -----------------------------------------------------------------


async def report_room(hass: HomeAssistant, value: float | str) -> None:
    """Let the room's temperature sensor report."""
    hass.states.async_set(
        TEMPERATURE, str(value), {"unit_of_measurement": "°C"}, force_update=True
    )
    await hass.async_block_till_done()


async def start_hot(
    hass: HomeAssistant, serve: Any, outside: float, room: float | str
) -> None:
    """Set up a home on a hot day, a phone and the automation, then cook."""
    serve(temperature=outside)
    await report_room(hass, room)
    await start(hass, indoor="10", **{CONF_INDOOR_TEMPERATURE: TEMPERATURE})
    await automate(hass, {**HOME, "phone": await add_phone(hass)})
    await set_indoor(hass, "40")


async def weather_becomes(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, serve: Any, outside: float
) -> None:
    """Let the next regular weather request find another temperature."""
    serve(temperature=outside)
    room = state(hass, TEMPERATURE).state
    for _ in range(4):
        await silence(hass, freezer, 10)
        await report_room(hass, room)
    assert state(hass).attributes["outdoor_temperature"] == outside


@pytest.mark.parametrize("every", [10, 20, 30, 60])
async def test_rare_reports_of_a_hot_room_are_one_recommendation(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,
    serve,
    every: int,
) -> None:
    """At 36 °C outside only a present reading of the room allows the advice."""
    await start_hot(hass, serve, outside=36, room=39)
    began = state(hass, FEEDBACK).attributes["recommended_at"]
    await tap(hass, button(announcements(pushed)[0]))

    for _ in range(120 // every):
        await silence(hass, recorded_time, every)
        silent = "ventilate" if every <= 15 else "no_recommendation"
        assert state(hass).state == silent
        await report_room(hass, 39)
        assert state(hass).state == "ventilate"

    assert state(hass, FEEDBACK).attributes["recommended_at"] == began
    assert len(announcements(pushed)) == 1
    assert state(hass, RATINGS).state == "1"


async def test_silent_sensor_announces_nothing_while_the_heat_is_known(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed, serve
) -> None:
    await start_hot(hass, serve, outside=33, room=25)
    assert state(hass).state == "no_recommendation"

    await report_room(hass, "unavailable")
    assert state(hass).state == "no_recommendation"
    await silence(hass, recorded_time, 115)
    assert state(hass).state == "no_recommendation"
    await report_room(hass, 25)

    assert pushed.all == [] or announcements(pushed) == []


async def test_notification_says_that_the_room_could_not_be_checked(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed, serve
) -> None:
    await start_hot(hass, serve, outside=33, room="unavailable")

    (sent,) = announcements(pushed)
    assert sent["title"] == "Ventilate now"
    assert sent["message"] == "Indoors: PM2.5 40 μg/m³ · Temp. unknown"
    began = state(hass, FEEDBACK).attributes["recommended_at"]
    await tap(hass, button(sent))

    # A room that turns out to be nearly as hot changes the words only.
    await report_room(hass, 32)
    await silence(hass, recorded_time, 10)
    await report_room(hass, "unavailable")
    assert state(hass, FEEDBACK).attributes["recommended_at"] == began
    assert len(announcements(pushed)) == 1
    assert state(hass, RATINGS).state == "1"

    # One that turns out to be cool ends it.
    await report_room(hass, 25)
    assert state(hass).state == "no_recommendation"
    assert pushed.all[-1]["message"] == "clear_notification"
    assert state(hass, MINIMUM).state == "12.0"


async def test_temperatures_around_a_limit_are_announced_once(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed, serve
) -> None:
    await start_hot(hass, serve, outside=33, room=28.1)

    for room in (28, 27.6, 28.2, 27.1, 28.1):
        await report_room(hass, room)
        assert state(hass).state == "ventilate"
    assert len(announcements(pushed)) == 1

    # A cooled room ends it, and wandering below the limit does not renew it.
    for room in (27, 27.9, 27.2, 28):
        await report_room(hass, room)
        assert state(hass).state == "no_recommendation"
    assert len(announcements(pushed)) == 1
    assert pushed.all[-1]["message"] == "clear_notification"


async def test_cooler_evening_after_a_hot_day_is_announced(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed, serve
) -> None:
    await start_hot(hass, serve, outside=42, room=31)
    assert announcements(pushed) == []
    assert state(hass, FEEDBACK).state == "no_recommendation"

    await weather_becomes(hass, recorded_time, serve, 28)

    (sent,) = announcements(pushed)
    assert sent["message"] == "High indoor PM2.5 · 40 μg/m³"


async def test_recommendation_ended_by_the_heat_can_be_rated_once(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, pushed: Pushed, serve
) -> None:
    await start_hot(hass, serve, outside=29, room=25)
    (sent,) = announcements(pushed)

    await weather_becomes(hass, recorded_time, serve, 34)
    assert state(hass).state == "no_recommendation"
    assert state(hass, RATINGS).state == "0"
    assert state(hass, MINIMUM).state == "12.0"

    await tap(hass, button(sent))
    await tap(hass, button(sent))
    assert state(hass, RATINGS).state == "1"


@pytest.mark.parametrize("rated", [0, 2])
@pytest.mark.parametrize("newer", [False, True])
async def test_tap_that_waits_in_the_queue_rates_what_was_tapped(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,
    serve,
    rated: int,
    newer: bool,
) -> None:
    """The message before it is sent slowly, and meanwhile the next one begins."""
    serve(temperature=12.5)
    await start_without_recommendation(hass)
    for _ in range(rated):
        await set_indoor(hass, "40")
        await tap(hass, button(announcements(pushed)[-1]))
        await set_indoor(hass, "10")
        await advance(hass, recorded_time, timedelta(minutes=1))
    await set_indoor(hass, "40")
    tapped = button(announcements(pushed)[-1])
    phone = hass.data["components"]["mobile_app.device_action"]
    send, line = phone.async_call_action_from_config, asyncio.Event()

    async def slowly(*args: Any) -> None:
        await line.wait()
        await send(*args)

    async def happens() -> None:
        for _ in range(60):
            await asyncio.sleep(0)

    with patch.object(phone, "async_call_action_from_config", slowly):
        hass.states.async_set(INDOOR, "10", PM25_ATTRIBUTES)
        await happens()
        hass.bus.async_fire("mobile_app_notification_action", {"action": tapped})
        await happens()
        recorded_time.tick(timedelta(seconds=5))
        if newer:
            hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
            await happens()
        line.set()
        await hass.async_block_till_done()

    found = tuple(state(hass, name).state for name in (RATINGS, MINIMUM, FEEDBACK))
    if newer:
        assert found == (str(rated), "12.0", "active")
        # The newer one is rated by its own notification.
        await tap(hass, button(announcements(pushed)[-1]))
        found = tuple(state(hass, name).state for name in (RATINGS, MINIMUM, FEEDBACK))
    expected = ("0", "13.0") if rated == 2 else (str(rated + 1), "12.0")
    assert found == (*expected, "already_rated")


async def test_notification_never_presses_the_button(
    hass: HomeAssistant, pushed: Pushed
) -> None:
    """Not even when the action is not there, as with an older SkyLuma."""
    await start_without_recommendation(hass)
    await set_indoor(hass, "40")
    hass.services.async_remove(DOMAIN, "rate_too_cold")

    await tap(hass, button(announcements(pushed)[0]))

    assert state(hass, RATINGS).state == "0"
    assert state(hass, FEEDBACK).state == "active"


# --- In other languages ------------------------------------------------------------


@pytest.mark.parametrize("language", [*LANGUAGES, "pt-BR", "nn"])
async def test_notification_is_in_the_language_of_the_texts(
    hass: HomeAssistant, pushed: Pushed, language: str
) -> None:
    """The entities were set up in English, so their IDs are the usual ones."""
    await start_without_recommendation(hass)
    await hass.config.async_update(language=language)
    await hass.async_block_till_done()
    await set_indoor(hass, "40")

    words = blueprint_words("ventilation_recommendation")[spoken(language)]
    (sent,) = pushed.all
    assert sent["title"] == words["title"]
    assert sent["message"] == state(hass, RECOMMENDATION).attributes["summary"]
    (action,) = sent["data"]["actions"]
    assert action["title"] == words["too_cold"]

    await tap(hass, action["action"])
    assert state(hass, RATINGS).state == "1"


@pytest.mark.parametrize("language", LANGUAGES)
async def test_warning_is_in_the_language_of_the_texts(
    hass: HomeAssistant, pushed: Pushed, outdoors, language: str
) -> None:
    outdoors(icon="95")
    await start_without_recommendation(hass, outdoors=CONDITIONS)
    await hass.config.async_update(language=language)
    await hass.async_block_till_done()
    await set_indoor(hass, "40")

    words = blueprint_words("ventilation_recommendation")[language]
    (sent,) = pushed.all
    assert sent["title"] == words["caution"]
    first, _, _ = sent["message"].partition("\n")
    assert first.startswith(f"{words['outdoors']} ")
    assert first.endswith(f" · {state(hass, CONDITIONS).attributes['summary']}")
    assert "Unfavourable" not in first


@pytest.mark.parametrize("told", UNKNOWN_LANGUAGES)
@pytest.mark.parametrize("warned", [False, True])
async def test_words_are_english_where_the_language_is_not_known(
    hass: HomeAssistant,
    pushed: Pushed,
    outdoors,
    tell_language,
    told: dict[str, Any],
    warned: bool,
) -> None:
    tell_language(**told)
    if warned:
        outdoors(icon="95")
    await start_without_recommendation(hass, outdoors=CONDITIONS)
    for entity_id in (RECOMMENDATION, CONDITIONS):
        attributes = state(hass, entity_id).attributes
        assert {k: v for k, v in attributes.items() if k == "text_language"} == told

    title, message = await announced(hass, pushed)

    warning = "Outdoors now: Unfavourable · Thunder this hour\n" if warned else ""
    assert title == ("Ventilate with caution" if warned else USUAL[0])
    assert message == warning + USUAL[1]
    (action,) = pushed.all[0]["data"]["actions"]
    assert action["title"] == "Too cold"
    await tap(hass, action["action"])
    assert state(hass, RATINGS).state == "1"
