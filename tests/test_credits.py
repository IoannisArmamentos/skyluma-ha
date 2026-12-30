"""The credit beside the native cards of the ready-made dashboard, as it is read.

The dashboard comes from the JavaScript a page runs, the entities from the
integration, and the text from Home Assistant's own templates, strict as in its
Markdown card. That card keeps an error to itself and stays empty.
"""

from collections.abc import Callable
from itertools import product
import json
import os
from pathlib import Path
import shutil
import subprocess
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import TemplateError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.event import (
    TrackTemplate,
    TrackTemplateResult,
    TrackTemplateResultInfo,
    async_track_template_result,
)
from homeassistant.helpers.template import Template
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.skyluma.const import DOMAIN
from custom_components.skyluma.coordinator import WEATHER_RETRY_INTERVAL

from .conftest import advance, setup_integration

NODE = shutil.which("node")
pytestmark = [
    pytest.mark.usefixtures("recorded_time"),
    pytest.mark.skipif(
        NODE is None and not os.environ.get("CI"), reason="Node is not installed"
    ),
]

OPTIONS = ("ventilation", "laundry", "riding")
EVERY_CHOICE = [
    dict(zip(OPTIONS, shown, strict=True)) for shown in product((True, False), repeat=3)
]
NOTHING = dict.fromkeys(OPTIONS, False)
WEATHER = (
    "Weather data by Open-Meteo.com (CC BY 4.0), adapted by SkyLuma. "
    "UV index from CAMS by Open-Meteo.com (CC BY 4.0), adapted by SkyLuma."
)
AIR = (
    "Air quality, UV and pollen forecast from CAMS by Open-Meteo.com (CC BY 4.0), "
    "adapted by SkyLuma."
)
OPEN_WEATHER = WEATHER.replace(
    "Weather data by Open-Meteo.com (CC BY 4.0), adapted by SkyLuma.",
    "Weather data by OpenWeather, provided through SkyLuma.",
)
LINKS = (
    "[Open-Meteo](https://open-meteo.com/) · "
    "[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)"
)
OPEN_WEATHER_LINKS = (
    "[OpenWeather](https://openweathermap.org/) · "
    "[ODbL](https://opendatacommons.org/licenses/odbl/)\n\n"
    '<img src="/skyluma_card/openweather-logo.png" width="91" height="40" alt="">'
)


def with_links(said: str) -> str:
    """Add what each provider that is named asks for, and nothing of another."""
    links = [LINKS] if "Open-Meteo" in said else []
    if "OpenWeather" in said:
        links.append(OPEN_WEATHER_LINKS)
    return f"{said} {' · '.join(links)}" if said else ""


