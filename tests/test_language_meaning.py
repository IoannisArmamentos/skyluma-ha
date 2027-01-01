"""What a translation has to mean, beyond being complete.

The words here are written by hand and never taken from the catalogues. They
are the few on which a number, a limit or a rating turns, not the sentences.
"""
# Letters that look alike are what some of these tests are about.
# ruff: noqa: RUF001, RUF003

from collections import Counter
from collections.abc import Iterator
import re
from typing import Any

import pytest

from custom_components.skyluma.activities import (
    Units,
    explain_laundry,
    explanation as laundry,
    laundry_on,
    motorcycle_explanation as riding,
    summarize_motorcycle,
    ventilation_explanation as conditions,
)
from custom_components.skyluma.decision import explanation as decision

from .activities.data import NOW, answer, entry, planned
from .activities.riding import LATE, RAIN, ride as riding_plan
from .activities.test_summary import LIGHT
from .conftest import BLUEPRINT_NAMES, blueprint_words
from .samples import samples
from .test_languages import OTHERS, card_texts, needs_node, numbers, texts, words_for

CATALOGUES = {
    "advice": decision.PHRASES,
    "direct advice": decision.DIRECT_PHRASES,
    "laundry": laundry.PHRASES,
    "riding": riding.PHRASES,
    "conditions": conditions.PHRASES,
}
LIMITS_FORM = "options.step.init.sections.limits.data_description"


def all_texts(language: str) -> Iterator[tuple[str, str]]:
    """Return every text of a language with its key."""
    yield from texts(language).items()
    for name, catalogue in CATALOGUES.items():
        for key, text in catalogue[language].items():
            if key not in ("first_letters", "capital_inside"):
                yield f"{name}: {key}", text


# --- Numbers ----------------------------------------------------------------------

# "One hour", "two" and "three" where English writes them out.
HOUR_TWO_THREE = {
    "bg": ("час", "два|втория", "три"),
    "da": ("en time", "to", "tre"),
    "de": ("eine Stunde|einer Stunde", "zwei", "drei"),
    "el": ("μία ώρα|μίας ώρας", "δύο", "τρεις"),
    "es": ("una hora", "dos", "tres"),
    "fi": ("tunnin|tunti", "kaksi|kahteen", "kolme|kolmena"),
    "fr": ("une heure", "deux", "trois"),
    "it": ("un’ora", "due", "tre"),
    "nb": ("en time|én time", "to", "tre"),
    "nl": ("een uur", "twee", "drie"),
    "pl": ("godzinę", "dwóch|dwie", "trzy|trzech"),
    "pt": ("uma hora", "duas", "três"),
    "ro": ("o oră", "două", "trei"),
    "sv": ("en timme", "två", "tre"),
    "tr": ("bir saat|bir saatlik|bir saatten", "iki", "üç"),
}
UNITS = re.compile(r"PM[\d.]*\d|\w?g/m[³2]|°[CF]?|\bkm\b")


def quantities(text: str) -> Counter[str]:
    """Return the numbers and units a text itself holds, not its places for them."""
    text = re.sub(r"\{\w+\}", "", text)
    return numbers(text) + Counter(UNITS.findall(text))


@pytest.mark.parametrize("language", OTHERS)
def test_numbers_and_units_in_a_text_are_those_of_the_english_one(
    language: str,
) -> None:
    other = dict(all_texts(language))
    for key, english in all_texts("en"):
        assert quantities(other[key]) == quantities(english), other[key]


@pytest.mark.parametrize("language", OTHERS)
def test_numbers_that_are_written_out_are_the_same(language: str) -> None:
    form, ride = texts(language), riding.PHRASES[language]
    problem = "ventilation_recommendation.state_attributes.indoor_sensor_problem"
    reason = "min_outdoor_temperature.state_attributes.last_change_reason"
    expected = [
        (form["exceptions.feedback_expired.message"], 0),
        (ride["none"], 0),
        (ride["none_uncertain"], 0),
        (ride["latest_start"], 0),
        (form["config.step.open_meteo.data_description.location"], 1),
        (form["config.step.skyluma.data_description.location"], 1),
        (form["options.step.init.data_description.indoor_pm25"], 1),
        (form[f"entity.sensor.{problem}.state.too_old"], 1),
        (form[f"entity.sensor.{reason}.state.too_cold_feedback"], 2),
        (ride["ice_possible"], 2),
    ]
    for text, which in expected:
        found = [
            number
            for number, words in enumerate(HOUR_TWO_THREE[language])
            if re.search(rf"\b({words})\b", text, re.IGNORECASE)
        ]
        assert which in found, text
        assert not {1, 2} - {which} & set(found), text


