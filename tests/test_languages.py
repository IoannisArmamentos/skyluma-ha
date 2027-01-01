"""SkyLuma in each of its languages, and in English where a language is not there."""

from collections import Counter
from datetime import datetime, timedelta
from functools import cache
import json
import os
from pathlib import Path
import re
import shutil
from string import Formatter
import subprocess
from typing import Any

from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.skyluma.activities import (
    explain_laundry,
    explanation as laundry,
    laundry_on,
    motorcycle_explanation as riding,
    summarize_laundry,
    ventilation_explanation as conditions,
)
from custom_components.skyluma.attribution import (
    _WORDS as CREDITS,
    Credit,
    air_quality_source,
    environment_source,
    pollen_level_source,
    uv_source,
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
from custom_components.skyluma.languages import (
    LANGUAGES,
    capitalized,
    spoken,
    uncapitalized,
)

from .activities.data import HOUR, NOW, START, answer, entry as hour, planned
from .activities.test_summary import LIGHT
from .conftest import (
    BLUEPRINT_NAMES,
    URL,
    blueprint_words,
    setup_integration,
)
from .samples import ENGLISH, Sample, samples, unsaid
from .test_feedback import RECOMMENDATION, press, start, state

pytestmark = pytest.mark.usefixtures("recorded_time")

TRANSLATIONS = Path(__file__).parents[1] / "custom_components/skyluma/translations"
CONDITIONS = "sensor.skyluma_home_ventilation_conditions"
LAUNDRY = "sensor.skyluma_home_laundry_drying"
RIDING = "sensor.skyluma_home_motorcycle_riding"

# Every language but English, and the regions Home Assistant has files of their
# own for. Those are copies, because it falls back to English and not to the
# language without its region.
OTHERS = tuple(LANGUAGES)
REGIONS = {"es-419": "es", "nn": "nb", "pt-BR": "pt"}
# Written in other letters, so that a word left in English is seen.
OTHER_LETTERS = {"bg", "el"}

# Names, units and codes that are the same in every language.
SAME = re.compile(
    r"SkyLuma( Server)?|Open-Meteo( Direct)?|OpenWeather|Home Assistant|CAMS|Copernicus"
    r"|PM(2\.5|10)|AQI|UV|°[CF]|μg/m³|g/m³|W/m²|\bk?m/[sh]\b|\b(k?m|mm|ft|mi)\b|https?://|recommended_at|\{\w*\}|\*\*"
    r"|MeteoSwiss|CC BY 4\.0|\.com|\bID\b|\bmph\b|(?<=\d )in\b"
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


def is_left_in_english(language: str, text: str, english: str) -> bool:
    """Return whether a text is not translated, as far as that can be seen."""
    words = SAME.sub("", text)
    if language in OTHER_LETTERS:
        return bool(re.search("[A-Za-z]", words))
    # A word or two can be the same, a sentence cannot.
    return text == english and len(re.findall(r"[A-Za-z]{2,}", words)) > 2


def compare(language: str, key: str, text: str, english: str) -> None:
    """Check what a translation has to keep of the English text."""
    # A line too long for the gusts in English, which other languages can have.
    more = {"value"} if key == "brief_valued_long" else set()
    assert fields(text) | more == fields(english) | more, key
    assert text.count("**") == english.count("**"), key
    assert text.count("\n\n") == english.count("\n\n"), key
    assert text.startswith(" ") == english.startswith(" "), key
    assert not is_left_in_english(language, text, english), key


# --- Everything is there ----------------------------------------------------------


def test_the_languages_are_those_of_the_application() -> None:
    assert {"en", *OTHERS} == set(
        "en el de es fr it pt nl sv da nb fi pl ro bg tr".split()  # noqa: SIM905
    )


@pytest.mark.parametrize("language", OTHERS)
def test_translation_file_is_complete(language: str) -> None:
    english, other = texts("en"), texts(language)

    assert other.keys() == english.keys()
    for key, text in english.items():
        compare(language, key, other[key], text)


@pytest.mark.parametrize("region", REGIONS)
def test_regions_have_the_texts_of_their_language(region: str) -> None:
    assert spoken(region) == REGIONS[region]
    assert (TRANSLATIONS / f"{region}.json").read_bytes() == (
        TRANSLATIONS / f"{REGIONS[region]}.json"
    ).read_bytes()


@pytest.mark.parametrize(
    "catalogues",
    [
        decision.PHRASES,
        decision.DIRECT_PHRASES,
        laundry.PHRASES,
        riding.PHRASES,
        conditions.PHRASES,
        CREDITS,
    ],
)
@pytest.mark.parametrize("language", OTHERS)
def test_phrases_are_complete(language: str, catalogues: Any) -> None:
    english, other = catalogues["en"], catalogues[language]

    assert other.keys() == english.keys()
    for key, phrase in english.items():
        if key not in ("first_letters", "capital_inside"):
            compare(language, key, other[key], phrase)


@pytest.mark.parametrize("module", [riding, conditions])
@pytest.mark.parametrize("language", OTHERS)
def test_words_of_one_activity_are_not_those_of_laundry(
    language: str, module: Any
) -> None:
    """What an activity says in its own words in English, it does elsewhere."""
    words = LANGUAGES[language]
    own = words.motorcycle if module is riding else words.ventilation
    for key, phrase in module.PHRASES["en"].items():
        if phrase != laundry.PHRASES["en"].get(key):
            assert key in own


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
    files = {file.stem for file in TRANSLATIONS.glob("*.json")} - REGIONS.keys()
    assert set(CATALOGUES[name]) == files
    states = "entity.sensor.laundry_drying.state_attributes.text_language.state."
    told = {key.removeprefix(states) for key in texts("en") if key.startswith(states)}
    assert told == files


# --- What the sentences say --------------------------------------------------------


def test_the_samples_are_made_of_every_phrase() -> None:
    """But for those that only another activity says, or a rare situation."""
    assert unsaid("advice") <= {"similar_moisture", "unusable"}
    own = {
        key
        for key in unsaid("riding")
        if ENGLISH["riding"][key] != ENGLISH["laundry"].get(key)
    }
    assert own <= {"latest_start", "type_fog", "type_mist"}
    assert not {
        key
        for key in unsaid("conditions")
        if ENGLISH["conditions"][key] != ENGLISH["laundry"].get(key)
    }


def numbers(text: str) -> Counter[str]:
    """Return the numbers of a text, however it writes decimals."""
    text = text.replace("PM2.5", "")
    return Counter(
        one.replace(",", ".") for one in re.findall(r"\d+(?:[.,:]\d+)*", text)
    )


def words_for(sample: Sample, language: str) -> Any:
    """Return the catalogue a sample is said in."""
    catalogues: dict[str, Any] = {
        "advice": decision.PHRASES,
        "laundry": laundry.PHRASES,
        "riding": riding.PHRASES,
        "conditions": conditions.PHRASES,
    }
    return catalogues[sample.catalogue][language]


@pytest.mark.parametrize("language", OTHERS)
def test_sentences_are_whole(language: str) -> None:
    for sample in samples():
        english = sample.say(words_for(sample, "en"))
        said = sample.say(words_for(sample, language))
        assert english
        assert said
        assert not re.search(r"[{}]|  |\.\.|,,|\bnan\b|\bNone\b", said), said
        assert not is_left_in_english(language, said, english), said
        assert (
            said[0]
            == capitalized(said, words_for(sample, language)["first_letters"])[0]
        )


# How a language says "at that time or earlier", for the last moment to start.
AT_THE_LATEST = {
    "bg": "най-късно|последно",
    "da": "senest",
    "de": "spätestens",
    "el": "έως|το αργότερο",
    "es": "a más tardar|límite",
    "fi": "mennessä|viimeistään",
    "fr": "au plus tard",
    "it": "entro|ultimo|al più tardi",
    "nb": "senest",
    "nl": "uiterlijk",
    "pl": "najpóźniej|najpóźniejszy",
    "pt": "o mais tardar|limite",
    "ro": "cel târziu|limită",
    "sv": "senast",
    "tr": "en geç",
}
# "Before", which leaves that time out, and "after", which does so at the other end.
BEFORE = {
    "bg": "преди",
    "da": "før",
    "de": "vor",
    "el": "πριν",
    "es": "antes",
    "fi": "ennen",
    "fr": "avant",
    "it": "prima",
    "nb": "før",
    "nl": "vóór",
    "pl": "przed",
    "pt": "antes",
    "ro": "înainte",
    "sv": "före",
    "tr": "önce",
}
AFTER = {
    "bg": "след",
    "da": "efter",
    "de": "nach",
    "el": "μετά",
    "es": "después|tras",
    "fi": "jälkeen",
    "fr": "après",
    "it": "dopo",
    "nb": "etter",
    "nl": "na",
    "pl": "po",
    "pt": "após|depois",
    "ro": "după",
    "sv": "efter",
    "tr": "sonra|sonrası",
}


def has(words: dict[str, str], language: str, text: str) -> bool:
    """Return whether a text has one of the words of its language."""
    return bool(re.search(rf"\b({words[language]})\b", text, re.IGNORECASE))


@pytest.mark.parametrize("language", OTHERS)
def test_last_moment_to_start_is_still_in_time(language: str) -> None:
    """A start at that very time leaves all the hours that are needed."""
    drying, ride = laundry.PHRASES[language], riding.PHRASES[language]
    for key in ("now_until", "brief_start_by", "day_start_by"):
        assert has(AT_THE_LATEST, language, drying[key]), drying[key]
        assert not has(BEFORE, language, drying[key]), drying[key]
    for key in ("now_until", "brief_start_by", "latest_start"):
        assert has(AT_THE_LATEST, language, ride[key]), ride[key]
        assert not has(BEFORE, language, ride[key]), ride[key]


@pytest.mark.parametrize("language", OTHERS)
def test_laundry_is_brought_in_before_it_gets_wet(language: str) -> None:
    """Rain begins at that time, so it is too late then."""
    [name] = [
        text
        for key, text in texts(language).items()
        if key.endswith("laundry_drying.state_attributes.bring_in_before.name")
    ]
    assert has(BEFORE, language, name), name
    assert not has(AT_THE_LATEST, language, name), name


@pytest.mark.parametrize("language", OTHERS)
def test_good_time_begins_at_the_time_that_is_named(language: str) -> None:
    for phrases in (laundry.PHRASES, riding.PHRASES, conditions.PHRASES):
        for key, text in phrases[language].items():
            if key.endswith("_from") or key == "later":
                assert not has(AFTER, language, text), text


@pytest.mark.parametrize("language", ["en", *OTHERS])
def test_deadline_is_said_until_that_very_time(language: str) -> None:
    """The forecast is good until 22:00, which leaves four hours at 18:00."""
    phrases, last = laundry.PHRASES[language], START + 5 * HOUR
    weather = answer([hour(index) for index in range(9)], daylight=LIGHT)

    def said(now: datetime) -> str:
        return summarize_laundry(planned(weather, now), now=now, phrases=phrases)

    deadline = phrases["brief_start_by"].format(time="18:00")
    assert said(last - HOUR).endswith(deadline)
    assert said(last).endswith(deadline)
    assert deadline not in said(last + timedelta(minutes=1))


@pytest.mark.parametrize(
    ("without", "summary", "day", "sentence"),
    [
        (
            {"icon": None},
            "Vreme uscată · Fără date: tip de vreme",
            "Tip de vreme: fără date",
            "Lipsesc date despre tipul de vreme.",
        ),
        (
            {"windGusts": None},
            "Vreme uscată · Fără date: rafale",
            "Rafale: fără date",
            "Lipsesc date despre rafale.",
        ),
        (
            {"icon": None, "windGusts": None, "solarRadiation": None},
            "Vreme uscată · 3 verificări lipsă",
            "Tip de vreme, rafale, soare: fără date",
            "Lipsesc date despre tipul de vreme, rafale și strălucirea soarelui.",
        ),
    ],
)
def test_romanian_names_what_is_unchecked_whatever_its_gender(
    without: dict[str, Any], summary: str, day: str, sentence: str
) -> None:
    given: dict[str, Any] = {"now": NOW, "phrases": laundry.PHRASES["ro"]}
    weather = answer([hour(index, **without) for index in range(9)], daylight=LIGHT)
    plan = planned(weather)
    assert summarize_laundry(plan, **given) == (
        f"{summary} · Întinde-le cel târziu la 18:00"
    )
    assert laundry_on(plan, day=NOW.date(), **given) == (
        f"Întinde-le cel târziu la 18:00 · Vreme uscată · {day}"
    )
    assert explain_laundry(plan, **given).endswith(sentence)


def test_romanian_recent_rain_that_is_not_known() -> None:
    phrases = riding.PHRASES["ro"]
    checks = capitalized(phrases["brief_check_recent_rain"], phrases["first_letters"])
    assert phrases["day_unchecked"].format(checks=checks) == "Ploaie recentă: fără date"
    # No participle, which would have to agree with each name and with several.
    for key in ("brief_unchecked", "day_unchecked", "not_checked"):
        assert "verificat" not in phrases[key]


@pytest.mark.parametrize("language", OTHERS)
def test_decimals_and_percentages(language: str) -> None:
    phrases = laundry.PHRASES[language]
    assert phrases["decimal_point"] == ","
    gap = "\u00a0" if language in {"da", "de", "es", "fi", "fr", "nb", "sv"} else ""
    expected = "%{value}" if language == "tr" else "{value}" + gap + "%"
    assert phrases["percent"] == expected
    for text in (*phrases.values(), *decision.PHRASES[language].values()):
        for before, _, after in re.findall(r"(.?)(%)(.?)", text):
            if language == "tr":
                assert after == "{", text
            else:
                assert before == (gap or "}"), text


@pytest.mark.parametrize("language", OTHERS)
def test_there_are_seven_days(language: str) -> None:
    days = laundry.PHRASES[language]["weekdays"].split(",")
    assert len({day.strip() for day in days}) == len(days) == 7
    assert all(day == day.strip() for day in days)


def test_first_letters_of_a_line() -> None:
    turkish, dutch = (laundry.PHRASES[one]["first_letters"] for one in ("tr", "nl"))
    assert capitalized("iç", turkish) == "İç"
    assert capitalized("ılık", turkish) == "Ilık"
    assert uncapitalized("İç", turkish, "") == "iç"
    assert uncapitalized("Ilık", turkish, "") == "ılık"
    assert capitalized("ijzel", dutch) == "IJzel"
    assert uncapitalized("IJzel", dutch, "") == "ijzel"
    assert capitalized("übel", "") == "Übel"
    assert uncapitalized("Rauch, Staub", "", "Regen,Rauch") == "Rauch, Staub"
    assert uncapitalized("Starker Wind", "", "Regen,Rauch") == "starker Wind"


# --- What the notifications say ----------------------------------------------------


@pytest.mark.parametrize("name", BLUEPRINT_NAMES)
@pytest.mark.parametrize("language", OTHERS)
def test_blueprints_have_the_words_of_every_language(name: str, language: str) -> None:
    table = blueprint_words(name)
    assert table.keys() == {"en", *OTHERS}
    english, own = table["en"], table[language]
    assert own.keys() == english.keys()
    assert all(own.values())
    for key in english.keys() - {"colon", "date", "months"}:
        assert not is_left_in_english(language, own[key], english[key]), key
    if "months" in own:
        assert len(own["months"].split()) == 12
        assert own["date"].count("%s") == 2


# --- What the card says ------------------------------------------------------------


needs_node = pytest.mark.skipif(
    shutil.which("node") is None and not os.environ.get("CI"),
    reason="Node is not installed",
)


@cache
def card_texts() -> dict[str, Any]:
    """Return the words of the card in every language."""
    result = subprocess.run(  # noqa: S603 - our own script
        ["node", str(Path(__file__).parent / "frontend/texts.mjs")],  # noqa: S607
        capture_output=True,
        check=True,
        text=True,
    )
    said: dict[str, Any] = json.loads(result.stdout)
    return said


@needs_node
def test_the_card_knows_the_credits_of_the_integration() -> None:
    """Every sentence, in every language of the server and for every one of the user."""
    providers = ["openmeteo", "openweather", "a-new-one"]
    sentences = []
    for language in ("en", *OTHERS):
        for direct in (True, False):
            credit = Credit(direct=direct, language=language)
            air = air_quality_source(**credit)
            for provider in providers:
                weather = weather_source(provider, **credit)
                # As most sensors, as riding and as the weather entity have it.
                for rest in ("", f" {air}.", f" {uv_source(**credit)}."):
                    sentences.append((provider, f"{weather}.{rest}"))
            # The weather cannot be told from those of the air.
            sentences += [
                (None, environment_source(**credit)),
                (None, pollen_level_source(**credit)),
            ]
    result = subprocess.run(  # noqa: S603 - our own script
        ["node", str(Path(__file__).parent / "frontend/credits.mjs")],  # noqa: S607
        input=json.dumps(
            {"providers": providers, "attributions": [said for _, said in sentences]}
        ),
        capture_output=True,
        check=True,
        text=True,
    )
    shown = json.loads(result.stdout)

    assert shown.keys() == {"en", *OTHERS}
    for user, credited in shown.items():
        named = credited["named"]
        assert len({*named.values(), credited["unnamed"]}) == len(providers) + 1
        for (provider, said), found in zip(
            sentences, credited["recognised"], strict=True
        ):
            expected = credited["unnamed"] if provider is None else named[provider]
            assert found == expected, (user, said)


# --- What an instance in another language shows ------------------------------------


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


@pytest.mark.parametrize("language", [*OTHERS, *REGIONS])
async def test_every_language_is_used(
    hass: HomeAssistant, serve, language: str
) -> None:
    """The sentences, the credits and the names of the entities."""
    hass.config.language = language
    serve(temperature=18)
    entry = await start(hass)
    registry, base = er.async_get(hass), spoken(language)
    prefix = f"{entry.entry_id}_"
    ids = {
        one.unique_id.removeprefix(prefix): one.entity_id
        for one in registry.entities.values()
    }
    names = texts(base)

    for key in (
        "ventilation_recommendation",
        "laundry_drying",
        "motorcycle_riding",
        "ventilation_conditions",
    ):
        shown = state(hass, ids[key])
        assert shown.attributes["text_language"] == base
        name = names[f"entity.sensor.{key}.name"]
        assert shown.attributes["friendly_name"] == f"SkyLuma Home {name}"
    assert state(hass, ids["ventilation_recommendation"]).state == "ventilate"
    summary = state(hass, ids["ventilation_recommendation"]).attributes["summary"]
    assert summary == decision.PHRASES[base]["brief_ventilate"].format(indoor="40")
    credit = state(hass, ids["laundry_drying"]).attributes["attribution"]
    assert credit.startswith(CREDITS[base]["open_meteo"])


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


@pytest.mark.parametrize("language", ["en", "en-GB", "cs", "zh-Hans"])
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

    seen = {key: {old.attributes["summary"]} for key, old in before.items()}
    # Each language after another one, and English again at the end.
    for language in (*OTHERS, "pt-BR", "en"):
        await hass.config.async_update(language=language)
        await hass.async_block_till_done()

        for entity_id, old in before.items():
            new = state(hass, entity_id)
            assert new.state == old.state
            assert new.attributes["reasons"] == old.attributes["reasons"]
            assert new.attributes["text_language"] == spoken(language)
            seen[entity_id].add(new.attributes["summary"])
    for entity_id, old in before.items():
        assert state(hass, entity_id).attributes == old.attributes
    assert len(seen[RECOMMENDATION]) == len(OTHERS) + 1


@pytest.mark.parametrize("language", OTHERS)
def test_credits_name_the_same_sources(language: str) -> None:
    for direct in (True, False):
        for provider in ("openmeteo", "openweather", "another"):
            english = weather_source(provider, direct=direct, language="en")
            other = weather_source(provider, direct=direct, language=language)
            for name in ("Open-Meteo.com", "OpenWeather", "SkyLuma", "CC BY 4.0"):
                assert (name in other) == (name in english), (provider, name)
        other = air_quality_source(direct=direct, language=language)
        assert "CAMS" in other
        assert "Open-Meteo" in other


# --- A new location and one that is there already ---------------------------------


@pytest.mark.parametrize("language", [*OTHERS, *REGIONS])
async def test_existing_location_keeps_its_name_and_ids(
    hass: HomeAssistant, mock_skyluma: AiohttpClientMocker, language: str
) -> None:
    """One that was set up in English, on a system in another language now."""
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

    hass.config.language = language
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.title == "Location"
    assert ids == {
        one.unique_id: one.entity_id for one in er.async_get(hass).entities.values()
    }


@pytest.mark.parametrize("language", OTHERS)
def test_source_names_are_the_same(language: str) -> None:
    """The form that changes the source names the present one in English."""
    for key, text in texts("en").items():
        if key.endswith((f"menu_options.{SOURCE_OPEN_METEO}", "menu_options.skyluma")):
            assert texts(language)[key] == text


@pytest.mark.parametrize("language", ["en", *OTHERS, *REGIONS])
def test_the_setup_says_which_provider_a_source_can_use(language: str) -> None:
    """Direct is always Open-Meteo; a server can have the weather from OpenWeather."""
    steps = json.loads((TRANSLATIONS / f"{language}.json").read_text())["config"][
        "step"
    ]
    first, again = steps["user"], steps["reconfigure"]
    direct = first["menu_option_descriptions"]["open_meteo"]
    server = first["menu_option_descriptions"]["skyluma"]

    assert first["description"].count("Open-Meteo") == 1
    assert first["description"].count("OpenWeather") == 1
    assert "Open-Meteo" in direct
    assert "OpenWeather" not in direct
    # It asks providers, not Open-Meteo alone.
    assert "Open-Meteo" not in server
    assert again["menu_option_descriptions"] == {
        "reconfigure_open_meteo": direct,
        "reconfigure_skyluma": server,
        "reconfigure_name": again["menu_option_descriptions"]["reconfigure_name"],
    }
