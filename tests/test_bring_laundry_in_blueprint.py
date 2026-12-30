"""Tests for the notification to bring the laundry in: when it comes, and how often.

The real blueprint, the real sensor and toggle, and the stand-in phone of
`test_blueprint.py`. The home is in Belgium, on Monday 28 December 2026.
"""

from collections.abc import AsyncGenerator
from datetime import timedelta
from typing import Any
from unittest.mock import PropertyMock, patch
from zoneinfo import ZoneInfo

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.blueprint.models import DomainBlueprints
from homeassistant.core import CoreState, HomeAssistant, State
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant.common import mock_restore_cache
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import DOMAIN
from custom_components.skyluma.languages import LANGUAGES, spoken

from .conftest import UNKNOWN_LANGUAGES, blueprint_words, setup_integration
from .test_blueprint import BLUEPRINTS, Pushed, add_phone, stand_in_phones, tap
from .test_good_times_blueprint import CLEAR, MONDAY, Days, Sky, make_entry
from .test_laundry_sensor import LAUNDRY

OUTSIDE = "input_boolean.laundry_outside"
TAG = f"skyluma_laundry_{OUTSIDE}"
ACTION = f"SKYLUMA_LAUNDRY_IN_{OUTSIDE}"
AUTOMATION = "automation.laundry_0"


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


@pytest.fixture
def pushed(hass: HomeAssistant) -> Pushed:
    """Return what the phones are sent."""
    return stand_in_phones(hass)


@pytest.fixture
def days(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
) -> Days:
    """Return the clock of the test."""
    return Days(hass, freezer, aioclient_mock)


@pytest.fixture(autouse=True)
async def no_timer_left(hass: HomeAssistant) -> AsyncGenerator[None]:
    """Turn the automations off at the end: they look at the clock every minute."""
    yield
    if hass.states.async_entity_ids("automation"):
        await hass.services.async_call(
            "automation", "turn_off", {"entity_id": "all"}, blocking=True
        )


async def automate(hass: HomeAssistant, *phones: str, **given: Any) -> None:
    """Create the toggle, and one automation from the blueprint for each phone."""
    assert await async_setup_component(
        hass, "input_boolean", {"input_boolean": {"laundry_outside": None}}
    )
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": [
                {
                    "id": f"laundry_{number}",
                    "alias": f"Laundry {number}",
                    "use_blueprint": {
                        "path": "skyluma/bring_laundry_in.yaml",
                        "input": {
                            "laundry": LAUNDRY,
                            "outside": OUTSIDE,
                            "phone": phone,
                            **given,
                        },
                    },
                }
                for number, phone in enumerate(phones)
            ]
        },
    )
    await hass.async_block_till_done()
    assert len(hass.states.async_entity_ids("automation")) == len(phones)


async def hang(hass: HomeAssistant, outside: bool = True) -> None:
    """Say that laundry was hung out, or brought in."""
    await hass.services.async_call(
        "input_boolean",
        "turn_on" if outside else "turn_off",
        {"entity_id": OUTSIDE},
        blocking=True,
    )
    await hass.async_block_till_done()


async def restart(
    hass: HomeAssistant, days: Days, toggle: str, last: str, clock: str = "13:10"
) -> Sky:
    """Start Home Assistant with rain from 14:00 and what it restores."""
    mock_restore_cache(
        hass,
        [State(OUTSIDE, toggle), State(AUTOMATION, "on", {"last_triggered": last})],
    )
    sky = await days.begin(days.at(clock), wet=[(MONDAY, 14, 17)])
    hass.set_state(CoreState.not_running)
    await automate(hass, await add_phone(hass))
    await hass.async_start()
    await hass.async_block_till_done()
    return sky


def warnings(pushed: Pushed) -> list[str]:
    """Return the messages that are no request to take one away."""
    return [sent["message"] for sent in pushed.all if sent["message"] != CLEAR]


async def begin(
    hass: HomeAssistant, days: Days, *wet: tuple[int, int], **given: Any
) -> Sky:
    """Start at 09:10 with rain in those hours of today, and laundry inside."""
    sky = await days.begin(days.at("09:10"), wet=[(MONDAY, *hours) for hours in wet])
    await automate(hass, await add_phone(hass), **given)
    return sky


