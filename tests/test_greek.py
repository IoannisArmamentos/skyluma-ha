"""SkyLuma in Greek, and in English where a language is not there."""

import json
from pathlib import Path
import re
from string import Formatter
from typing import Any

from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.activities import (
    explanation as laundry,
    motorcycle_explanation as riding,
    ventilation_explanation as conditions,
)
from custom_components.skyluma.attribution import (
    _WORDS as CREDITS,
    air_quality_source,
    weather_source,
)
from custom_components.skyluma.config_flow import _PLACES
from custom_components.skyluma.const import (
    CONF_SOURCE,
    DOMAIN,
    SOURCE_OPEN_METEO,
    SOURCE_SKYLUMA,
)
from custom_components.skyluma.decision import explanation as decision

from .conftest import URL, configure_flow, setup_integration
from .test_feedback import RECOMMENDATION, press, start, state

pytestmark = pytest.mark.usefixtures("recorded_time")

TRANSLATIONS = Path(__file__).parents[1] / "custom_components/skyluma/translations"
CONDITIONS = "sensor.skyluma_home_ventilation_conditions"
LAUNDRY = "sensor.skyluma_home_laundry_drying"
RIDING = "sensor.skyluma_home_motorcycle_riding"

# Names, units and codes that are the same in every language.
SAME_IN_GREEK = re.compile(
    r"SkyLuma( Server)?|Open-Meteo( Direct)?|OpenWeather|Home Assistant|CAMS|Copernicus"
    r"|PM(2\.5|10)|AQI|UV|°[CF]|μg/m³|g/m³|W/m²|\bkm\b|https?://|recommended_at|\{\w*\}|\*\*"
)


def flat(tree: dict[str, Any], path: str = "") -> dict[str, str]:
    """Return every text of a translation file by its path."""
    found: dict[str, str] = {}
    for key, value in tree.items():
        here = f"{path}.{key}" if path else key
        found |= flat(value, here) if isinstance(value, dict) else {here: value}
    return found


def fields(text: str) -> set[str]:
    """Return the names of the values a text has a place for."""
    return {name for _, name, _, _ in Formatter().parse(text) if name is not None}


def texts(language: str) -> dict[str, str]:
    """Return the texts of a translation file."""
    return flat(json.loads((TRANSLATIONS / f"{language}.json").read_text()))


# --- Everything is there ----------------------------------------------------------


def test_translation_file_is_complete() -> None:
    english, greek = texts("en"), texts("el")

    assert greek.keys() == english.keys()
    for key, text in english.items():
        assert fields(greek[key]) == fields(text), key
        assert greek[key].count("**") == text.count("**"), key
        assert greek[key].count("\n\n") == text.count("\n\n"), key
        assert not re.search("[A-Za-z]", SAME_IN_GREEK.sub("", greek[key])), key


@pytest.mark.parametrize(
    ("english", "greek"),
    [
        (decision.PHRASES["en"], decision.PHRASES["el"]),
        (decision.DIRECT_PHRASES["en"], decision.DIRECT_PHRASES["el"]),
        (laundry.PHRASES["en"], laundry.PHRASES["el"]),
        (riding.PHRASES["en"], riding.PHRASES["el"]),
        (conditions.PHRASES["en"], conditions.PHRASES["el"]),
    ],
)
def test_phrases_are_complete(english: dict[str, str], greek: dict[str, str]) -> None:
    assert greek.keys() == english.keys()
    for key, phrase in english.items():
        # A line too long for the gusts in English, which Greek has them last in.
        more = {"value"} if key == "brief_valued_long" else set()
        assert fields(greek[key]) == fields(phrase) | more, key
        assert not re.search("[A-Za-z]", SAME_IN_GREEK.sub("", greek[key])), key


@pytest.mark.parametrize("module", [riding, conditions])
def test_words_of_one_activity_are_not_those_of_laundry(module: Any) -> None:
    """What an activity says in its own words in English, it does in Greek."""
    for key, phrase in module.PHRASES["en"].items():
        if phrase != laundry.PHRASES["en"].get(key):
            same = module.PHRASES["el"][key] == laundry.PHRASES["el"].get(key)
            assert not same, key


