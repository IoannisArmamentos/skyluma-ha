"""Tests for telling one episode of bad air from the next.

A rating can raise the minimum and so end the very recommendation it was about.
Lowering the minimum again brings that one back, but never makes new smoke count
as the old. What reaches the phone is asked of the real blueprint.
"""

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
import pytest

from custom_components.skyluma.const import (
    CONF_INDOOR_PM25,
    CONF_MIN_OUTDOOR_TEMPERATURE,
    DOMAIN,
)

from .conftest import advance
from .test_blueprint import (  # noqa: F401
    HOME,
    Pushed,
    add_phone,
    announcements,
    automate,
    blueprints,
    button,
    pushed,
    report_climate,
    start_humid,
    tap,
)
from .test_feedback import (
    FEEDBACK,
    INDOOR,
    MINIMUM,
    RATINGS,
    RESET,
    press,
    rate_new_recommendations,
    set_indoor,
    start,
    state,
)

pytestmark = pytest.mark.usefixtures("recorded_time")

HIGH, CLEAN, GONE = "40", "8", "unavailable"


async def reload(hass: HomeAssistant) -> None:
    """Start the integration anew from what it stored, as after a restart."""
    (entry,) = hass.config_entries.async_entries(DOMAIN)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()


async def held_back_by_a_rating(hass: HomeAssistant, serve: Any, sent: Pushed) -> None:
    """Rate three recommendations, so that the third ends by its own rating."""
    serve(temperature=12.5)
    await start(hass, indoor="10")
    await automate(hass, {**HOME, "phone": await add_phone(hass)})
    await rate_new_recommendations(hass, 3)
    assert state(hass).state == "do_not_ventilate"
    assert state(hass, MINIMUM).state == "13.0"
    sent.clear()


@pytest.mark.parametrize("restarted", [False, True])
@pytest.mark.parametrize(
    ("readings", "new"),
    [
        pytest.param([CLEAN, HIGH], True, id="clean, then new smoke"),
        pytest.param([GONE, CLEAN, GONE, HIGH], True, id="clean between dropouts"),
        pytest.param([CLEAN, HIGH, GONE, HIGH], True, id="new smoke, then a dropout"),
        pytest.param([HIGH], False, id="smoke all along"),
        pytest.param(["26", "60", HIGH], False, id="smoke that varies"),
        pytest.param([GONE, HIGH], False, id="only a dropout"),
    ],
)
async def test_reset_tells_new_smoke_from_the_old(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
    readings: list[str],
    new: bool,
    restarted: bool,
) -> None:
    await held_back_by_a_rating(hass, serve, pushed)

    for reading in readings:
        await advance(hass, recorded_time, timedelta(minutes=5))
        await set_indoor(hass, reading)
    if restarted:
        await reload(hass)
    await press(hass, RESET)

    assert state(hass).state == "ventilate"
    assert state(hass, MINIMUM).state == "12.0"
    assert state(hass, RATINGS).state == "0"
    assert len(announcements(pushed)) == new
    assert state(hass, FEEDBACK).state == ("active" if new else "already_rated")
    if new:
        # One rating for the new one, whatever happens to be missing next.
        await tap(hass, button(announcements(pushed)[-1]))
        await set_indoor(hass, GONE)
        await set_indoor(hass, HIGH)
        await tap(hass, button(announcements(pushed)[-1]))
        assert state(hass, RATINGS).state == "1"
        assert len(announcements(pushed)) == 1


async def test_smoke_while_a_reading_is_missing_at_the_reset(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
) -> None:
    await held_back_by_a_rating(hass, serve, pushed)
    await set_indoor(hass, CLEAN)
    await set_indoor(hass, GONE)

    await press(hass, RESET)
    await advance(hass, recorded_time, timedelta(minutes=20))
    await set_indoor(hass, HIGH)

    assert state(hass, FEEDBACK).state == "active"
    assert len(announcements(pushed)) == 1


@pytest.mark.parametrize(
    ("clean_between", "feedback"), [(True, "active"), (False, "already_rated")]
)
async def test_lower_configured_minimum_tells_new_smoke_from_the_old(
    hass: HomeAssistant,
    pushed: Pushed,  # noqa: F811
    serve,
    clean_between: bool,
    feedback: str,
) -> None:
    await held_back_by_a_rating(hass, serve, pushed)
    if clean_between:
        await set_indoor(hass, CLEAN)
        await set_indoor(hass, HIGH)

    (entry,) = hass.config_entries.async_entries(DOMAIN)
    hass.config_entries.async_update_entry(
        entry, options={CONF_INDOOR_PM25: INDOOR, CONF_MIN_OUTDOOR_TEMPERATURE: 11.0}
    )
    await reload(hass)

    assert state(hass).state == "ventilate"
    assert state(hass, FEEDBACK).state == feedback


async def test_smoke_after_rated_advice_against_humidity_is_new(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    pushed: Pushed,  # noqa: F811
    serve,
) -> None:
    """High PM2.5 is a reason of its own, also when the minimum is lowered."""
    await start_humid(hass, serve)
    for _ in range(3):
        await report_climate(hass, 50)
        await report_climate(hass, 80)
        await press(hass)
    assert state(hass, MINIMUM).state == "13.0"
    # Colder than what was learned, at the next request for the weather.
    serve(temperature=12.5)
    await advance(hass, recorded_time, timedelta(minutes=30, seconds=2))
    await report_climate(hass, 80)
    assert state(hass).state == "do_not_ventilate"
    pushed.clear()

    await set_indoor(hass, HIGH)
    await press(hass, RESET)

    assert state(hass).state == "ventilate"
    assert state(hass, FEEDBACK).state == "active"
    (sent,) = announcements(pushed)
    assert sent["message"] == "High indoor PM2.5 · 40 μg/m³"