# --- When it comes ----------------------------------------------------------------


async def test_an_hour_before_the_rain(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await begin(hass, days, (14, 17))
    await hang(hass)

    await days.until(days.at("12:59"))
    assert pushed.all == []
    await days.until(days.at("13:00"))

    (sent,) = pushed.all
    assert sent["title"] == "Bring the laundry in"
    assert sent["message"] == "Rain at 14:00 · 80%"
    assert sent["data"] == {
        "tag": TAG,
        "actions": [{"action": ACTION, "title": "It's in"}],
    }

    # The rain comes, lasts and ends, and the forecast is fetched many times.
    await days.until(days.at("20:00"))
    assert len(pushed.all) == 1


@pytest.mark.parametrize(("ahead", "clock"), [(15, "13:45"), (240, "10:00")])
async def test_as_long_before_as_chosen(
    hass: HomeAssistant, pushed: Pushed, days: Days, ahead: int, clock: str
) -> None:
    await begin(hass, days, (14, 17), ahead=ahead)
    await hang(hass)
    due = days.at(clock)

    await days.until(due - timedelta(minutes=1))
    assert pushed.all == []
    await days.until(due)
    assert warnings(pushed) == ["Rain at 14:00 · 80%"]


async def test_nothing_while_no_laundry_is_outside(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await begin(hass, days, (14, 17))
    await days.until(days.at("13:20"))
    assert pushed.all == []

    # Hung out in spite of it: told at once.
    await hang(hass)
    assert warnings(pushed) == ["Rain at 14:00 · 80%"]


async def test_nothing_on_a_dry_day_that_gets_dark(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await begin(hass, days)
    await hang(hass)
    await days.until(days.at("23:30"))
    assert pushed.all == []


async def test_new_forecast_with_rain_is_told_at_once_also_after_dark(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    sky = await begin(hass, days)
    await hang(hass)
    await days.until(days.at("21:35"))
    assert hass.states.get(LAUNDRY).attributes["current_conditions"] == "unfavourable"
    assert pushed.all == []

    sky.wet = [(MONDAY, 21, 24)]
    await days.until(days.at("22:15"))
    assert warnings(pushed) == ["Rain this hour · 80%"]


async def test_nothing_is_said_without_a_usable_forecast(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    sky = await begin(hass, days, (18, 20))
    await hang(hass)
    sky.fails = True
    await days.until(days.at("20:00"))
    assert pushed.all == []


# --- How often --------------------------------------------------------------------


async def test_wavering_forecast_and_next_shower_say_nothing_more(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    sky = await begin(hass, days, (14, 15), (16, 17))
    await hang(hass)
    await days.until(days.at("13:05"))
    assert len(pushed.all) == 1

    sky.wet = []
    await days.until(days.at("13:45"))
    assert hass.states.get(LAUNDRY).attributes["bring_in_before"] is None
    sky.wet = [(MONDAY, 14, 15), (MONDAY, 16, 17)]
    await days.until(days.at("16:50"))
    assert len(pushed.all) == 1


async def test_rain_much_later_is_told_again(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await begin(hass, days, (11, 12), (19, 20))
    await hang(hass)
    await days.until(days.at("20:30"))
    assert warnings(pushed) == ["Rain at 11:00 · 80%", "Rain at 19:00 · 80%"]


async def test_other_laundry_is_told_of_the_next_shower(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await begin(hass, days, (11, 12), (14, 15))
    await hang(hass)
    await days.until(days.at("10:30"))
    await hang(hass, outside=False)
    await days.until(days.at("12:10"))
    await hang(hass)
    await days.until(days.at("13:30"))
    assert warnings(pushed) == ["Rain at 11:00 · 80%", "Rain at 14:00 · 80%"]


async def test_reload_of_skyluma_does_not_repeat_it(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await begin(hass, days, (14, 17))
    await hang(hass)
    await days.until(days.at("13:10"))
    assert len(pushed.all) == 1

    (entry,) = hass.config_entries.async_entries(DOMAIN)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await days.until(days.at("13:40"))
    assert hass.states.get(LAUNDRY).attributes["bring_in_before"] is not None
    assert len(pushed.all) == 1


@pytest.mark.parametrize(
    "last",
    [
        # Told before the restart: told once more rather than perhaps never.
        "2026-12-28T12:00:00.200000+00:00",
        # It became due while Home Assistant was not running.
        "2026-12-27T12:00:00.200000+00:00",
    ],
)
async def test_restart_while_rain_is_near_tells_it_once(
    hass: HomeAssistant, pushed: Pushed, days: Days, last: str
) -> None:
    sky = await restart(hass, days, "on", last)
    (sent,) = pushed.all
    assert sent["message"] == "Rain at 14:00 · 80%"
    # The same tag, so it takes the place of one that is still on the phone.
    assert sent["data"]["tag"] == TAG

    # And a forecast that wavers afterwards repeats nothing.
    sky.wet = []
    await days.until(days.at("13:45"))
    sky.wet = [(MONDAY, 14, 17)]
    await days.until(days.at("15:00"))
    assert len(pushed.all) == 1


async def test_restart_after_other_laundry_was_hung_out(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    """The first load came in at 12:00 without a warning, and the next went out."""
    await restart(hass, days, "on", "2026-12-28T11:00:00.200000+00:00", "12:30")
    await days.until(days.at("12:59"))
    assert pushed.all == []
    await days.until(days.at("13:00"))
    assert warnings(pushed) == ["Rain at 14:00 · 80%"]


async def test_laundry_hung_out_right_after_a_restart_is_other_laundry(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    sky = await restart(hass, days, "off", "2026-12-28T12:00:00.200000+00:00")
    await days.until(days.at("13:10") + timedelta(seconds=30), after=2)
    assert pushed.all == []

    await hang(hass)
    assert warnings(pushed) == ["Rain at 14:00 · 80%"]

    # It is told once as well.
    sky.wet = []
    await days.until(days.at("13:45"))
    sky.wet = [(MONDAY, 14, 17)]
    await days.until(days.at("15:00"))
    assert len(warnings(pushed)) == 1


async def rearm(hass: HomeAssistant) -> None:
    """Turn the automation off and on again."""
    for action in ("turn_off", "turn_on"):
        await hass.services.async_call(
            "automation", action, {"entity_id": AUTOMATION}, blocking=True
        )
    await hass.async_block_till_done()


async def test_automation_that_is_armed_again_after_the_laundry_was_hung_out(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await begin(hass, days, (11, 12), (14, 15))
    await hang(hass)
    await days.until(days.at("12:10"))
    await hang(hass, outside=False)
    await days.until(days.at("12:15"))
    await hang(hass)
    await rearm(hass)
    await days.until(days.at("13:30"))
    assert warnings(pushed) == ["Rain at 11:00 · 80%", "Rain at 14:00 · 80%"]

    # Armed once more: this laundry was told of.
    await rearm(hass)
    await days.until(days.at("15:30"))
    assert len(warnings(pushed)) == 2


async def test_toggle_turned_off_and_on_tells_what_an_automation_armed_late_missed(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await begin(hass, days, (14, 17))
    await hass.services.async_call(
        "automation", "turn_off", {"entity_id": AUTOMATION}, blocking=True
    )
    await hang(hass)
    await days.until(days.at("13:10"))
    await hass.services.async_call(
        "automation", "turn_on", {"entity_id": AUTOMATION}, blocking=True
    )
    await days.until(days.at("13:20"))
    assert pushed.all == []

    await hang(hass, outside=False)
    await days.until(days.at("13:21"))
    await hang(hass)
    assert warnings(pushed) == ["Rain at 14:00 · 80%"]


# --- The laundry is in --------------------------------------------------------------


async def test_button_turns_the_toggle_off_and_clears_every_phone(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await days.begin(days.at("13:10"), wet=[(MONDAY, 14, 17)])
    phones = [await add_phone(hass, name) for name in ("One", "Two")]
    await automate(hass, *phones)
    await hang(hass)
    assert [sent["phone"] for sent in pushed.all] == phones
    pushed.clear()

    await tap(hass, "SKYLUMA_TOO_COLD_button.other_1")
    await tap(hass, f"{ACTION}_2")
    assert hass.states.get(OUTSIDE).state == "on"

    await tap(hass, ACTION)
    assert hass.states.get(OUTSIDE).state == "off"
    assert sorted(sent["phone"] for sent in pushed.all) == sorted(phones)
    for sent in pushed.all:
        assert (sent["message"], sent["data"]) == (CLEAR, {"tag": TAG})
    await days.until(days.at("15:00"))
    assert warnings(pushed) == []


async def test_button_of_another_notification_does_not_count_as_a_run(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await begin(hass, days, (14, 17))
    await hang(hass)
    await days.until(days.at("12:50"))
    await tap(hass, "SKYLUMA_TOO_COLD_button.other_1")
    await days.until(days.at("13:10"))
    assert len(warnings(pushed)) == 1


async def test_run_by_hand_shows_what_it_looks_like(
    hass: HomeAssistant, pushed: Pushed, days: Days
) -> None:
    await begin(hass, days)
    await hass.services.async_call(
        "automation", "trigger", {"entity_id": AUTOMATION}, blocking=True
    )
    assert warnings(pushed) == ["Only a test: no rain is forecast."]


async def test_place_is_named_when_there_are_several(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    pushed: Pushed,
    days: Days,
) -> None:
    await begin(hass, days, (10, 12))
    url = "https://cabin.example"
    days.skies[url] = Sky(aioclient_mock, freezer, ZoneInfo("Europe/Brussels"))
    days.serve()
    await setup_integration(hass, make_entry("Cabin", url, 10.0))
    await hang(hass)
    (sent,) = pushed.all
    assert sent["title"] == "Bring the laundry in · Home"


@pytest.mark.parametrize("language", [*LANGUAGES, "pt-BR"])
async def test_notification_is_in_the_language_of_the_texts(
    hass: HomeAssistant, pushed: Pushed, days: Days, language: str
) -> None:
    await begin(hass, days, (14, 17))
    await hass.config.async_update(language=language)
    await hang(hass)
    await days.until(days.at("13:00"))

    words = blueprint_words("bring_laundry_in")[spoken(language)]
    (sent,) = pushed.all
    assert sent["title"] == words["title"]
    laundry = hass.states.get(LAUNDRY)
    assert laundry is not None
    assert sent["message"] == laundry.attributes["bring_in_summary"]
    assert "14:00" in sent["message"]
    assert "80" in sent["message"]
    (action,) = sent["data"]["actions"]
    assert action == {"action": ACTION, "title": words["done"]}


@pytest.mark.parametrize("told", UNKNOWN_LANGUAGES)
async def test_words_are_english_where_the_language_is_not_known(
    hass: HomeAssistant,
    pushed: Pushed,
    days: Days,
    tell_language,
    told: dict[str, Any],
) -> None:
    tell_language(**told)
    await begin(hass, days, (14, 17))
    laundry = hass.states.get(LAUNDRY)
    assert laundry is not None
    assert {
        key: value
        for key, value in laundry.attributes.items()
        if key == "text_language"
    } == told
    await hang(hass)
    await days.until(days.at("13:00"))

    (sent,) = pushed.all
    assert sent["title"] == "Bring the laundry in"
    assert sent["message"] == "Rain at 14:00 · 80%"
    (action,) = sent["data"]["actions"]
    assert action == {"action": ACTION, "title": "It's in"}


@pytest.mark.parametrize("told", UNKNOWN_LANGUAGES)
async def test_test_message_is_english_where_the_language_is_not_known(
    hass: HomeAssistant,
    pushed: Pushed,
    days: Days,
    tell_language,
    told: dict[str, Any],
) -> None:
    tell_language(**told)
    await begin(hass, days)
    await hass.services.async_call(
        "automation", "trigger", {"entity_id": AUTOMATION}, blocking=True
    )
    assert warnings(pushed) == ["Only a test: no rain is forecast."]
