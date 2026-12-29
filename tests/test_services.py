"""Tests for the action that rates one named recommendation."""

import asyncio
from datetime import datetime, timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.auth.permissions.const import POLICY_CONTROL
from homeassistant.const import ATTR_ENTITY_ID, CONF_LATITUDE, CONF_LONGITUDE, CONF_URL
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import (
    HomeAssistantError,
    ServiceValidationError,
    Unauthorized,
    UnknownUser,
)
import probatio
import pytest
from pytest_homeassistant.common import MockConfigEntry, MockUser

from custom_components.skyluma.const import CONF_INDOOR_PM25, DOMAIN
from custom_components.skyluma.store import AdaptationStore

from .conftest import URL, advance, setup_integration
from .test_feedback import (
    FEEDBACK,
    INDOOR,
    MINIMUM,
    RATINGS,
    RESET,
    TOO_COLD,
    new_recommendation,
    press,
    refused,
    set_indoor,
    start,
    state,
)

pytestmark = pytest.mark.usefixtures("recorded_time")

MINUTE = timedelta(minutes=1)


async def rate(
    hass: HomeAssistant,
    recommended_at: Any,
    entity_id: Any = TOO_COLD,
    context: Context | None = None,
    **extra: Any,
) -> None:
    await hass.services.async_call(
        DOMAIN,
        "rate_too_cold",
        {ATTR_ENTITY_ID: entity_id, "recommended_at": recommended_at, **extra},
        blocking=True,
        context=context,
    )
    await hass.async_block_till_done()


async def refusal(hass: HomeAssistant, recommended_at: Any, **given: Any) -> str | None:
    with pytest.raises(ServiceValidationError) as error:
        await rate(hass, recommended_at, **given)
    return error.value.translation_key


def shown(hass: HomeAssistant) -> str:
    """Return when the recommendation began, as a dashboard is told."""
    told: datetime = state(hass, FEEDBACK).attributes["recommended_at"]
    return told.isoformat()


def learned(hass: HomeAssistant) -> tuple[str, str, str]:
    """Return the ratings, the minimum and what can be rated."""
    return tuple(state(hass, name).state for name in (RATINGS, MINIMUM, FEEDBACK))  # type: ignore[return-value]


async def another(hass: HomeAssistant, freezer: FrozenDateTimeFactory) -> str:
    """Let another recommendation begin a minute later."""
    await advance(hass, freezer, MINUTE)
    await new_recommendation(hass)
    return shown(hass)


async def begin(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, serve: Any, rated: int = 0
) -> str:
    """Set up a home where this many recommendations were rated, and begin one."""
    serve(temperature=12.5)
    await start(hass, indoor="10")
    for _ in range(rated):
        await rate(hass, await another(hass, freezer))
    return await another(hass, freezer)


@pytest.mark.parametrize("ended", [False, True])
async def test_named_recommendation_is_rated_once(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve, ended: bool
) -> None:
    told = await begin(hass, recorded_time, serve)
    if ended:
        await set_indoor(hass, "10")
        await advance(hass, recorded_time, timedelta(minutes=30))
        await set_indoor(hass, "10")
        assert learned(hass) == ("0", "12.0", "previous")

    await rate(hass, told)

    assert learned(hass) == ("1", "12.0", "already_rated")
    assert await refusal(hass, told) == "feedback_already_rated"
    assert learned(hass) == ("1", "12.0", "already_rated")


