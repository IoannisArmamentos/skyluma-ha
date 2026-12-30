"""The views of docs/dashboard.md: which advice is shown when, and in which colour."""

from collections import Counter
import io
import json
from pathlib import Path
import re
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template
from homeassistant.util import yaml as yaml_util
import pytest

from custom_components.skyluma.activities import Level
from custom_components.skyluma.adaptation import FeedbackStatus
from custom_components.skyluma.attribution import (
    environment_source,
    uv_source,
    weather_source,
)
from custom_components.skyluma.decision import Verdict
from custom_components.skyluma.languages import LANGUAGES

from .inventory import ACTIVITY_ENTITY_IDS, EARLIER_ENTITY_IDS, ENABLED_READINGS

PAGE = Path(__file__).parents[1] / "docs" / "dashboard.md"
RECOMMENDATION = "sensor.skyluma_home_ventilation_recommendation"
CONDITIONS = "sensor.skyluma_home_ventilation_conditions"
LAUNDRY = "sensor.skyluma_home_laundry_drying"
RIDING = "sensor.skyluma_home_motorcycle_riding"
FEEDBACK = "sensor.skyluma_home_feedback"
TOO_COLD = "button.skyluma_home_too_cold"
GREEN, RED, AMBER = "#2e9e4f", "#db4437", "#d98200"
BLUE, GREY = "#0288d1", "#8a8a8a"


def views() -> list[dict[str, Any]]:
    """Return the main view and the details as they are pasted."""
    blocks = re.findall(r"```yaml\n(.*?)```", PAGE.read_text(), re.DOTALL)
    return [yaml_util.parse_yaml(io.StringIO(block)) for block in blocks]


def tiles(view: dict[str, Any], entity_id: str) -> list[dict[str, Any]]:
    """Return the tiles of an entity."""
    return [
        card
        for section in view["sections"]
        for card in section["cards"]
        if card["type"] == "tile" and card["entity"] == entity_id
    ]


def states(tile: dict[str, Any]) -> list[str]:
    """Return the states the tile is shown in, whatever the air outdoors is like."""
    (condition,) = [one for one in tile["visibility"] if CONDITIONS not in str(one)]
    shown = condition["state"]
    return [shown] if isinstance(shown, str) else list(shown)


@pytest.mark.parametrize(
    ("entity_id", "colours"),
    [
        (
            RECOMMENDATION,
            {
                Verdict.VENTILATE: GREEN,
                Verdict.DO_NOT_VENTILATE: RED,
                Verdict.NO_RECOMMENDATION: AMBER,
                Verdict.NO_ACTION_NEEDED: BLUE,
                Verdict.INSUFFICIENT_DATA: GREY,
                "unknown": GREY,
                "unavailable": GREY,
            },
        ),
        *(
            (
                activity,
                {
                    Level.FAVOURABLE: GREEN,
                    Level.UNFAVOURABLE: RED,
                    Level.LESS_FAVOURABLE: AMBER,
                    Level.UNKNOWN: GREY,
                    "unavailable": GREY,
                },
            )
            for activity in (LAUNDRY, RIDING)
        ),
    ],
)
def test_every_state_of_an_advice_has_one_tile(
    entity_id: str, colours: dict[str, str]
) -> None:
    main, details = views()
    shown = [
        tile
        for tile in tiles(main, entity_id)
        if tile["name"] != "Ventilate with caution"
    ]

    assert Counter(state for tile in shown for state in states(tile)) == Counter(
        dict.fromkeys(colours, 1)
    )
    for tile in shown:
        assert {colours[state] for state in states(tile)} == {tile["color"]}
        assert tile["state_content"] == "summary"
        assert tile["tap_action"]["navigation_path"] == details["path"]


def visible(hass: HomeAssistant, card: dict[str, Any]) -> bool:
    """Return whether Home Assistant shows the card.

    It hides one with a state condition about an entity that is not there,
    `state_not` and `not` included. Only a template can ask about that.
    """

    def met(condition: dict[str, Any]) -> bool:
        if condition["condition"] == "template":
            found = Template(condition["value_template"], hass).async_render()
            assert isinstance(found, bool)
            return found
        assert set(condition) == {"condition", "entity", "state"}
        wanted = condition["state"]
        state = hass.states.get(condition["entity"])
        return state is not None and state.state in (
            [wanted] if isinstance(wanted, str) else wanted
        )

    return all(map(met, card["visibility"]))


@pytest.mark.parametrize("advice", [*Verdict, "unknown", "unavailable"])
@pytest.mark.parametrize("outdoors", [*Level, "unavailable", None])
async def test_the_advice_to_ventilate_is_green_only_without_a_warning(
    hass: HomeAssistant, advice: str, outdoors: str | None
) -> None:
    main, details = views()
    hass.states.async_set(RECOMMENDATION, advice)
    if outdoors is not None:
        hass.states.async_set(CONDITIONS, outdoors)
    shown = [tile for tile in tiles(main, RECOMMENDATION) if visible(hass, tile)]
    warnings = [tile for tile in tiles(main, CONDITIONS) if visible(hass, tile)]
    explained = [
        card
        for section in details["sections"]
        for card in section["cards"]
        if "visibility" in card and CONDITIONS in str(card) and visible(hass, card)
    ]

    (tile,) = shown
    colour = {Level.LESS_FAVOURABLE: AMBER, Level.UNFAVOURABLE: RED}.get(outdoors)
    if advice != Verdict.VENTILATE or colour is None:
        assert tile["name"] != "Ventilate with caution"
        assert warnings == explained == []
        return
    assert (tile["name"], tile["color"]) == ("Ventilate with caution", AMBER)
    (warning,) = warnings
    assert (warning["name"], warning["color"]) == ("Outdoors now", colour)
    assert warning["state_content"] == ["state", "summary"]
    assert len(explained) == 1