def credit_cards(
    hass: HomeAssistant, configs: list[dict[str, bool]]
) -> list[dict[str, Any]]:
    """Return the credit card a page makes for each configuration."""
    entities = er.async_get(hass).entities.values()
    page = {
        "entities": {
            entry.entity_id: {
                "entity_id": entry.entity_id,
                "platform": entry.platform,
                "device_id": entry.device_id,
                "translation_key": entry.translation_key,
            }
            for entry in entities
            if entry.platform == DOMAIN and not entry.disabled
        },
        "devices": {
            device.id: {"name": device.name} for device in dr.async_get(hass).devices
        },
        "states": {
            state.entity_id: state.as_dict() for state in hass.states.async_all()
        },
        "user": {"is_admin": True},
        "config": {"state": "RUNNING"},
    }
    assert NODE is not None
    result = subprocess.run(  # noqa: S603 - a fixed command
        [NODE, str(Path(__file__).parent / "frontend" / "dashboard.mjs")],
        input=json.dumps({"hass": page, "configs": configs}, default=str),
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    found = []
    for dashboard in json.loads(result.stdout):
        cards = [
            card
            for section in dashboard["views"][0]["sections"]
            for card in section["cards"]
            if card["type"] == "markdown"
        ]
        # Once below the weather and once in a column of its own.
        assert len({card["content"] for card in cards}) == 1
        found.append({**cards[-1], "logo": dashboard["logo"]})
    return found


class OpenCard:
    """A Markdown card on a page that stays open."""

    def __init__(self, hass: HomeAssistant, card: dict[str, Any]) -> None:
        """Follow the template as the card's `render_template` command does."""
        self._hass = hass
        self._card = card
        self.results: list[Any] = []
        self._info: TrackTemplateResultInfo = async_track_template_result(
            hass,
            [TrackTemplate(Template(card["content"], hass), None)],
            self._changed,
            strict=True,
        )
        self._info.async_refresh()

    @callback
    def _changed(
        self,
        _event: Event[EventStateChangedData] | None,
        updates: list[TrackTemplateResult],
    ) -> None:
        self.results.append(updates[-1].result)

    @property
    def text(self) -> str:
        """Return what can be read, nothing while the card is hidden."""
        errors = [one for one in self.results if isinstance(one, TemplateError)]
        assert not errors
        # `show_empty: false` would take the empty card off the page for good.
        assert self._card["text_only"] is True
        assert "show_empty" not in self._card
        for condition in self._card.get("visibility", []):
            if condition["condition"] == "state":
                state = self._hass.states.get(condition["entity"])
                assert state is not None
                if state.state not in condition["state"]:
                    return ""
        return str(self.results[-1])

    def close(self) -> None:
        """Leave the page."""
        self._info.async_remove()


def expected(shown: dict[str, bool], *, weather: str, air: bool) -> str:
    """Return the credit for what is on the page and not named by the card.

    Ventilation names each source it has a value from, laundry and riding the
    weather, and riding the air too, but only while there is weather.
    """
    said = []
    if weather and not any(shown.values()):
        said.append(weather)
    if air and not shown["ventilation"] and not (shown["riding"] and weather):
        said.append(AIR)
    return with_links(" ".join(said))


@pytest.fixture(params=["openmeteo", "openweather"])
def weather_credit(
    request: pytest.FixtureRequest, weather_response: dict[str, Any]
) -> str:
    """Have the server use this provider, and return how it is credited."""
    if request.param == "openmeteo":
        return WEATHER
    weather_response["provider"] = "openweather"
    for entry in (weather_response["current"], *weather_response["hourly"]):
        entry.update(icon="01d", conditionId=800)
    return OPEN_WEATHER


@pytest.mark.parametrize(
    ("weather", "air"),
    [(True, True), (True, False), (False, True)],
    ids=["both", "no air", "no weather"],
)
async def test_what_is_shown_is_credited_once(
    hass: HomeAssistant,
    freezer: FrozenDateTimeFactory,
    mock_config_entry: MockConfigEntry,
    serve: Callable[..., None],
    weather_credit: str,
    weather: bool,
    air: bool,
) -> None:
    """Every choice of advice, while a source is missing and after its return."""
    serve(outdoor_pm25=8.0 if air else None, temperature=18.0 if weather else None)
    await setup_integration(hass, mock_config_entry)
    cards = [OpenCard(hass, card) for card in credit_cards(hass, EVERY_CHOICE)]
    source = weather_credit if air else weather_credit.partition(" UV index")[0]
    source = source if weather else ""
    for shown, card in zip(EVERY_CHOICE, cards, strict=True):
        assert card.text == expected(shown, weather=source, air=air), shown

    # The page stays open while the sources answer again.
    serve()
    await advance(hass, freezer, WEATHER_RETRY_INTERVAL * 1.05)
    for shown, card in zip(EVERY_CHOICE, cards, strict=True):
        assert card.text == expected(shown, weather=weather_credit, air=True), shown
        card.close()


async def test_a_source_that_is_lost_takes_only_its_own_credit(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    serve: Callable[..., None],
    weather_credit: str,
) -> None:
    serve()
    await setup_integration(hass, mock_config_entry)
    cards = [OpenCard(hass, card) for card in credit_cards(hass, EVERY_CHOICE)]
    card = cards[EVERY_CHOICE.index(NOTHING)]
    before = {state.entity_id: state for state in hass.states.async_all()}

    async def switch(*, weather: bool, air: bool) -> str:
        for entity_id, state in before.items():
            up = weather if entity_id.startswith("weather.") else air
            # An unavailable entity keeps its attribution, but shows nothing.
            hass.states.async_set(
                entity_id, state.state if up else STATE_UNAVAILABLE, state.attributes
            )
        await hass.async_block_till_done()
        return card.text

    assert card.text == with_links(f"{weather_credit} {AIR}")
    assert await switch(weather=False, air=True) == with_links(AIR)
    assert await switch(weather=False, air=False) == ""
    assert [one.text for one in cards] == [""] * len(cards)
    assert await switch(weather=True, air=False) == with_links(weather_credit)
    both = with_links(f"{weather_credit} {AIR}")
    assert await switch(weather=True, air=True) == both
    for one in cards:
        one.close()


async def test_weather_with_an_unknown_condition_is_credited(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    serve: Callable[..., None],
    weather_credit: str,
) -> None:
    """The weather card then shows the temperature and the forecast all the same."""
    serve()
    await setup_integration(hass, mock_config_entry)
    card = OpenCard(hass, credit_cards(hass, [NOTHING])[0])
    (weather,) = hass.states.async_all("weather")

    hass.states.async_set(weather.entity_id, STATE_UNKNOWN, weather.attributes)
    await hass.async_block_till_done()

    assert card.text == with_links(f"{weather_credit} {AIR}")
    card.close()


async def test_the_script_knows_when_the_logo_is_shown(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    serve: Callable[..., None],
    weather_credit: str,
) -> None:
    """By it the page decides on another theme, so it must agree with the text."""
    serve()
    await setup_integration(hass, mock_config_entry)
    (weather,) = hass.states.async_all("weather")
    (advice,) = [
        state
        for state in hass.states.async_all("sensor")
        if state.entity_id.endswith("ventilation_recommendation")
    ]
    nothing = {**advice.attributes, "outdoor_temperature": None}
    seen = set()
    for condition, attributes in product(
        (weather.state, STATE_UNKNOWN, STATE_UNAVAILABLE),
        (
            advice.attributes,
            {**nothing, "outdoor_temperature_status": "stale"},
            {**nothing, "outdoor_temperature_status": "missing"},
        ),
    ):
        hass.states.async_set(weather.entity_id, condition, weather.attributes)
        hass.states.async_set(advice.entity_id, advice.state, attributes)
        await hass.async_block_till_done()
        for shown, card in zip(
            EVERY_CHOICE, credit_cards(hass, EVERY_CHOICE), strict=True
        ):
            page = OpenCard(hass, card)
            assert ("<img" in page.text) is card["logo"], (shown, condition)
            seen.add(card["logo"])
            page.close()
    assert seen == ({True, False} if weather_credit == OPEN_WEATHER else {False})
