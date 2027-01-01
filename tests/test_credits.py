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
import re
import shutil
import subprocess
from typing import Any

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import TemplateError
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.helpers.condition import (
    async_from_config as async_condition_from_config,
    async_validate_condition_config,
)
from homeassistant.helpers.event import (
    TrackTemplate,
    TrackTemplateResult,
    TrackTemplateResultInfo,
    async_track_template_result,
)
from homeassistant.helpers.template import Template
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.skyluma.attribution import (
    Credit,
    environment_source,
    uv_source,
    weather_source,
)
from custom_components.skyluma.conditions import (
    OPEN_METEO,
    OPEN_WEATHER as PROVIDER_OPEN_WEATHER,
)
from custom_components.skyluma.const import DOMAIN
from custom_components.skyluma.coordinator import WEATHER_RETRY_INTERVAL
from custom_components.skyluma.languages import LANGUAGES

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
METEO = "[Open-Meteo.com](https://open-meteo.com/)"
CC_BY = "[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)"
CAMS = "[Copernicus CAMS](https://atmosphere.copernicus.eu/)"
WEATHER = f"Weather data by {METEO}, {CC_BY}"
OPEN_WEATHER = (
    "Weather data provided by [OpenWeather](https://openweathermap.org/), "
    "[ODbL](https://opendatacommons.org/licenses/odbl/)"
)
AIR = f"Air quality from {CAMS} by {METEO}, {CC_BY}"
# Open-Meteo has both: said once.
BOTH = f"Data by {METEO}, {CC_BY}\u00a0· Air quality from {CAMS}"
ADAPTED = "\u00a0· Adapted by SkyLuma"
LOGO = (
    '\n\n<img src="/skyluma_card/openweather-logo.png" width="91" height="40" alt="">'
)


def credit(weather: str, air: str, *, adapted: bool = True) -> str:
    """Return the credit for these sources, nothing without any."""
    if (weather, air) == (WEATHER, AIR):
        said = BOTH
    else:
        said = "\u00a0· ".join(one for one in (weather, air) if one)
    if not said:
        return ""
    logo = LOGO if weather == OPEN_WEATHER else ""
    return f"{said}{ADAPTED if adapted else ''}{logo}"


def dashboards(
    hass: HomeAssistant, configs: list[dict[str, bool]], language: str = "en"
) -> list[dict[str, Any]]:
    """Return the dashboard a page makes for each configuration."""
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
        "language": language,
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
    written: list[dict[str, Any]] = json.loads(result.stdout)
    return written


def credit_cards(
    hass: HomeAssistant, configs: list[dict[str, bool]], language: str = "en"
) -> list[dict[str, Any]]:
    """Return the credit card a page makes for each configuration."""
    found = []
    for dashboard in dashboards(hass, configs, language):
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
    named = air and not shown["ventilation"] and not (shown["riding"] and weather)
    return credit(weather if not any(shown.values()) else "", AIR if named else "")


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
    source = weather_credit if weather else ""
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

    assert card.text == credit(weather_credit, AIR)
    assert await switch(weather=False, air=True) == credit("", AIR)
    assert await switch(weather=False, air=False) == ""
    assert [one.text for one in cards] == [""] * len(cards)
    assert await switch(weather=True, air=False) == credit(weather_credit, "")
    both = credit(weather_credit, AIR)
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

    assert card.text == credit(weather_credit, AIR)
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


