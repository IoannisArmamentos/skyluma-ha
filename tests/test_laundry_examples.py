"""The automations of docs/laundry.md, run as written against the real sensor."""

from datetime import timedelta
import io
from pathlib import Path
import re
from typing import Any
from unittest.mock import PropertyMock, patch

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.blueprint.models import DomainBlueprints
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.setup import async_setup_component
from homeassistant.util import yaml as yaml_util
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_mock_service
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from .conftest import advance, setup_integration
from .test_laundry_sensor import LAUNDRY, RAIN, REFRESH, drying_weather
from .test_weather import NOW, START, Server, state
from .weather_data import HOUR

pytestmark = pytest.mark.usefixtures("recorded_time")

PAGE = Path(__file__).parents[1] / "docs" / "laundry.md"
OUTSIDE = "input_boolean.laundry_outside"


@pytest.fixture(autouse=True)
def blueprints(tmp_path: Path):
    """Keep the automation component from writing its examples into the tests."""
    with patch.object(
        DomainBlueprints,
        "blueprint_folder",
        new_callable=PropertyMock,
        return_value=tmp_path,
    ):
        yield


@pytest.fixture
def server(aioclient_mock: AiohttpClientMocker) -> Server:
    """Return a server with full answers."""
    return Server(aioclient_mock)


def example(alias: str) -> dict[str, Any]:
    """Return the automation of that name from the page."""
    blocks = re.findall(r"```yaml\n(.*?)```", PAGE.read_text(), re.DOTALL)
    found = [
        loaded
        for block in blocks
        if (loaded := yaml_util.parse_yaml(io.StringIO(block))).get("alias") == alias
    ]
    assert len(found) == 1
    return found[0]


async def automate(hass: HomeAssistant, alias: str) -> list[ServiceCall]:
    """Run that example and return what it sends."""
    sent = async_mock_service(hass, "notify", "notify")
    assert await async_setup_component(
        hass, "automation", {"automation": [example(alias)]}
    )
    await hass.async_block_till_done()
    assert len(hass.states.async_entity_ids("automation")) == 1
    return sent


def text(call: ServiceCall) -> str:
    """Return the message on one line."""
    return " ".join(call.data["message"].split())


async def test_take_the_laundry_in_once_for_each_turn_to_unfavourable(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    # Rain in the hour from 13:00 UTC, dry before and after.
    server.weather = drying_weather(h1=RAIN)
    server.serve()
    await setup_integration(hass, mock_config_entry)
    hass.states.async_set(OUTSIDE, "on")
    sent = await automate(hass, "Take the laundry in")
    assert state(hass, LAUNDRY).attributes["current_conditions"] == "favourable"
    assert sent == []

    # The wet hour begins.
    await advance(hass, recorded_time, START + HOUR + timedelta(seconds=2) - NOW)
    assert state(hass, LAUNDRY).attributes["current_conditions"] == "unfavourable"
    assert [text(call) for call in sent] == ["rain"]

    # A reload while it rains says nothing again.
    await hass.config_entries.async_reload(mock_config_entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert state(hass, LAUNDRY).attributes["current_conditions"] == "unfavourable"
    assert len(sent) == 1

    # It dries up, and a new forecast then puts rain into the present hour.
    await advance(hass, recorded_time, HOUR)
    assert state(hass, LAUNDRY).attributes["current_conditions"] == "favourable"
    server.weather = drying_weather(h2=RAIN)
    server.serve()
    await advance(hass, recorded_time, REFRESH)
    assert state(hass, LAUNDRY).attributes["current_conditions"] == "unfavourable"
    assert [text(call) for call in sent] == ["rain", "rain"]


async def test_take_the_laundry_in_is_silent_when_set_up_in_the_rain(
    hass: HomeAssistant, server: Server, mock_config_entry: MockConfigEntry
) -> None:
    hass.states.async_set(OUTSIDE, "on")
    sent = await automate(hass, "Take the laundry in")
    server.weather = drying_weather(h0=RAIN)
    server.serve()
    await setup_integration(hass, mock_config_entry)
    assert state(hass, LAUNDRY).attributes["current_conditions"] == "unfavourable"
    assert sent == []


async def test_morning_message_names_todays_time_beside_three_better_ones(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    # 07:18 where this Home Assistant is. Humid until the sun sets at the
    # location; the next two days hold three favourable times.
    await hass.config.async_set_time_zone("America/New_York")
    server.weather = drying_weather(
        **{f"h{index}": {"humidity": 70} for index in range(8)},
        h23={"precipitationAmount": 1.0},
    )
    server.serve()
    await setup_integration(hass, mock_config_entry)
    sent = await automate(hass, "Best time for laundry today")

    await advance(hass, recorded_time, timedelta(minutes=12))
    assert [text(call) for call in sent] == [
        "Hang it out between 07:00 and 14:00 (less favourable)."
    ]

    # Its daily timer would outlive the test.
    await hass.services.async_call(
        "automation", "turn_off", {"entity_id": "all"}, blocking=True
    )


async def test_laundry_can_go_out_when_it_becomes_favourable(
    hass: HomeAssistant,
    recorded_time: FrozenDateTimeFactory,
    server: Server,
    mock_config_entry: MockConfigEntry,
) -> None:
    # 14:18 where this Home Assistant is, as at the location.
    await hass.config.async_set_time_zone("Europe/Athens")
    server.weather = drying_weather(h0={"humidity": 70})
    server.serve()
    await setup_integration(hass, mock_config_entry)
    sent = await automate(hass, "Laundry can go out")
    assert state(hass, LAUNDRY).state == "less_favourable"

    await advance(hass, recorded_time, START + HOUR + timedelta(seconds=2) - NOW)
    assert state(hass, LAUNDRY).state == "favourable"
    assert [call.data["message"] for call in sent] == [
        state(hass, LAUNDRY).attributes["explanation"]
    ]