@pytest.mark.parametrize("language", OTHERS)
def test_sentences_have_the_numbers_of_the_english_ones(language: str) -> None:
    """None is changed, left out or added, whatever the decimals look like."""
    for sample in samples():
        english = numbers(sample.say(words_for(sample, "en")) or "")
        said = numbers(sample.say(words_for(sample, language)) or "")
        missing, more = english - said, said - english
        if sample.kind == "summary":
            # What there is room for differs: one line can have the value behind
            # its reason where another has not. A time is in every line.
            assert not (missing and more), (sample, missing, more)
            assert (missing + more).total() <= 1
            assert not any(":" in one for one in missing + more)
        else:
            assert not missing + more, (sample, missing, more)


@pytest.mark.parametrize("language", OTHERS)
def test_values_stand_where_they_belong(language: str) -> None:
    """What is measured comes first, and a beginning before its end."""
    pairs = [("value", "limit"), ("value", "minimum"), ("value", "room")]
    pairs += [("start", "end"), ("first", "last"), ("first", "second")]
    pairs += [("time", "last"), ("wind", "gusts")]
    other = dict(all_texts(language))
    for key, english in all_texts("en"):
        for one, two in pairs:
            places = [english.find(f"{{{name}}}") for name in (one, two)]
            if min(places) >= 0:
                own = [other[key].find(f"{{{name}}}") for name in (one, two)]
                assert (own[0] < own[1]) == (places[0] < places[1]), other[key]
        if "{comparison}" in english:
            together = r"\{comparison\} \{limit\}|\{limit\} \{comparison\}"
            assert re.search(together, other[key]), other[key]


# --- Limits -----------------------------------------------------------------------

# "At or above", "at or below" and "below". The last leaves the limit out.
LIMITS = {
    "bg": (
        r"\bпоне\b|равна на тази стойност или по-висока",
        "най-много|равна на тази стойност или по-ниска",
        r"\bпод\b|по-студено",
    ),
    "da": (
        r"ved eller over|\bmindst\b|lig med eller højere",
        "ved eller under|lig med eller lavere",
        r"\bunder\b|koldere",
    ),
    "de": (
        r"Grenzwert: ab\b|mindestens|erreicht oder überschreitet",
        "höchstens|nicht überschreitet",
        r"\bunter\b|kälter",
    ),
    "el": (
        "τουλάχιστον|φτάσ(ουν|ει) ή ξεπεράσ(ουν|ει)|φτάνει ή ξεπερνά",
        "όριο: έως|δεν ξεπερνά",
        "κάτω από|χαμηλότερη",
    ),
    "es": (
        "igual o superior a|al menos",
        "igual o inferior a",
        r"\binferior a|debajo de|\bbajo el mínimo",
    ),
    "fi": ("vähintään", "enintään", r"\balle\b|kylmempää"),
    "fr": (
        "atteint ou dépassé|seuil minimal|atteignent ou dépassent|atteint ou dépasse",
        "seuil maximal|inférieures ou égales",
        r"\bsous\b|plus froid",
    ),
    "it": (
        "raggiunta o superata|soglia minima|pari o superiore a",
        "soglia massima|pari o inferiore a",
        r"\bsotto\b|più freddo",
    ),
    "nb": (r"på eller over|\bminst\b", "på eller under|høyst", r"\bunder\b|kaldere"),
    "nl": (
        "vanaf|minstens|gelijk is aan of hoger",
        "hoogstens|gelijk is aan of lager",
        r"\bonder\b|kouder",
    ),
    "pl": (
        "co najmniej|równe? tej wartości lub wyższ|równa tej wartości lub wyższ",
        "najwyżej|równe tej wartości lub niższ",
        "poniżej|niższa od",
    ),
    "pt": (
        "igual ou superior a|pelo menos",
        "igual ou inferior a",
        r"\binferior a|abaixo d",
    ),
    "ro": (
        "la sau peste|atinge sau depășește",
        "la sau sub|nu depășește",
        r"\bsub\b|mai frig",
    ),
    "sv": (
        r"vid eller över|\bminst\b|lika med eller högre",
        "vid eller under|lika med eller lägre",
        r"\bunder\b|kallare",
    ),
    "tr": (
        "(sınırında|değerde) veya üzerinde",
        "(sınırında|değerde) veya altında",
        r"\baltında\b|daha soğuk",
    ),
}
AT_OR_ABOVE, AT_OR_BELOW, BELOW = range(3)