def test_too_cold_is_offered_only_while_it_can_be_rated() -> None:
    for view in views():
        (now,) = tiles(view, TOO_COLD)
        (earlier,) = tiles(view, FEEDBACK)
        assert states(now) == [FeedbackStatus.ACTIVE]
        assert states(earlier) == [FeedbackStatus.PREVIOUS]
        # About an earlier recommendation, and it says so.
        assert earlier["name"] == "Last time was too cold"
        for tile in (now, earlier):
            assert tile["visibility"][0]["entity"] == FEEDBACK
            assert tile["tap_action"]["perform_action"] == "button.press"
            assert tile["tap_action"]["target"] == {"entity_id": TOO_COLD}


def test_explanations_and_limits_are_only_in_the_details() -> None:
    main, details = (str(view) for view in views())
    for word in ("explanation", "threshold", "ratings_needed", "recommended_at"):
        assert word not in main
        assert word in details


def test_details_leave_what_the_heat_can_change_to_the_explanation() -> None:
    """It names the heat outside, and a room that could not be checked."""
    _, details = (str(view) for view in views())

    assert "'do_not_ventilate':" in details
    assert "'no_recommendation':" not in details
    assert "'ventilate':" not in details


def test_only_entities_that_are_enabled_from_the_start() -> None:
    enabled = (
        EARLIER_ENTITY_IDS
        | ACTIVITY_ENTITY_IDS
        | {f"sensor.skyluma_home_{name}" for name in ENABLED_READINGS.values()}
    )
    named = set(
        re.findall(r"\b(?:sensor|button|weather)\.skyluma_home\w*", str(views()))
    )
    assert named <= enabled
    assert len(named) == 21
    assert "The views name twenty-one entities" in PAGE.read_text()


def test_details_say_that_riding_is_judged_by_the_weather_only() -> None:
    main, details = (str(view) for view in views())
    assert "Weather only: the state of the road" in details
    assert "Weather only" not in main
    for view in (main, details):
        assert "safe" not in view.lower()


OPEN_METEO_LINKS = [
    "https://open-meteo.com/",
    "https://creativecommons.org/licenses/by/4.0/",
]
OPEN_WEATHER_LINKS = [
    "https://openweathermap.org/",
    "https://opendatacommons.org/licenses/odbl/",
]
CAMS_LINKS = ["https://atmosphere.copernicus.eu/"]


@pytest.mark.parametrize("language", ["en", *LANGUAGES])
@pytest.mark.parametrize("air", [True, False])
@pytest.mark.parametrize("direct", [True, False])
@pytest.mark.parametrize("uv", [True, False])
@pytest.mark.parametrize("provider", ["openmeteo", "openweather", "another", None])
def test_both_views_credit_each_provider_once_and_as_it_asks(
    hass: HomeAssistant,
    provider: str | None,
    uv: bool,
    direct: bool,
    air: bool,
    language: str,
) -> None:
    """With a link and the licence, and for OpenWeather its logo."""
    if provider is not None:
        weather = weather_source(provider, direct=direct, language=language)
        # As the weather entity says it: the UV index is always Open-Meteo's.
        said = [weather, *([uv_source(direct=direct, language=language)] if uv else [])]
        hass.states.async_set(
            "weather.skyluma_home", "sunny", {"attribution": f"{'. '.join(said)}."}
        )
    if air:
        hass.states.async_set(
            "sensor.skyluma_home_european_aqi",
            "24",
            {"attribution": environment_source(direct=direct, language=language)},
        )
    links = OPEN_METEO_LINKS if provider == "openmeteo" or air else []
    links = links + (CAMS_LINKS if air else [])
    if provider == "openweather":
        links = links + OPEN_WEATHER_LINKS

    for view in views():
        (card,) = [
            card
            for section in view["sections"]
            for card in section["cards"]
            if "openweathermap" in card.get("content", "")
        ]
        shown = str(Template(card["content"], hass).async_render(parse_result=False))
        # A list, not a set: nothing is credited twice.
        assert sorted(re.findall(r"\]\((.*?)\)", shown)) == sorted(links)
        logos = re.findall(r'"/skyluma_card/(.*?)"', shown)
        assert logos == (
            ["openweather-logo-negative.png", "openweather-logo.png"]
            if provider == "openweather"
            else []
        )
        # CC BY 4.0 asks to say that the data was changed.
        any_source = provider is not None or air
        assert shown.count("Adapted by SkyLuma") == any_source
        assert bool(shown.strip()) == any_source
        assert ("Weather data provided by [OpenWeather]" in shown) == (
            provider == "openweather"
        )
        assert ("Data by [Open-Meteo.com]" in shown) == (provider == "openmeteo")
        if provider == "another":
            assert weather in shown


def test_the_feedback_follows_the_ventilation_it_is_about() -> None:
    """Beside it on a wide screen, right below it on a phone."""
    _, details = views()
    headings = [
        card["heading"]
        for section in details["sections"]
        for card in section["cards"]
        if card["type"] == "heading"
    ]
    assert headings == [
        "Ventilation",
        "Your ventilation feedback",
        "Laundry drying",
        "Motorcycle riding",
        "Data source",
    ]
    assert len(details["sections"]) == len(headings)


def test_the_advice_to_ventilate_is_called_as_everywhere_else() -> None:
    path = Path(__file__).parents[1] / "custom_components/skyluma/translations/en.json"
    names = json.loads(path.read_text())["entity"]["sensor"]
    label = names["ventilation_recommendation"]["state"][Verdict.VENTILATE]
    main, _ = views()
    assert [
        tile["name"] for tile in tiles(main, RECOMMENDATION) if tile["color"] == GREEN
    ] == [label]
