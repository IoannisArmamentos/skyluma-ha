"""Tests for "too cold" feedback and the learned minimum temperature."""

import asyncio
from datetime import timedelta
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import (
    ATTR_ENTITY_ID,
    CONF_LATITUDE,
    CONF_LONGITUDE,
    CONF_URL,
    EVENT_HOMEASSISTANT_FINAL_WRITE,
)
from homeassistant.core import CoreState, HomeAssistant, State
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.helpers.event import async_track_state_report_event
from homeassistant.helpers.storage import Store
from homeassistant.setup import async_setup_component
from homeassistant.util.file import WriteError
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.const import (
    CONF_INDOOR_PM25,
    CONF_INDOOR_TEMPERATURE,
    CONF_MIN_OUTDOOR_TEMPERATURE,
    DOMAIN,
)
from custom_components.skyluma.diagnostics import async_get_config_entry_diagnostics

from .conftest import RECORDED_AT, URL, advance, make_entry, setup_integration
from .inventory import ENABLED_BY_DEFAULT

pytestmark = pytest.mark.usefixtures("recorded_time")

RECOMMENDATION = "sensor.skyluma_home_ventilation_recommendation"
MINIMUM = "sensor.skyluma_home_minimum_outdoor_temperature"
RATINGS = "sensor.skyluma_home_too_cold_ratings"
FEEDBACK = "sensor.skyluma_home_feedback"
TOO_COLD = "button.skyluma_home_too_cold"
RESET = "button.skyluma_home_reset_learned_temperature"
INDOOR = "sensor.living_room_pm25"
PM25_ATTRIBUTES = {"device_class": "pm25", "unit_of_measurement": "μg/m³"}


async def start(
    hass: HomeAssistant, indoor: str = "40", **options: Any
) -> MockConfigEntry:
    """Set up an entry that follows an indoor PM2.5 sensor, 40 μg/m³ by default."""
    hass.states.async_set(INDOOR, indoor, PM25_ATTRIBUTES)
    entry = make_entry({CONF_INDOOR_PM25: INDOOR, **options})
    await setup_integration(hass, entry)
    return entry


def state(hass: HomeAssistant, entity_id: str = RECOMMENDATION) -> State:
    found = hass.states.get(entity_id)
    assert found is not None
    return found


def overview(hass: HomeAssistant) -> tuple[str, str, str]:
    """Return the verdict, the minimum in use and the ratings counted."""
    return state(hass).state, state(hass, MINIMUM).state, state(hass, RATINGS).state


async def press(hass: HomeAssistant, entity_id: str = TOO_COLD) -> None:
    await hass.services.async_call(
        "button", "press", {ATTR_ENTITY_ID: entity_id}, blocking=True
    )
    await hass.async_block_till_done()


def overheated_room(hass: HomeAssistant) -> dict[str, Any]:
    """Return the option for a room at 50 °C: only then is 40 °C outside fine."""
    hass.states.async_set("sensor.attic", "50", {"unit_of_measurement": "°C"})
    return {CONF_INDOOR_TEMPERATURE: "sensor.attic"}


async def set_indoor(hass: HomeAssistant, value: str) -> None:
    hass.states.async_set(INDOOR, value, PM25_ATTRIBUTES)
    await hass.async_block_till_done()


async def new_recommendation(hass: HomeAssistant) -> None:
    """End the ventilation recommendation and bring about another one."""
    await set_indoor(hass, "10")
    assert state(hass).state == "no_action_needed"
    await set_indoor(hass, "40")


async def rate_new_recommendations(hass: HomeAssistant, count: int) -> None:
    for _ in range(count):
        await new_recommendation(hass)
        await press(hass)


async def refused(hass: HomeAssistant) -> str:
    """Press "Too cold" and return the reason it was refused for."""
    with pytest.raises(ServiceValidationError) as error:
        await press(hass)
    assert error.value.translation_domain == DOMAIN
    assert error.value.translation_key is not None
    return error.value.translation_key