@pytest.mark.parametrize("language", OTHERS)
def test_limits_mean_the_same(language: str) -> None:
    """The rules use a limit itself, but for the minimum temperature."""
    advice, form = decision.PHRASES[language], texts(language)
    outdoors = conditions.PHRASES[language]
    expected = [
        (advice["at_or_above"], AT_OR_ABOVE),
        (advice["at_least"], AT_OR_ABOVE),
        (advice["hot_room_unknown"], AT_OR_ABOVE),
        (form[f"{LIMITS_FORM}.indoor_pm25_threshold"], AT_OR_ABOVE),
        (form[f"{LIMITS_FORM}.outdoor_pm25_polluted_threshold"], AT_OR_ABOVE),
        (form[f"{LIMITS_FORM}.indoor_humidity_threshold"], AT_OR_ABOVE),
        (advice["at_or_below"], AT_OR_BELOW),
        (form[f"{LIMITS_FORM}.outdoor_pm25_clean_threshold"], AT_OR_BELOW),
        (advice["below"], BELOW),
        (advice["drier_but_cold"], BELOW),
        (outdoors["cold_air"], BELOW),
        (outdoors["brief_cold_air"], BELOW),
        (form[f"{LIMITS_FORM}.min_outdoor_temperature"], BELOW),
    ]
    for text, meaning in expected:
        left, found = text, set()
        # "At or below" has "below" in it, so what is found is taken out.
        for number, words in enumerate(LIMITS[language]):
            left, count = re.subn(words, "", left, flags=re.IGNORECASE)
            if count:
                found.add(number)
        assert found == {meaning}, text
    # An estimate is not a forecast.
    assert advice["outside_estimate"] != advice["outside_forecast"]


# --- Ratings ----------------------------------------------------------------------

# "Less favourable", "unfavourable", "favourable" and "OK", which is the short
# word for less favourable. The first two have the third in them.
RATINGS = {
    "bg": ("по-малко благоприят", "неблагоприят", "благоприят", "приемливо"),
    "da": ("mindre gunstig", "ugunstig", "gunstig|godt", "ok"),
    "de": ("weniger günstig", "ungünstig", "günstig", "ok"),
    "el": ("λιγότερο ευνοϊκ", "ακατάλληλ", "ευνοϊκ|καλ", "αποδεκτ|μέτρι|ανεκτ"),
    "es": ("menos favorable", "desfavorable", "favorable", "aceptable"),
    "fi": ("heikommin suotuisa", "epäsuotuisa", "suotuisa|hyvä", "kohtalainen"),
    "fr": ("moins favorable", "défavorable", "favorable", "correct"),
    "it": ("meno favorevol", "sfavorevol", "favorevol", "accettabile"),
    "nb": ("mindre gunstig", "ugunstig", "gunstig|bra", "ok"),
    "nl": ("minder gunstig", "ongunstig", "gunstig", "oké"),
    "pl": ("mniej korzystn", "niekorzystn", "korzystn", "znośnie"),
    "pt": (
        "menos favoráve(l|is)",
        "desfavoráve(l|is)",
        "favoráve(l|is)",
        "aceitável",
    ),
    "ro": ("mai puțin favorabil", "nefavorabil", "favorabil", "acceptabil"),
    "sv": ("mindre gynnsam", "ogynnsam", "gynnsam|bra", "ok"),
    "tr": ("daha az uygun", "uygun değil", "uygun", "kabul edilebilir"),
}
LEVELS = ("less_favourable", "unfavourable", "favourable")