CATALOGUES = {
    "advice": decision.PHRASES,
    "direct advice": decision.DIRECT_PHRASES,
    "laundry": laundry.PHRASES,
    "riding": riding.PHRASES,
    "conditions": conditions.PHRASES,
    "credits": CREDITS,
    "new place": _PLACES,
}


@pytest.mark.parametrize("name", CATALOGUES)
def test_every_catalogue_has_the_same_languages(name: str) -> None:
    files = {file.stem for file in TRANSLATIONS.glob("*.json")}
    assert set(CATALOGUES[name]) == files
    states = "entity.sensor.laundry_drying.state_attributes.text_language.state."
    told = {key.removeprefix(states) for key in texts("en") if key.startswith(states)}
    assert told == files


# --- What a Greek instance shows --------------------------------------------------


async def test_texts_are_greek(hass: HomeAssistant, serve) -> None:
    hass.config.language = "el"
    serve(outdoor_pm25=8.5, temperature=18)
    await start(hass)

    advice = state(hass)
    assert advice.state == "ventilate"
    assert advice.attributes["text_language"] == "el"
    assert advice.attributes["summary"] == "Υψηλά εσωτερικά PM2.5 · 40 μg/m³"
    assert advice.attributes["explanation"] == (
        "Αερίστε για λίγο: τα εσωτερικά PM2.5 είναι 40 μg/m³ "
        "(όριο: τουλάχιστον 25), τα εξωτερικά PM2.5 προβλέπονται στα 8,5 μg/m³ "
        "(όριο: έως 15) και η εξωτερική θερμοκρασία εκτιμάται στους 18 °C "
        "(όριο: τουλάχιστον 12)."
    )
    for entity_id in (LAUNDRY, RIDING, CONDITIONS):
        attributes = state(hass, entity_id).attributes
        assert attributes["text_language"] == "el"
        assert re.search("[Α-ω]", attributes["summary"])
        assert re.search("[Α-ω]", attributes["explanation"])
        assert attributes["attribution"].startswith("Δεδομένα καιρού ")


async def test_ids_states_and_codes_are_the_same(hass: HomeAssistant, serve) -> None:
    hass.config.language = "el"
    serve(temperature=18)
    await start(hass)

    assert {RECOMMENDATION, LAUNDRY, RIDING, CONDITIONS} <= set(
        hass.states.async_entity_ids("sensor")
    )
    assert state(hass).attributes["reasons"] == [
        "indoor_pm25_elevated",
        "outdoor_pm25_low",
        "outdoor_temperature_acceptable",
    ]
    for entry in er.async_get(hass).entities.values():
        assert entry.entity_id.isascii()
    await press(hass)
    assert state(hass, "sensor.skyluma_home_feedback").state == "already_rated"


@pytest.mark.parametrize("language", ["en", "en-GB", "de"])
async def test_other_languages_are_told_in_english(
    hass: HomeAssistant, serve, language: str
) -> None:
    hass.config.language = language
    serve(temperature=18)
    await start(hass)

    attributes = state(hass).attributes
    assert attributes["text_language"] == "en"
    assert attributes["summary"] == "High indoor PM2.5 · 40 μg/m³"
    assert state(hass, LAUNDRY).attributes["attribution"].startswith("Weather data by")


@pytest.mark.parametrize("name", ["advice", "laundry", "riding", "conditions"])
async def test_language_that_only_one_catalogue_has(
    hass: HomeAssistant, serve, monkeypatch: pytest.MonkeyPatch, name: str
) -> None:
    """Each sensor tells the language its own sentences are in."""
    sensors = {
        "advice": RECOMMENDATION,
        "laundry": LAUNDRY,
        "riding": RIDING,
        "conditions": CONDITIONS,
    }
    # The Greek words stand in for those of a third language.
    monkeypatch.setitem(CATALOGUES[name], "xx", CATALOGUES[name]["el"])
    hass.config.language = "xx-YY"
    serve(temperature=18)
    await start(hass)

    for one, entity_id in sensors.items():
        attributes = state(hass, entity_id).attributes
        greek = one == name
        assert attributes["text_language"] == ("xx" if greek else "en")
        for text in ("summary", "explanation"):
            assert bool(re.match("[Α-Ω]", attributes[text])) == greek, (one, text)
    credit = state(hass, LAUNDRY).attributes["attribution"]
    assert credit.startswith("Weather data by")