async def test_t4_three_ratings_turn_the_recommendation_into_advice_against(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, serve
) -> None:
    """T4: indoor 40 μg/m³, outdoor 8 μg/m³, 12.5 °C, minimum 12 °C."""
    serve(outdoor_pm25=8, temperature=12.5)
    await start(hass)

    assert overview(hass) == ("ventilate", "12.0", "0")
    assert state(hass, MINIMUM).attributes["configured_minimum"] == 12.0
    assert state(hass, MINIMUM).attributes["learned_adjustment"] == 0.0
    requests = aioclient_mock.call_count

    await press(hass)
    assert overview(hass) == ("ventilate", "12.0", "1")
    await new_recommendation(hass)
    await press(hass)
    assert overview(hass) == ("ventilate", "12.0", "2")
    await new_recommendation(hass)
    await press(hass)

    # Same air, same temperature: only the learned minimum differs.
    assert overview(hass) == ("do_not_ventilate", "13.0", "0")
    recommendation = state(hass)
    assert recommendation.attributes["indoor_pm25"] == 40.0
    assert recommendation.attributes["outdoor_pm25"] == 8.0
    assert recommendation.attributes["outdoor_temperature"] == 12.5
    assert recommendation.attributes["min_outdoor_temperature"] == 13.0
    assert recommendation.attributes["reasons"] == ["outdoor_temperature_too_low"]
    assert recommendation.attributes["explanation"] == (
        "Avoid ventilating because of the low outdoor temperature: "
        "the outdoor temperature is estimated at 12.5 °C "
        "(below 13, raised from 12 by your feedback)."
    )
    minimum = state(hass, MINIMUM)
    assert minimum.attributes["configured_minimum"] == 12.0
    assert minimum.attributes["learned_adjustment"] == 1.0
    assert minimum.attributes["last_change_reason"] == "too_cold_feedback"
    assert minimum.attributes["last_change_from"] == 12.0
    assert minimum.attributes["last_change_to"] == 13.0
    assert minimum.attributes["last_change"] is not None
    # The new decision was made without asking SkyLuma again.
    assert aioclient_mock.call_count == requests

    await press(hass, RESET)

    assert overview(hass) == ("ventilate", "12.0", "0")
    assert state(hass, MINIMUM).attributes["last_change_reason"] == "reset"
    assert "feedback" not in state(hass).attributes["explanation"]
    assert aioclient_mock.call_count == requests
    # The advice that returns with the reset is the one already rated.
    assert state(hass, FEEDBACK).state == "already_rated"
    assert await refused(hass) == "feedback_already_rated"


async def test_one_and_two_ratings_do_not_adapt(hass: HomeAssistant, serve) -> None:
    serve(temperature=12.5)
    await start(hass)

    await press(hass)
    assert overview(hass) == ("ventilate", "12.0", "1")
    assert state(hass, RATINGS).attributes["ratings_needed"] == 3

    await new_recommendation(hass)
    await press(hass)
    assert overview(hass) == ("ventilate", "12.0", "2")
    assert state(hass, MINIMUM).attributes["last_change"] is None


async def test_same_recommendation_cannot_be_rated_twice(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    serve(temperature=12.5)
    await start(hass)
    await press(hass)
    assert state(hass, FEEDBACK).state == "already_rated"

    assert await refused(hass) == "feedback_already_rated"

    # Polls and repeated sensor reports are not new recommendations.
    for _ in range(3):
        recorded_time.tick(timedelta(minutes=5))
        hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES, force_update=True)
        await advance(hass, recorded_time, timedelta(minutes=5, seconds=1))
        hass.states.async_set(INDOOR, "41", PM25_ATTRIBUTES)
        await hass.async_block_till_done()
        assert state(hass).state == "ventilate"
        assert await refused(hass) == "feedback_already_rated"
    assert state(hass, RATINGS).state == "1"


async def test_presses_at_the_same_moment_count_once(
    hass: HomeAssistant, serve
) -> None:
    serve(temperature=12.5)
    await start(hass)

    results = await asyncio.gather(
        *(
            hass.services.async_call(
                "button", "press", {ATTR_ENTITY_ID: TOO_COLD}, blocking=True
            )
            for _ in range(5)
        ),
        return_exceptions=True,
    )
    await hass.async_block_till_done()

    assert results.count(None) == 1
    assert sum(isinstance(r, ServiceValidationError) for r in results) == 4
    assert state(hass, RATINGS).state == "1"


@pytest.mark.parametrize(
    ("indoor", "outdoor_pm25", "temperature", "verdict"),
    [
        ("40", 8.0, 5.0, "do_not_ventilate"),
        ("40", 55.0, 18.0, "do_not_ventilate"),
        ("10", 8.0, 18.0, "no_action_needed"),
        ("40", 20.0, 18.0, "no_recommendation"),
        ("unavailable", 8.0, 18.0, "insufficient_data"),
        ("40", None, 18.0, "insufficient_data"),
    ],
)
async def test_rating_is_refused_without_a_ventilation_recommendation(
    hass: HomeAssistant,
    serve,
    indoor: str,
    outdoor_pm25: float | None,
    temperature: float,
    verdict: str,
) -> None:
    serve(outdoor_pm25=outdoor_pm25, temperature=temperature)
    await start(hass, indoor)
    assert state(hass).state == verdict
    assert state(hass, FEEDBACK).state == "no_recommendation"
    assert state(hass, FEEDBACK).attributes["recommended_at"] is None

    assert await refused(hass) == "feedback_no_recommendation"

    assert state(hass, RATINGS).state == "0"