def rating(language: str, text: str) -> set[int]:
    """Return which ratings a text names."""
    found = set()
    for number, words in enumerate(RATINGS[language]):
        text, count = re.subn(rf"\b({words})", "", text, flags=re.IGNORECASE)
        if count:
            found.add(number)
    return found


@pytest.mark.parametrize("language", OTHERS)
def test_ratings_mean_the_same(language: str) -> None:
    found = 0
    for key, text in texts(language).items():
        level = key.rpartition(".state.")[2]
        if level in LEVELS:
            assert rating(language, text) == {LEVELS.index(level)}, (key, text)
            found += 1
    # Three sensors, each with its state and three attributes.
    assert found == 3 * 4 * len(LEVELS)
    for catalogue in (laundry.PHRASES, riding.PHRASES, conditions.PHRASES):
        phrases = catalogue[language]
        for number, level in enumerate(LEVELS):
            for text in (phrases[f"level_{level}"], phrases[f"start_{level}"]):
                assert rating(language, text) == {number}, text
        for when in ("from", "at", "day"):
            assert rating(language, phrases[f"brief_ok_{when}"]) == {3}
        for when in ("from", "at"):
            assert rating(language, phrases[f"brief_good_{when}"]) == {2}


# --- Capitals ---------------------------------------------------------------------

# Where a language does not capitalize a letter as English does.
FIRST_LETTERS = {"nl": "ij=IJ", "tr": "i=İ,ı=I"}
# A Turkish word has vowels of one kind: "Iç" and "İlık" are "İç" and "Ilık" with
# the capital of the other i.
WRONG_TURKISH_CAPITAL = re.compile(
    r"\bI[^\W\d_aeıioöuü]*[eiöü]|\bIç\b|\bİ[^\W\d_aeıioöuü]*ı"
)


@pytest.mark.parametrize("language", ["en", *OTHERS])
def test_first_letters_are_known_to_every_catalogue(language: str) -> None:
    for name in ("advice", "laundry", "riding", "conditions"):
        own = CATALOGUES[name][language]["first_letters"]
        assert own == FIRST_LETTERS.get(language, ""), name


@pytest.mark.parametrize("language", OTHERS)
def test_a_line_begins_with_a_capital(language: str) -> None:
    lines = {
        sample.say(words_for(sample, language)) or ""
        for sample in samples()
        if sample.kind != "text"
    }
    for line in lines:
        assert not line[0].islower(), line
    if language == "tr":
        assert any(line.startswith("İç ortam") for line in lines)
    if language == "nl":
        assert any(line.startswith("IJ") for line in lines)


def test_no_turkish_word_has_the_capital_of_the_other_i() -> None:
    assert WRONG_TURKISH_CAPITAL.search("Iç ortam")
    assert WRONG_TURKISH_CAPITAL.search("İlık")
    assert not WRONG_TURKISH_CAPITAL.search("İç ortam, Ilık, İki, Islak")
    said = [text for _, text in all_texts("tr")]
    said += [sample.say(words_for(sample, "tr")) or "" for sample in samples()]
    for name in BLUEPRINT_NAMES:
        said += blueprint_words(name)["tr"].values()
    for text in said:
        assert not WRONG_TURKISH_CAPITAL.search(text), text


@pytest.mark.parametrize(
    ("language", "values", "reason"),
    [
        # German nouns keep their capital, adjectives do not.
        ("de", {"precipitationProbability": 30}, "Regenrisiko"),
        ("de", {"icon": "50d", "conditionId": 711}, "Rauch"),
        ("de", {"temperature": 10, "dewPoint": 1}, "kühle Luft"),
        ("fr", {"precipitationProbability": 30}, "risque de pluie"),
        ("tr", {"precipitationProbability": 30}, "yağmur riski"),
    ],
)
def test_a_reason_inside_a_line(
    language: str, values: dict[str, Any], reason: str
) -> None:
    weather = answer([entry(index, **values) for index in range(9)], daylight=LIGHT)
    said = laundry_on(
        planned(weather), day=NOW.date(), now=NOW, phrases=laundry.PHRASES[language]
    )
    assert said is not None
    assert said.endswith(f": {reason}")


# --- The limits form ---------------------------------------------------------------