async def test_same_moment_in_another_time_zone_is_the_same_recommendation(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    told = datetime.fromisoformat(await begin(hass, recorded_time, serve))

    await rate(hass, told.astimezone(tz=None).isoformat())

    assert state(hass, RATINGS).state == "1"


@pytest.mark.parametrize("rated", [0, 1, 2])
@pytest.mark.parametrize("seen_by_another", [False, True])
async def test_late_rating_leaves_the_newer_recommendation_alone(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    serve,
    rated: int,
    seen_by_another: bool,
) -> None:
    """Also when it would have been the third and have raised the minimum."""
    old = await begin(hass, recorded_time, serve, rated)
    if seen_by_another and rated < 2:
        await rate(hass, old)
        rated += 1
    new = await another(hass, recorded_time)
    before = learned(hass)
    assert before == (str(rated), "12.0", "active")

    for _ in range(3):
        assert await refusal(hass, old) == "feedback_superseded"
        assert learned(hass) == before
        assert shown(hass) == new

    await rate(hass, new)
    assert learned(hass) == (
        ("0", "13.0", "already_rated")
        if rated == 2
        else (str(rated + 1), "12.0", "already_rated")
    )


async def test_late_rating_does_not_undo_a_reset(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    old = await begin(hass, recorded_time, serve, rated=2)
    await rate(hass, old)
    assert learned(hass) == ("0", "13.0", "already_rated")
    await press(hass, RESET)

    assert await refusal(hass, old) == "feedback_already_rated"
    assert learned(hass) == ("0", "12.0", "already_rated")


async def test_third_rating_from_two_clients_at_once_counts_once(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    told = await begin(hass, recorded_time, serve, rated=2)

    results = await asyncio.gather(
        *(rate(hass, told) for _ in range(4)), press(hass), return_exceptions=True
    )

    refusals = [result for result in results if result is not None]
    assert len(refusals) == 4
    assert {error.translation_key for error in refusals} == {"feedback_already_rated"}
    assert learned(hass) == ("0", "13.0", "already_rated")


@pytest.mark.parametrize("rated", [0, 2])
async def test_recommendation_that_begins_while_a_rating_waits_is_not_rated(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    serve,
    monkeypatch: pytest.MonkeyPatch,
    rated: int,
) -> None:
    """The first rating is being saved, the second waits for its turn."""
    old = await begin(hass, recorded_time, serve, rated)
    saving, go_on = asyncio.Event(), asyncio.Event()
    save = AdaptationStore.async_save

    async def slowly(self: AdaptationStore, *args: Any, **kwargs: Any) -> bool:
        saving.set()
        await go_on.wait()
        return await save(self, *args, **kwargs)

    monkeypatch.setattr(AdaptationStore, "async_save", slowly)
    first = hass.async_create_task(rate(hass, old))
    for _ in range(50):
        await asyncio.sleep(0)
    assert saving.is_set()
    second = hass.async_create_task(rate(hass, old))
    recorded_time.tick(MINUTE)
    hass.states.async_set(INDOOR, "10", state(hass, INDOOR).attributes)
    hass.states.async_set(INDOOR, "40", state(hass, INDOOR).attributes)
    for _ in range(20):
        await asyncio.sleep(0)
    assert shown(hass) != old
    go_on.set()
    results = await asyncio.gather(first, second, return_exceptions=True)
    await hass.async_block_till_done()

    assert results[0] is None
    assert isinstance(results[1], ServiceValidationError)
    assert results[1].translation_key == "feedback_superseded"
    # What was rated counts, and the third raises the minimum.
    assert learned(hass)[:2] == (("0", "13.0") if rated == 2 else ("1", "12.0"))
    assert learned(hass)[2] == ("previous" if rated == 2 else "active")


async def test_rating_that_cannot_be_saved_is_told_and_not_counted(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    serve,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    told = await begin(hass, recorded_time, serve)

    async def fails(*_args: Any, **_kwargs: Any) -> bool:
        return False

    monkeypatch.setattr(AdaptationStore, "async_save", fails)
    with pytest.raises(HomeAssistantError) as error:
        await rate(hass, told)

    assert error.value.translation_key == "feedback_not_saved"
    assert learned(hass) == ("0", "12.0", "active")


async def test_named_recommendation_can_be_rated_after_a_restart(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    told = await begin(hass, recorded_time, serve)
    (entry,) = hass.config_entries.async_entries(DOMAIN)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    await rate(hass, told)

    assert learned(hass) == ("1", "12.0", "already_rated")


async def test_expired_recommendation_and_none_at_all(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    serve(temperature=12.5)
    await start(hass, indoor="10")
    never = "2026-12-26T12:00:00+00:00"
    assert await refusal(hass, never) == "feedback_no_recommendation"

    told = await another(hass, recorded_time)
    await set_indoor(hass, "10")
    await advance(hass, recorded_time, timedelta(minutes=61))
    assert await refusal(hass, told) == "feedback_expired"


# One location, and who may rate it


@pytest.mark.parametrize(
    "given",
    [
        {ATTR_ENTITY_ID: [TOO_COLD, RESET]},
        {ATTR_ENTITY_ID: []},
        {ATTR_ENTITY_ID: "all"},
        {ATTR_ENTITY_ID: TOO_COLD, "area_id": "home"},
        {"device_id": "home"},
        {},
        {ATTR_ENTITY_ID: TOO_COLD, "recommended_at": None},
        {ATTR_ENTITY_ID: TOO_COLD, "recommended_at": "soon"},
        # Without a UTC offset it is not known which moment is meant.
        {ATTR_ENTITY_ID: TOO_COLD, "recommended_at": "2026-12-26 12:19:41"},
    ],
)
async def test_call_that_is_not_clear_is_refused(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    serve,
    given: dict[str, Any],
) -> None:
    told = await begin(hass, recorded_time, serve)

    with pytest.raises(probatio.Invalid):
        await hass.services.async_call(
            DOMAIN, "rate_too_cold", {"recommended_at": told, **given}, blocking=True
        )
    assert learned(hass) == ("0", "12.0", "active")


@pytest.mark.parametrize("entity_id", [RESET, FEEDBACK, INDOOR, "button.nowhere"])
async def test_only_the_too_cold_button_names_a_location(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve, entity_id: str
) -> None:
    told = await begin(hass, recorded_time, serve)

    key = await refusal(hass, told, entity_id=entity_id)

    assert key == "not_a_too_cold_button"
    assert learned(hass) == ("0", "12.0", "active")


async def test_location_that_is_not_loaded_is_told(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    """Never a success that counted nothing."""
    told = await begin(hass, recorded_time, serve)
    (entry,) = hass.config_entries.async_entries(DOMAIN)
    assert await hass.config_entries.async_unload(entry.entry_id)

    assert await refusal(hass, told) == "service_config_entry_not_loaded"


async def test_other_location_keeps_its_own_recommendation(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    """Both can follow one sensor, and so begin at the same moment."""
    serve(temperature=12.5)
    await start(hass, indoor="10")
    cabin = MockConfigEntry(
        domain=DOMAIN,
        title="Cabin",
        data={CONF_URL: URL, CONF_LATITUDE: 45.0, CONF_LONGITUDE: 7.0},
        options={CONF_INDOOR_PM25: INDOOR},
    )
    await setup_integration(hass, cabin)
    told = await another(hass, recorded_time)

    await rate(hass, told)

    assert learned(hass) == ("1", "12.0", "already_rated")
    assert state(hass, FEEDBACK.replace("home", "cabin")).state == "active"


@pytest.mark.parametrize("allowed", [False, True])
async def test_rating_needs_the_permission_that_pressing_needs(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    serve,
    allowed: bool,
) -> None:
    told = await begin(hass, recorded_time, serve)
    user = MockUser(name="Guest").add_to_hass(hass)
    user.mock_policy(
        {
            "entities": {
                "entity_ids": {TOO_COLD: {"read": True, POLICY_CONTROL: allowed}}
            }
        }
    )
    context = Context(user_id=user.id)

    if not allowed:
        with pytest.raises(Unauthorized):
            await rate(hass, told, context=context)
        assert learned(hass) == ("0", "12.0", "active")
        with pytest.raises(UnknownUser):
            await rate(hass, told, context=Context(user_id="nobody"))
        return
    await rate(hass, told, context=context)
    assert learned(hass) == ("1", "12.0", "already_rated")


async def test_button_still_rates_whichever_is_the_latest(
    hass: HomeAssistant, recorded_time: FrozenDateTimeFactory, serve
) -> None:
    await begin(hass, recorded_time, serve)
    await another(hass, recorded_time)

    await press(hass)

    assert learned(hass) == ("1", "12.0", "already_rated")
    assert await refused(hass) == "feedback_already_rated"
