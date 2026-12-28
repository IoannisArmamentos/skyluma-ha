"""The automations of docs/motorcycle.md, run as written against the real sensor."""

from datetime import timedelta
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant.common import MockConfigEntry

from . import test_laundry_examples as examples
from .conftest import advance, setup_integration
from .test_laundry_examples import automate, blueprints, server  # noqa: F401
from .test_motorcycle_sensor import RIDING, riding_weather, serve
from .test_weather import NOW, START, Server, state
from .weather_data import HOUR

pytestmark = pytest.mark.usefixtures("recorded_time")


@pytest.fixture(autouse=True)
def page(monkeypatch: pytest.MonkeyPatch) -> None:
    """Take the examples from the page about riding."""
    monkeypatch.setattr(examples, "PAGE", examples.PAGE.with_name("motorcycle.md"))


@pytest.mark.parametrize(
    ("changed", "sent"),
    [
        (
            {"h0": {"temperature": 7.0}},
            [("Less favourable for riding", "Cold · 7 °C · Better from 15:00")],
        ),
        (
            {"h0": {"windGusts": 19.0}},
            [
                (
                    "Poor weather for riding",
                    "Strong gusts · 68 km/h · Good from 15:00",
                )
            ],
        ),
        (
            {"h0": {"windSpeed": None}},
            [("Riding weather unknown", "Wind data missing · Good from 15:00")],
        ),
        ({}, []),
    ],
)
async def test_before_work(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,  # noqa: F811
    mock_config_entry: MockConfigEntry,
    changed: dict[str, Any],
    sent: list[tuple[str, str]],
) -> None:
    # Monday 28 December, 07:05 where this Home Assistant is. The recorded day
    # is a Saturday, on which nothing is sent.
    await hass.config.async_set_time_zone("America/New_York")
    recorded_time.move_to(NOW - timedelta(minutes=13))
    await serve(server, riding_weather(**changed))
    await setup_integration(hass, mock_config_entry)
    calls = await automate(hass, "Riding weather before work")
    await advance(hass, recorded_time, timedelta(minutes=12))
    assert calls == []

    days = timedelta(days=2)
    moved = riding_weather(**changed)
    for hour in moved["hourly"]:
        hour["time"] = (
            hour["time"]
            .replace("2026-12-28", "2026-12-30")
            .replace("2026-12-27", "2026-12-29")
            .replace("2026-12-26", "2026-12-28")
        )
    for day in moved["daylight"]:
        for name in ("date", "sunrise", "sunset"):
            head, tail = day[name][:8], day[name][10:]
            day[name] = f"{head}{int(day[name][8:10]) + 2:02d}{tail}"
    await serve(server, moved)
    recorded_time.move_to(NOW + days - timedelta(minutes=13))
    await hass.config_entries.async_reload(mock_config_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    calls.clear()
    await advance(hass, recorded_time, timedelta(minutes=12))
    assert [(call.data["title"], call.data["message"]) for call in calls] == sent

    # Its daily timer would outlive the test.
    await hass.services.async_call(
        "automation", "turn_off", {"entity_id": "all"}, blocking=True
    )


async def test_when_it_turns_favourable(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,  # noqa: F811
    mock_config_entry: MockConfigEntry,
) -> None:
    await hass.config.async_set_time_zone("Europe/Athens")
    await serve(server, riding_weather(h0={"temperature": 7.0}))
    await setup_integration(hass, mock_config_entry)
    sent = await automate(hass, "Good weather for riding")
    assert state(hass, RIDING).state == "less_favourable"

    await advance(hass, recorded_time, START + HOUR + timedelta(seconds=2) - NOW)
    assert state(hass, RIDING).state == "favourable"
    assert [call.data["message"] for call in sent] == [
        "Dry · Gusts 22 km/h · Start by 16:00"
    ]