async def test_language_of_the_credits_alone(
    hass: HomeAssistant, serve, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Also with a phrase that is not translated yet."""
    known = {k: v for k, v in CREDITS["el"].items() if k != "adapted"}
    monkeypatch.setitem(CREDITS, "xx", known)
    hass.config.language = "xx"
    serve(temperature=18)
    await start(hass)

    attributes = state(hass, LAUNDRY).attributes
    assert attributes["text_language"] == "en"
    assert attributes["attribution"].startswith("Δεδομένα καιρού ")
    assert "adapted by SkyLuma" in attributes["attribution"]


@pytest.mark.parametrize(
    ("catalogues", "language"),
    [(decision.PHRASES, "en"), (decision.DIRECT_PHRASES, "xx")],
)
async def test_advice_without_a_server_goes_by_its_own_catalogue(
    hass: HomeAssistant,
    serve,
    monkeypatch: pytest.MonkeyPatch,
    catalogues: Any,
    language: str,
) -> None:
    monkeypatch.setitem(catalogues, "xx", catalogues["el"])
    hass.config.language = "xx"
    serve(temperature=18)
    entry = await start(hass)
    context = entry.runtime_data.context
    monkeypatch.setattr(entry.runtime_data.coordinator, "direct", True)

    assert context.text_language() == language
    assert bool(re.match("[Α-Ω]", context.summary)) == (language == "xx")


async def test_language_that_changes_is_used_at_once(
    hass: HomeAssistant, serve
) -> None:
    serve(temperature=18)
    await start(hass)
    before = {key: state(hass, key) for key in (RECOMMENDATION, LAUNDRY, RIDING)}

    await hass.config.async_update(language="el")
    await hass.async_block_till_done()

    for entity_id, old in before.items():
        new = state(hass, entity_id)
        assert new.state == old.state
        assert (old.attributes["text_language"], new.attributes["text_language"]) == (
            "en",
            "el",
        )
        assert new.attributes["summary"] != old.attributes["summary"]


def test_credits_name_the_same_sources() -> None:
    for direct in (True, False):
        for provider in ("openmeteo", "openweather", "another"):
            english = weather_source(provider, direct=direct, language="en")
            greek = weather_source(provider, direct=direct, language="el")
            for name in ("Open-Meteo.com", "OpenWeather", "SkyLuma", "CC BY 4.0"):
                assert (name in greek) == (name in english), (provider, name)
        greek = air_quality_source(direct=direct, language="el")
        assert "CAMS" in greek
        assert "Open-Meteo" in greek


# --- A new location and one that is there already ---------------------------------


@pytest.mark.parametrize(
    ("language", "title"), [("el", "Τοποθεσία"), ("de", "Location")]
)
async def test_new_place_without_a_name(
    hass: HomeAssistant,
    mock_skyluma: AiohttpClientMocker,
    language: str,
    title: str,
) -> None:
    hass.config.language = language
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await configure_flow(
        hass,
        result["flow_id"],
        {CONF_URL: URL, "location": {CONF_LATITUDE: 37.98, CONF_LONGITUDE: 23.73}},
    )
    if result["type"] is FlowResultType.FORM:
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == title


async def test_existing_location_keeps_its_name_and_ids(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker
) -> None:
    """One that was set up in English, on a system that is Greek now."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Location",
        data={
            CONF_SOURCE: SOURCE_SKYLUMA,
            CONF_URL: URL,
            CONF_LATITUDE: 50.8,
            CONF_LONGITUDE: 4.4,
        },
    )
    await setup_integration(hass, entry)
    ids = {one.unique_id: one.entity_id for one in er.async_get(hass).entities.values()}

    hass.config.language = "el"
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.title == "Location"
    assert ids == {
        one.unique_id: one.entity_id for one in er.async_get(hass).entities.values()
    }


def test_source_names_are_the_same() -> None:
    """The form that changes the source names the present one in English."""
    for key, text in texts("en").items():
        if key.endswith((f"menu_options.{SOURCE_OPEN_METEO}", "menu_options.skyluma")):
            assert texts("el")[key] == text