# Home Assistant writes the label of a number field inside the field, at the size
# of the value while it is empty, and wraps it onto the value and the unit where it
# is too long. These many letters were seen to fit a phone of 320 px in every
# language; "μg/m³" takes more room than "%" and "°C".
LONGEST_LABELS = {
    "indoor_pm25_threshold": 24,
    "outdoor_pm25_clean_threshold": 24,
    "outdoor_pm25_polluted_threshold": 24,
    "min_outdoor_temperature": 28,
    "indoor_humidity_threshold": 28,
}


@pytest.mark.parametrize("language", ["en", *OTHERS])
def test_labels_of_the_limits_fit_a_phone(language: str) -> None:
    form = texts(language)
    labels = {
        key: form[f"options.step.init.sections.limits.data.{key}"]
        for key in LONGEST_LABELS
    }
    for key, label in labels.items():
        assert len(label) <= LONGEST_LABELS[key], label
    assert len(set(labels.values())) == len(labels)

    # Whoever reads the name of a field elsewhere has to find it in the form.
    low, high = (
        labels[f"outdoor_pm25_{kind}_threshold"] for kind in ("clean", "polluted")
    )
    humidity = labels["indoor_humidity_threshold"]
    error = form["options.error.clean_above_polluted"]
    assert 0 <= error.find(low) < error.find(high), error
    assert humidity in form["options.step.init.data_description.indoor_humidity"]
    assert humidity == form["config.step.humidity.data.indoor_humidity_threshold"]


# --- Sentences put together -------------------------------------------------------

# "Conditions", where the ratings of the outdoor air are plural adjectives that
# need the noun beside them. In English, German, Dutch and Turkish they do not.
CONDITIONS_NOUN = {
    "bg": "Условия",
    "da": "Forhold",
    "el": "Συνθήκες",
    "es": "Condiciones",
    "fi": "Olosuhteet",
    "fr": "Conditions",
    "it": "Condizioni",
    "nb": "Forhold",
    "pl": "Warunki",
    "pt": "Condições",
    "ro": "Condiții",
    "sv": "Förhållanden",
}


@needs_node
@pytest.mark.parametrize("language", ["en", *OTHERS])
def test_the_warning_about_the_outdoor_air_is_whole(language: str) -> None:
    told = blueprint_words("ventilation_recommendation")[language]["outdoors"]
    assert told == card_texts()[language]["outdoorsNow"]
    assert told.startswith(CONDITIONS_NOUN.get(language, ""))
    assert (language in CONDITIONS_NOUN) == (language not in ("en", "de", "nl", "tr"))


def test_near_freezing_is_true_in_fahrenheit() -> None:
    """Freezing is 32 °F, so no phrase may call it zero."""
    for language in ("en", *OTHERS):
        for name in ("laundry", "riding", "conditions"):
            for key, text in CATALOGUES[name][language].items():
                if "freez" in key or "ice" in key or "cold" in key:
                    zero = r"\b(cero|zero|zéro|null|noll|nul|nulla|μηδέν|нула|sıfır)\b"
                    assert not re.search(zero, text, re.IGNORECASE), text


@pytest.mark.parametrize("language", ["en", *OTHERS])
def test_squalls_and_gusts_are_told_apart(language: str) -> None:
    """Both can be named in one line."""
    phrases = laundry.PHRASES[language]
    assert phrases["type_squall"].casefold() != phrases["brief_gusts"].casefold()


def test_romanian_names_unchecked_data_without_an_article() -> None:
    for name in ("laundry", "riding", "conditions"):
        for key, text in CATALOGUES[name]["ro"].items():
            if key.startswith("check_") and " " not in text:
                assert not re.search(r"(ile|ele|ul|tatea)$", text), (name, key, text)


@pytest.mark.parametrize(
    ("language", "summary"),
    [
        ("en", "Start by tomorrow 08:00"),
        ("el", "Εκκίνηση το αργότερο: αύριο στις 08:00"),
        ("es", "Salida límite: mañana a las 08:00"),
        ("it", "Partenza al più tardi: domani alle 08:00"),
        ("pl", "Wyjazd najpóźniej: jutro o 08:00"),
        ("pt", "Saída o mais tardar: amanhã às 08:00"),
        ("ro", "Plecare cel târziu: mâine la 08:00"),
    ],
)
def test_a_last_start_on_another_day(language: str, summary: str) -> None:
    # No sun times, so that the night does not end the good weather, and rain at last.
    ride = riding_plan(LATE, members={"daylight": []}, h20=RAIN)
    said = summarize_motorcycle(ride, now=LATE, phrases=riding.PHRASES[language])
    assert f" · {summary} · " in f"{said} · ", said