@pytest.mark.parametrize("language", ["en", *LANGUAGES])
@pytest.mark.parametrize("direct", [True, False])
@pytest.mark.parametrize(
    ("provider", "said"),
    [
        (OPEN_METEO, WEATHER),
        (PROVIDER_OPEN_WEATHER, OPEN_WEATHER),
        ("another", "Weather data provided through SkyLuma"),
    ],
)
async def test_the_provider_is_told_from_the_entities_in_every_language(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    serve: Callable[..., None],
    language: str,
    direct: bool,
    provider: str,
    said: str,
) -> None:
    """Home Assistant's language need not be that of the page, here English.

    Data that was not changed on the way does not get the notice that it was.
    """
    serve()
    await setup_integration(hass, mock_config_entry)
    (card,) = credit_cards(hass, [NOTHING])
    how = Credit(direct=direct, language=language)
    weather = f"{weather_source(provider, **how)}. {uv_source(**how)}."
    for state in hass.states.async_all():
        ours = weather if state.domain == "weather" else environment_source(**how)
        hass.states.async_set(
            state.entity_id, state.state, {**state.attributes, "attribution": ours}
        )

    page = OpenCard(hass, card)

    adapted = not direct or provider != OPEN_METEO
    assert page.text == credit(said, AIR, adapted=adapted)
    # No source is named twice.
    assert page.text.count(METEO) == page.text.count(CAMS) == 1
    page.close()


@pytest.mark.parametrize("language", LANGUAGES)
async def test_the_credit_is_in_the_language_of_the_user(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    serve: Callable[..., None],
    weather_credit: str,
    language: str,
) -> None:
    """The words stand in a template, which no quote or bracket may break."""
    serve()
    await setup_integration(hass, mock_config_entry)
    (english,) = credit_cards(hass, [NOTHING])
    (own,) = credit_cards(hass, [NOTHING], language)
    pages = [OpenCard(hass, card) for card in (english, own)]

    links = [re.findall(r"\[[^\]]+\]\([^)]+\)", page.text) for page in pages]
    assert sorted(links[0]) == sorted(links[1])
    assert pages[1].text.count("SkyLuma") == 1
    assert pages[0].text != pages[1].text
    for page in pages:
        page.close()


INDOOR = {"indoor_pm25": 38.0, "indoor_sensor_problem": None}
NO_INDOOR = {"indoor_pm25": None, "indoor_pm25_status": "missing"}


@pytest.mark.parametrize(
    "indoor",
    [
        INDOOR,
        {**NO_INDOOR, "indoor_sensor_problem": "not_configured"},
        {**NO_INDOOR, "indoor_sensor_problem": "too_old"},
        {**NO_INDOOR, "indoor_sensor_problem": None},
    ],
)
async def test_pm25_is_on_the_dashboard_once(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    serve: Callable[..., None],
    indoor: dict[str, Any],
) -> None:
    """The condition of its tile agrees with what the advice on the card shows."""
    serve()
    await setup_integration(hass, mock_config_entry)
    (advice, conditions) = (
        next(
            one
            for one in hass.states.async_all("sensor")
            if one.entity_id.endswith(f"ventilation_{name}")
        )
        for name in ("recommendation", "conditions")
    )
    (tile, *_) = [
        card
        for section in dashboards(hass, [{}])[0]["views"][0]["sections"]
        for card in section["cards"]
        if card["type"] == "tile" and card["entity"].endswith("outdoor_pm2_5")
    ]
    (config,) = [one for one in tile["visibility"] if one["condition"] == "template"]
    config = await async_validate_condition_config(hass, cv.CONDITION_SCHEMA(config))
    is_shown = await async_condition_from_config(hass, config)

    for state, outdoor, now in product(
        ("ventilate", "no_action_needed", "insufficient_data", STATE_UNAVAILABLE),
        (0.0, None),
        ("favourable", STATE_UNKNOWN, STATE_UNAVAILABLE),
    ):
        values = {**advice.attributes, **indoor, "outdoor_pm25": outdoor}
        if state == STATE_UNAVAILABLE:
            values = {}
        hass.states.async_set(advice.entity_id, state, values)
        hass.states.async_set(conditions.entity_id, now, conditions.attributes)
        (page,) = dashboards(hass, [{}])
        assert is_shown.async_check() is not page["compared"], (state, outdoor, now)
    is_shown.async_unload()
