"""Whose data an entity shows, in the language of the other texts."""

from collections.abc import Mapping
from typing import TypedDict

from .conditions import OPEN_METEO, OPEN_WEATHER

ENGLISH: Mapping[str, str] = {
    # Open-Meteo's data is passed on under CC BY 4.0. A SkyLuma server reshapes
    # it on the way, which the licence wants said.
    "adapted": ", adapted by SkyLuma",
    "open_meteo": "Weather data by Open-Meteo.com (CC BY 4.0)",
    "open_weather": "Weather data by OpenWeather, provided through SkyLuma",
    "other": "Weather data provided through SkyLuma",
    "uv": "UV index from CAMS by Open-Meteo.com (CC BY 4.0)",
    "air_quality": "Air quality forecast from CAMS by Open-Meteo.com (CC BY 4.0)",
    "environment": (
        "Air quality, UV and pollen forecast from CAMS by Open-Meteo.com (CC BY 4.0)"
    ),
    # A level is SkyLuma's reading of the forecast, and must not pass for more.
    "pollen_levels": (
        "Pollen levels are SkyLuma's, from the forecast's daily mean with the "
        "MeteoSwiss classes: a model estimate, not a measurement and not an "
        "official warning."
    ),
}
GREEK: Mapping[str, str] = {
    "adapted": ", με επεξεργασία από το SkyLuma",
    "open_meteo": "Δεδομένα καιρού από το Open-Meteo.com (CC BY 4.0)",
    "open_weather": "Δεδομένα καιρού από το OpenWeather, μέσω του SkyLuma",
    "other": "Δεδομένα καιρού μέσω του SkyLuma",
    "uv": "Δείκτης UV από το CAMS μέσω του Open-Meteo.com (CC BY 4.0)",
    "air_quality": (
        "Πρόγνωση ποιότητας αέρα από το CAMS μέσω του Open-Meteo.com (CC BY 4.0)"
    ),
    "environment": (
        "Πρόγνωση ποιότητας αέρα, UV και γύρης από το CAMS μέσω του "
        "Open-Meteo.com (CC BY 4.0)"
    ),
    "pollen_levels": (
        "Τα επίπεδα γύρης υπολογίζονται από το SkyLuma με βάση τη μέση ημερήσια "
        "τιμή της πρόγνωσης και τις κλίμακες της MeteoSwiss: είναι εκτίμηση "
        "μοντέλου, όχι μέτρηση ούτε επίσημη προειδοποίηση."
    ),
}
_WORDS: Mapping[str, Mapping[str, str]] = {"en": ENGLISH, "el": GREEK}


class Credit(TypedDict):
    """How a source is named.

    `direct` says that Open-Meteo was asked itself, not a SkyLuma server.
    """

    direct: bool
    language: str


def _say(key: str, language: str, *, adapted: bool = False) -> str:
    words = {**ENGLISH, **_WORDS.get(language, ENGLISH)}
    return words[key] + (words["adapted"] if adapted else "")


def weather_source(provider: str, *, direct: bool, language: str) -> str:
    """Return whose weather is shown, without a full stop."""
    if provider == OPEN_METEO:
        return _say("open_meteo", language, adapted=not direct)
    return _say("open_weather" if provider == OPEN_WEATHER else "other", language)


def uv_source(*, direct: bool, language: str) -> str:
    """Return whose UV index is shown: the air-quality forecast's."""
    return _say("uv", language, adapted=not direct)


def air_quality_source(*, direct: bool, language: str) -> str:
    """Return whose air quality is judged, without a full stop."""
    return _say("air_quality", language, adapted=not direct)


def environment_source(*, direct: bool, language: str) -> str:
    """Return whose air quality, UV index and pollen are shown."""
    return f"{_say('environment', language, adapted=not direct)}."


def pollen_level_source(*, direct: bool, language: str) -> str:
    """Return whose pollen levels are shown, and what they are."""
    source = environment_source(direct=direct, language=language)
    return f"{source} {_say('pollen_levels', language)}"