@pytest.mark.parametrize("language", ["en", *OTHERS])
def test_a_number_stays_with_its_unit(language: str) -> None:
    """A line of a form does not end between the two."""
    for key, text in texts(language).items():
        assert not re.search(r"\d (°|%|km\b)", text), (key, text)


# --- What the sensors are said to do ----------------------------------------------

# Outdoor heat, indoor temperature and humidity, as the forms and notices name them.
HEAT_TEMPERATURE_HUMIDITY = {
    "bg": ("горещин", "температур", "влажност"),
    "da": ("varme", "temperatur", "fugtighed"),
    "de": ("Hitze", "Temperatur", "Luftfeuchtigkeit"),
    "el": ("ζέστη", "θερμοκρασία", "υγρασία"),
    "en": ("heat", "temperature", "humidity"),
    "es": ("calor", "temperatura", "humedad"),
    "fi": ("kuumuu", "lämpötila", "kosteu"),
    "fr": ("chaleur", "température", "humidité"),
    "it": ("caldo", "temperatura", "umidità"),
    "nb": ("varme", "temperatur", "luftfuktighet"),
    "nl": ("hitte", "temperatuur", "luchtvochtigheid"),
    "pl": ("upał", "temperatur", "wilgotnoś"),
    "pt": ("calor", "temperatura", "humidade"),
    "ro": ("căldur", "temperatur", "umidit"),
    "sv": ("värme", "temperatur", "luftfuktighet"),
    "tr": ("sıcağı", "sıcaklı", "nem"),
}


@pytest.mark.parametrize("language", ["en", *OTHERS])
def test_the_form_says_what_each_sensor_does_without_a_humidity_limit(
    language: str,
) -> None:
    """The temperature then still counts in the heat: `test_heat.py`."""
    heat, *_ = HEAT_TEMPERATURE_HUMIDITY[language]
    form = texts(language)
    for key in ("options.step.init", "config.step.humidity"):
        assert heat in form[f"{key}.description"]


@pytest.mark.parametrize("language", ["en", *OTHERS])
def test_notices_tell_a_silent_pm25_sensor_from_none(language: str) -> None:
    """Advice against humidity needs no PM2.5 sensor, but not a silent one either.

    `test_silent_pm25_sensor_is_not_the_same_as_none` has the rule.
    """
    _, temperature, humidity = HEAT_TEMPERATURE_HUMIDITY[language]
    form = texts(language)
    for problem in ("missing", "disabled", "replaced"):
        notice = form[f"issues.indoor_sensor_{problem}.description"]
        told = notice.partition("\n\n")[0].casefold()
        silent = told.index("pm2.5")
        # First that one PM2.5 sensor ends all advice, then what humidity needs.
        assert silent < told.rindex(humidity.casefold()), told
        assert silent < told.rindex(temperature.casefold()), told
    field = form["options.step.init.data_description.indoor_pm25"]
    assert humidity.casefold() in re.split(r"[.;·] ", field)[-1].casefold(), field


@pytest.mark.parametrize("language", ["en", *OTHERS])
def test_an_amount_too_small_to_show_is_said_once_to_be_less(language: str) -> None:
    """Never "up to <0.01 in"."""
    phrases = laundry.PHRASES[language]
    wet = {"precipitationProbability": None, "precipitationAmount": 0.1}
    weather = answer([entry(index, **wet) for index in range(9)], daylight=LIGHT)
    said = explain_laundry(
        planned(weather), now=NOW, units=Units(precipitation="in"), phrases=phrases
    )
    assert "<" not in said
    amount = "0.01" if language == "en" else phrases["decimal_point"].join(("0", "01"))
    assert phrases["rain_trace"].format(amount=f"{amount} in") in said


@pytest.mark.parametrize("language", ["en", *OTHERS])
def test_the_way_to_a_page_is_written_alike(language: str) -> None:
    for key, text in texts(language).items():
        assert " > " not in text, (key, text)