async def test_feedback_tells_current_from_previous_recommendation(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    serve(temperature=12.5)
    await start(hass)
    feedback = state(hass, FEEDBACK)
    assert feedback.state == "active"
    assert feedback.attributes["recommended_at"] == RECORDED_AT
    assert feedback.attributes["recommendation_ended_at"] is None
    assert feedback.attributes["can_be_rated_until"] is None

    recorded_time.tick(timedelta(minutes=5))
    await set_indoor(hass, "10")

    assert state(hass).state == "no_action_needed"
    feedback = state(hass, FEEDBACK)
    assert feedback.state == "previous"
    ended = RECORDED_AT + timedelta(minutes=5)
    assert feedback.attributes["recommended_at"] == RECORDED_AT
    assert feedback.attributes["recommendation_ended_at"] == ended
    assert feedback.attributes["can_be_rated_until"] == ended + timedelta(hours=1)

    await press(hass)

    feedback = state(hass, FEEDBACK)
    assert feedback.state == "already_rated"
    assert feedback.attributes["can_be_rated_until"] is None
    assert state(hass, RATINGS).state == "1"


async def test_ended_recommendation_can_be_rated_for_an_hour(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    serve(temperature=12.5)
    await start(hass)
    await set_indoor(hass, "10")

    # The entity says so by itself when the hour is over, without any report.
    await advance(hass, recorded_time, timedelta(minutes=59, seconds=58))
    assert state(hass, FEEDBACK).state == "previous"
    await advance(hass, recorded_time, timedelta(seconds=4))
    assert state(hass, FEEDBACK).state == "expired"
    assert state(hass, FEEDBACK).attributes["can_be_rated_until"] is None

    assert await refused(hass) == "feedback_expired"
    assert state(hass, RATINGS).state == "0"


async def test_brief_sensor_dropout_is_not_a_new_recommendation(
    hass: HomeAssistant, serve
) -> None:
    serve(temperature=12.5)
    await start(hass)
    await press(hass)

    await set_indoor(hass, "unavailable")
    assert state(hass).state == "insufficient_data"
    await set_indoor(hass, "40")

    assert state(hass).state == "ventilate"
    assert await refused(hass) == "feedback_already_rated"


async def test_several_adaptations(hass: HomeAssistant, serve) -> None:
    serve(temperature=18)
    await start(hass)

    await rate_new_recommendations(hass, 7)

    assert overview(hass) == ("ventilate", "14.0", "1")
    assert state(hass, MINIMUM).attributes["last_change_from"] == 13.0
    assert state(hass, MINIMUM).attributes["last_change_to"] == 14.0


async def test_minimum_is_not_raised_above_the_supported_range(
    hass: HomeAssistant, serve
) -> None:
    serve(temperature=40.5)
    await start(hass, **{CONF_MIN_OUTDOOR_TEMPERATURE: 39.5}, **overheated_room(hass))
    assert overview(hass) == ("ventilate", "39.5", "0")
    assert state(hass, FEEDBACK).state == "limit_reached"

    assert await refused(hass) == "feedback_limit_reached"

    assert overview(hass) == ("ventilate", "39.5", "0")


async def test_highest_step_inside_the_range_is_allowed(
    hass: HomeAssistant, serve
) -> None:
    serve(temperature=45)
    await start(hass, **{CONF_MIN_OUTDOOR_TEMPERATURE: 39.0}, **overheated_room(hass))

    await rate_new_recommendations(hass, 3)
    assert overview(hass) == ("ventilate", "40.0", "0")

    await new_recommendation(hass)
    assert await refused(hass) == "feedback_limit_reached"


async def test_what_was_learned_survives_reload_and_restart(
    hass: HomeAssistant, serve, storage: dict[str, Any]
) -> None:
    serve(temperature=18)
    entry = await start(hass)
    await rate_new_recommendations(hass, 4)
    assert overview(hass) == ("ventilate", "13.0", "1")

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert overview(hass) == ("ventilate", "13.0", "1")
    # The recommendation is the one that was rated before the reload.
    assert await refused(hass) == "feedback_already_rated"

    # What a restart reads back is what is stored.
    stored = storage[f"{DOMAIN}.{entry.entry_id}"]["data"]
    assert (stored["baseline"], stored["adjustment"], stored["ratings"]) == (
        12.0,
        1.0,
        1,
    )
    assert stored["last_rated"] == stored["recommendation"]["number"]
    assert len(stored["events"]) == 1
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert overview(hass) == ("ventilate", "13.0", "1")
    assert state(hass, MINIMUM).attributes["last_change_reason"] == "too_cold_feedback"


async def test_restart_while_sensors_load_is_not_a_new_recommendation(
    hass: HomeAssistant, serve
) -> None:
    """After a restart the indoor sensor appears a moment later than SkyLuma."""
    serve(temperature=18)
    entry = await start(hass)
    await press(hass)
    assert await hass.config_entries.async_unload(entry.entry_id)
    hass.states.async_remove(INDOOR)
    await hass.async_block_till_done()

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert state(hass).state == "insufficient_data"
    await set_indoor(hass, "40")

    assert state(hass).state == "ventilate"
    assert await refused(hass) == "feedback_already_rated"
    assert state(hass, RATINGS).state == "1"


async def test_entries_learn_independently(
    hass: HomeAssistant, serve, storage: dict[str, Any]
) -> None:
    serve(temperature=18)
    home = await start(hass)
    cabin = MockConfigEntry(
        domain=DOMAIN,
        title="Cabin",
        data={CONF_URL: URL, CONF_LATITUDE: 40.64, CONF_LONGITUDE: 22.94},
        options={CONF_INDOOR_PM25: INDOOR},
    )
    await setup_integration(hass, cabin)

    await rate_new_recommendations(hass, 3)
    await new_recommendation(hass)
    await press(hass, "button.skyluma_cabin_too_cold")

    assert overview(hass) == ("ventilate", "13.0", "0")
    assert state(hass, "sensor.skyluma_cabin_minimum_outdoor_temperature").state == (
        "12.0"
    )
    assert state(hass, "sensor.skyluma_cabin_too_cold_ratings").state == "1"
    assert storage[f"{DOMAIN}.{home.entry_id}"]["data"]["adjustment"] == 1.0
    assert storage[f"{DOMAIN}.{cabin.entry_id}"]["data"]["adjustment"] == 0.0

    await press(hass, "button.skyluma_cabin_reset_learned_temperature")

    assert state(hass, "sensor.skyluma_cabin_too_cold_ratings").state == "0"
    assert overview(hass) == ("ventilate", "13.0", "0")


async def test_changing_the_configured_minimum_discards_what_was_learned(
    hass: HomeAssistant, serve
) -> None:
    serve(temperature=18)
    entry = await start(hass)
    await rate_new_recommendations(hass, 4)
    assert overview(hass) == ("ventilate", "13.0", "1")

    hass.config_entries.async_update_entry(
        entry, options={**entry.options, CONF_MIN_OUTDOOR_TEMPERATURE: 10.0}
    )
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert overview(hass) == ("ventilate", "10.0", "0")
    minimum = state(hass, MINIMUM)
    assert minimum.attributes["configured_minimum"] == 10.0
    assert minimum.attributes["learned_adjustment"] == 0.0
    assert minimum.attributes["last_change_reason"] == "baseline_changed"
    assert minimum.attributes["last_change_from"] == 13.0
    assert minimum.attributes["last_change_to"] == 10.0


async def test_changing_other_options_keeps_what_was_learned(
    hass: HomeAssistant, serve
) -> None:
    serve(temperature=18)
    entry = await start(hass)
    await rate_new_recommendations(hass, 4)
    hass.states.async_set("sensor.bedroom_pm25", "40", PM25_ATTRIBUTES)

    hass.config_entries.async_update_entry(
        entry,
        options={
            CONF_INDOOR_PM25: "sensor.bedroom_pm25",
            CONF_MIN_OUTDOOR_TEMPERATURE: 12.0,
        },
    )
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert overview(hass) == ("ventilate", "13.0", "1")


async def test_reset_without_anything_learned(hass: HomeAssistant, serve) -> None:
    serve(temperature=18)
    await start(hass)

    await press(hass, RESET)

    assert overview(hass) == ("ventilate", "12.0", "0")
    assert state(hass, MINIMUM).attributes["last_change"] is None


async def test_removing_the_entry_deletes_what_was_learned(
    hass: HomeAssistant, serve, storage: dict[str, Any]
) -> None:
    serve(temperature=18)
    entry = await start(hass)
    await press(hass)
    assert f"{DOMAIN}.{entry.entry_id}" in storage

    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()

    assert f"{DOMAIN}.{entry.entry_id}" not in storage
    assert hass.states.get(TOO_COLD) is None


async def test_unloading_keeps_what_was_learned(
    hass: HomeAssistant, serve, storage: dict[str, Any]
) -> None:
    serve(temperature=18)
    entry = await start(hass)
    await press(hass)

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()

    assert storage[f"{DOMAIN}.{entry.entry_id}"]["data"]["ratings"] == 1
    assert state(hass, TOO_COLD).state == "unavailable"


async def test_feedback_entities(
    hass: HomeAssistant, entity_registry: er.EntityRegistry, serve
) -> None:
    serve(temperature=18)
    await start(hass)

    reset = entity_registry.async_get(RESET)
    assert reset is not None
    assert reset.entity_category == "config"
    assert reset.translation_key == "reset_adaptation"
    too_cold = entity_registry.async_get(TOO_COLD)
    assert too_cold is not None
    assert too_cold.entity_category is None
    assert state(hass, MINIMUM).attributes["unit_of_measurement"] == "°C"
    assert state(hass, MINIMUM).attributes["device_class"] == "temperature"


async def test_feedback_stays_inside_home_assistant(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    serve,
) -> None:
    serve(temperature=12.5)
    await start(hass)
    await rate_new_recommendations(hass, 3)
    await press(hass, RESET)
    # Ratings and the reset caused no request beyond the two of the setup.
    assert aioclient_mock.call_count == 2

    await advance(hass, recorded_time, timedelta(minutes=60, seconds=2))

    assert aioclient_mock.call_count == 4
    for method, url, data, headers in aioclient_mock.mock_calls:
        assert method == "GET"
        assert data is None
        assert dict(url.query) == {"latitude": "37.98", "longitude": "23.73"}
        assert "cold" not in f"{url} {dict(headers)}".lower()


async def test_reset_does_not_make_the_same_recommendation_rateable_again(
    hass: HomeAssistant, serve
) -> None:
    serve(temperature=18)
    await start(hass)
    await rate_new_recommendations(hass, 2)

    await press(hass, RESET)

    assert overview(hass) == ("ventilate", "12.0", "0")
    assert state(hass, FEEDBACK).state == "already_rated"
    assert await refused(hass) == "feedback_already_rated"

    await new_recommendation(hass)
    await press(hass)
    assert state(hass, RATINGS).state == "1"


def _stored(entry: MockConfigEntry, data: Any, version: int = 1) -> dict[str, Any]:
    return {
        "version": version,
        "minor_version": 1,
        "key": f"{DOMAIN}.{entry.entry_id}",
        "data": data,
    }


LEARNED = {
    "baseline": 12.0,
    "adjustment": 2.0,
    "ratings": 1,
    "last_rated": None,
    "recommendation": None,
    "events": [],
}


# What version 0.1.0 wrote after four rated recommendations. Kept as a literal:
# if reading it ever needs a change here, the stored format has changed and
# needs a migration.
WRITTEN_BY_0_1_0 = {
    "baseline": 12.0,
    "adjustment": 1.0,
    "ratings": 1,
    "last_rated": 4,
    "recommendation": {
        "number": 4,
        "started_at": "2026-12-20T18:00:00+00:00",
        "ended_at": "2026-12-20T18:30:00+00:00",
        "resumable": False,
    },
    "events": [
        {
            "at": "2026-12-20T15:05:00+00:00",
            "previous": 12.0,
            "new": 13.0,
            "reason": "too_cold_feedback",
        }
    ],
}


async def test_storage_written_by_the_first_release_is_read_unchanged(
    hass: HomeAssistant, serve, storage: dict[str, Any]
) -> None:
    serve(temperature=11)
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    entry = make_entry({CONF_INDOOR_PM25: INDOOR})
    key = f"{DOMAIN}.{entry.entry_id}"
    storage[key] = _stored(entry, WRITTEN_BY_0_1_0)

    await setup_integration(hass, entry)

    assert overview(hass) == ("do_not_ventilate", "13.0", "1")
    assert not ir.async_get(hass).issues
    assert f"{key}.damaged" not in storage
    assert storage[key] == _stored(entry, WRITTEN_BY_0_1_0)
    # A reload, as after changing a sensor, keeps it as well.
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert overview(hass) == ("do_not_ventilate", "13.0", "1")
    assert storage[key] == _stored(entry, WRITTEN_BY_0_1_0)


async def test_partly_damaged_storage_keeps_what_can_be_read(
    hass: HomeAssistant,
    serve,
    storage: dict[str, Any],
    caplog: pytest.LogCaptureFixture,
) -> None:
    serve(temperature=18)
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    entry = make_entry({CONF_INDOOR_PM25: INDOOR})
    damaged = {**LEARNED, "events": [{"at": "sometime"}], "recommendation": 5}
    storage[f"{DOMAIN}.{entry.entry_id}"] = _stored(entry, damaged)

    await setup_integration(hass, entry)

    assert entry.state is ConfigEntryState.LOADED
    assert overview(hass) == ("ventilate", "14.0", "1")
    assert "partly damaged" in caplog.text
    # The data as it was found is kept next to the repaired state.
    assert storage[f"{DOMAIN}.{entry.entry_id}.damaged"]["data"] == {"data": damaged}
    assert storage[f"{DOMAIN}.{entry.entry_id}"]["data"]["adjustment"] == 2.0
    await press(hass)
    assert state(hass, RATINGS).state == "2"

    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert not [key for key in storage if key.startswith(f"{DOMAIN}.")]


@pytest.mark.parametrize("stored", [["not", "a", "state"], {"adjustment": "a lot"}])
async def test_storage_without_anything_readable_starts_again(
    hass: HomeAssistant, serve, storage: dict[str, Any], stored: Any
) -> None:
    serve(temperature=18)
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    entry = make_entry({CONF_INDOOR_PM25: INDOOR})
    storage[f"{DOMAIN}.{entry.entry_id}"] = _stored(entry, stored)

    await setup_integration(hass, entry)

    assert overview(hass) == ("ventilate", "12.0", "0")
    assert storage[f"{DOMAIN}.{entry.entry_id}.damaged"]["data"] == {"data": stored}
    await press(hass)
    assert state(hass, RATINGS).state == "1"


async def test_storage_of_a_newer_version_is_left_untouched(
    hass: HomeAssistant,
    serve,
    storage: dict[str, Any],
    issue_registry: ir.IssueRegistry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """After a downgrade the newer file must survive until the user decides."""
    serve(temperature=18)
    hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES)
    entry = make_entry({CONF_INDOOR_PM25: INDOOR})
    key = f"{DOMAIN}.{entry.entry_id}"
    newer = _stored(entry, {"learned": "differently"}, version=2)
    storage[key] = dict(newer)

    await setup_integration(hass, entry)

    assert entry.state is ConfigEntryState.LOADED
    assert overview(hass) == ("ventilate", "12.0", "0")
    assert "could not be read and is left untouched" in caplog.text
    issue = issue_registry.async_get_issue(DOMAIN, f"feedback_storage_{entry.entry_id}")
    assert issue is not None
    assert issue.translation_key == "feedback_unreadable"
    assert issue.translation_placeholders == {"name": entry.title}

    # Feedback is refused instead of being counted without being saved, and
    # nothing that happens meanwhile writes over the file.
    with pytest.raises(HomeAssistantError) as error:
        await press(hass)
    assert error.value.translation_key == "feedback_not_saved"
    await new_recommendation(hass)
    assert state(hass, RATINGS).state == "0"
    assert storage[key] == newer

    # A reset is the decision to start again.
    await press(hass, RESET)

    assert storage[key]["version"] == 1
    assert issue_registry.async_get_issue(DOMAIN, issue.issue_id) is None
    await press(hass)
    assert state(hass, RATINGS).state == "1"
    assert storage[key]["data"]["ratings"] == 1


async def test_storage_that_cannot_be_read_is_left_untouched(
    hass: HomeAssistant, serve, issue_registry: ir.IssueRegistry
) -> None:
    serve(temperature=18)
    # Home Assistant's own files are read before, so that only SkyLuma's fails.
    assert await async_setup_component(hass, "frontend", {})
    with patch.object(Store, "async_load", side_effect=HomeAssistantError("no disk")):
        entry = await start(hass)

    assert entry.state is ConfigEntryState.LOADED
    assert overview(hass) == ("ventilate", "12.0", "0")
    assert issue_registry.async_get_issue(DOMAIN, f"feedback_storage_{entry.entry_id}")


async def test_rating_that_cannot_be_written_is_not_counted(
    hass: HomeAssistant,
    serve,
    storage: dict[str, Any],
    issue_registry: ir.IssueRegistry,
) -> None:
    """A failed write must not look like saved feedback."""
    serve(temperature=18)
    entry = await start(hass)
    await press(hass)
    await new_recommendation(hass)
    issue_id = f"feedback_storage_{entry.entry_id}"

    with (
        patch.object(Store, "_async_write_data", side_effect=WriteError("disk full")),
        pytest.raises(HomeAssistantError) as error,
    ):
        await press(hass)

    assert error.value.translation_domain == DOMAIN
    assert error.value.translation_key == "feedback_not_saved"
    assert state(hass, RATINGS).state == "1"
    assert state(hass, FEEDBACK).state == "active"
    assert storage[f"{DOMAIN}.{entry.entry_id}"]["data"]["ratings"] == 1
    issue = issue_registry.async_get_issue(DOMAIN, issue_id)
    assert issue is not None
    assert issue.translation_key == "feedback_not_saved"
    assert issue.severity is ir.IssueSeverity.WARNING

    # The same recommendation can be rated once writing works again.
    await press(hass)

    assert state(hass, RATINGS).state == "2"
    assert storage[f"{DOMAIN}.{entry.entry_id}"]["data"]["ratings"] == 2
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is None


async def test_reset_that_cannot_be_written_changes_nothing(
    hass: HomeAssistant, serve
) -> None:
    serve(temperature=18)
    await start(hass)
    await rate_new_recommendations(hass, 3)

    with (
        patch.object(Store, "_async_write_data", side_effect=WriteError("disk full")),
        pytest.raises(HomeAssistantError),
    ):
        await press(hass, RESET)

    assert overview(hass) == ("ventilate", "13.0", "0")


async def test_recommendation_that_cannot_be_written_raises_a_repair_notice(
    hass: HomeAssistant, serve, issue_registry: ir.IssueRegistry
) -> None:
    serve(temperature=18)
    entry = await start(hass)
    issue_id = f"feedback_storage_{entry.entry_id}"

    with patch.object(Store, "_async_write_data", side_effect=WriteError("disk full")):
        await set_indoor(hass, "10")
        await hass.async_block_till_done()

    assert issue_registry.async_get_issue(DOMAIN, issue_id) is not None

    await set_indoor(hass, "40")
    await hass.async_block_till_done()
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is None


async def test_removing_the_entry_removes_its_repair_notice(
    hass: HomeAssistant, serve, issue_registry: ir.IssueRegistry
) -> None:
    serve(temperature=18)
    # Home Assistant's own files are read before, so that only SkyLuma's fails.
    assert await async_setup_component(hass, "frontend", {})
    with patch.object(Store, "async_load", side_effect=HomeAssistantError("no disk")):
        entry = await start(hass)
    issue_id = f"feedback_storage_{entry.entry_id}"
    assert issue_registry.async_get_issue(DOMAIN, issue_id) is not None

    assert await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()

    assert issue_registry.async_get_issue(DOMAIN, issue_id) is None


async def test_rating_under_way_during_unload_changes_nothing_afterwards(
    hass: HomeAssistant, serve
) -> None:
    """A stopped entry must not write, decide or set timers any more."""
    serve(temperature=18)
    entry = await start(hass)
    context = entry.runtime_data.context
    release = asyncio.Event()
    original = Store.async_save

    async def slow_save(self: Store[Any], data: Any) -> None:
        await release.wait()
        await original(self, data)

    with patch.object(Store, "async_save", slow_save):
        pressing = hass.async_create_task(context.async_submit_too_cold())
        await asyncio.sleep(0)
        assert await hass.config_entries.async_unload(entry.entry_id)
        release.set()
        await pressing
        await hass.async_block_till_done()

    assert context.adaptation.ratings == 1
    assert context._cancel_timer is None
    # Nothing is written for an entry that is not loaded.
    with pytest.raises(HomeAssistantError):
        await context.async_reset_adaptation()


async def test_rating_while_home_assistant_stops_is_written_at_the_end(
    hass: HomeAssistant, serve, storage: dict[str, Any]
) -> None:
    serve(temperature=18)
    entry = await start(hass)
    hass.set_state(CoreState.stopping)

    await press(hass)

    assert state(hass, RATINGS).state == "1"
    hass.bus.async_fire(EVENT_HOMEASSISTANT_FINAL_WRITE)
    await hass.async_block_till_done()
    assert storage[f"{DOMAIN}.{entry.entry_id}"]["data"]["ratings"] == 1


async def test_rating_that_cannot_be_read_back_is_not_counted(
    hass: HomeAssistant, serve
) -> None:
    serve(temperature=18)
    await start(hass)

    with (
        patch.object(Store, "async_load", side_effect=HomeAssistantError("no disk")),
        pytest.raises(HomeAssistantError) as error,
    ):
        await press(hass)

    assert error.value.translation_key == "feedback_not_saved"
    assert state(hass, RATINGS).state == "0"


async def test_unchanged_reports_do_not_write_the_entities_again(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    """A sensor may repeat its value every second."""
    serve(temperature=18)
    await start(hass)
    own = [
        entity_id
        for entity_id in hass.states.async_entity_ids()
        if "skyluma_home" in entity_id
    ]
    written: list[str] = []
    stop = async_track_state_report_event(
        hass, own, lambda event: written.append(event.data["entity_id"])
    )

    for _ in range(5):
        recorded_time.tick(timedelta(seconds=1))
        hass.states.async_set(INDOOR, "40", PM25_ATTRIBUTES, force_update=True)
        await hass.async_block_till_done()

    stop()
    # The weather entity among them: no forecast changed either.
    assert len(own) == ENABLED_BY_DEFAULT
    assert "weather.skyluma_home" in own
    assert written == []

    await set_indoor(hass, "41")

    assert state(hass).attributes["indoor_pm25"] == 41.0


async def test_diagnostics_summarize_the_adaptation(hass: HomeAssistant, serve) -> None:
    serve(temperature=18)
    entry = await start(hass)
    await rate_new_recommendations(hass, 7)

    diagnostics = await async_get_config_entry_diagnostics(hass, entry)

    adaptation = diagnostics["adaptation"]
    last_change = adaptation.pop("last_change")
    feedback = adaptation.pop("feedback")
    assert adaptation == {
        "configured_minimum": 12.0,
        "learned_adjustment": 2.0,
        "effective_minimum": 14.0,
        "ratings": 1,
        "changes_logged": 2,
    }
    assert (last_change["previous"], last_change["new"], last_change["reason"]) == (
        13.0,
        14.0,
        "too_cold_feedback",
    )
    assert feedback["status"] == "already_rated"
    assert "living_room" not in str(diagnostics)


async def test_update_entity_asks_skyluma_again(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    serve,
) -> None:
    serve(outdoor_pm25=8, temperature=18)
    await start(hass)
    assert state(hass).state == "ventilate"
    assert await async_setup_component(hass, "homeassistant", {})
    serve(outdoor_pm25=8, temperature=5)
    recorded_time.tick(timedelta(seconds=31))

    await hass.services.async_call(
        "homeassistant",
        "update_entity",
        {ATTR_ENTITY_ID: RECOMMENDATION},
        blocking=True,
    )
    await hass.async_block_till_done()

    # The weather is asked for again. Air quality is not: SkyLuma keeps its
    # answer for 30 minutes, so asking sooner brings nothing new.
    assert state(hass).state == "do_not_ventilate"
    assert [url.path for _, url, _, _ in aioclient_mock.mock_calls] == ["/api/weather"]


async def test_update_entity_on_all_entities_is_one_fetch(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    aioclient_mock: AiohttpClientMocker,
    serve,
) -> None:
    """Naming every entity must not multiply the requests to SkyLuma."""
    serve(temperature=18)
    await start(hass)
    assert await async_setup_component(hass, "homeassistant", {})
    entity_ids = [
        entity_id
        for entity_id in hass.states.async_entity_ids()
        if "skyluma_home" in entity_id
    ]
    assert len(entity_ids) == ENABLED_BY_DEFAULT
    assert "weather.skyluma_home" in entity_ids
    aioclient_mock.mock_calls.clear()

    async def update() -> None:
        await hass.services.async_call(
            "homeassistant",
            "update_entity",
            {ATTR_ENTITY_ID: entity_ids},
            blocking=True,
        )
        await hass.async_block_till_done(wait_background_tasks=True)

    # Right after a fetch there is nothing new to ask for.
    await update()
    assert aioclient_mock.call_count == 0

    recorded_time.tick(timedelta(seconds=31))
    await update()
    # One request for the weather, however many entities.
    assert aioclient_mock.call_count == 1

    # Nor does anything follow later, and repeating it at once adds nothing.
    await update()
    await advance(hass, recorded_time, timedelta(seconds=20))
    assert aioclient_mock.call_count == 1

    # The regular updates go on from there.
    await advance(hass, recorded_time, timedelta(minutes=30))
    assert aioclient_mock.call_count == 2
