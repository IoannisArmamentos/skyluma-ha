"""What a language module holds, and how the first letter of a phrase changes."""

from collections.abc import Mapping
from dataclasses import dataclass, field

type Catalogue = Mapping[str, str]


@dataclass(frozen=True, slots=True, kw_only=True)
class Words:
    """The words of one language, by the keys of the English catalogues.

    What is left out, a phrase or a whole catalogue, is said in English.
    """

    decision: Catalogue = field(default_factory=dict)
    # What differs for a location that asks Open-Meteo itself.
    direct: Catalogue = field(default_factory=dict)
    laundry: Catalogue = field(default_factory=dict)
    motorcycle: Catalogue = field(default_factory=dict)
    ventilation: Catalogue = field(default_factory=dict)
    credits: Catalogue = field(default_factory=dict)
    # What a new location without a name of its own is called.
    place: str = ""


def _pairs(letters: str) -> list[tuple[str, str]]:
    """Return the letters of "ij=IJ,i=I" as pairs of small and capital."""
    pairs = (pair.partition("=") for pair in letters.split(",") if pair)
    return [(small, capital) for small, _, capital in pairs]


def capitalized(text: str, letters: str) -> str:
    """Return the text as it begins a line.

    `letters` are those a language does not capitalize as English does.
    """
    for small, capital in _pairs(letters):
        if text.startswith(small):
            return capital + text[len(small) :]
    return text[:1].upper() + text[1:]


def uncapitalized(text: str, letters: str, nouns: str) -> str:
    """Return the text as it stands inside a line.

    `nouns` are the first words that keep their capital there.
    """
    if text.replace(",", " ").split(" ")[0] in nouns.split(","):
        return text
    for small, capital in _pairs(letters):
        if text.startswith(capital):
            return small + text[len(capital) :]
    return text[:1].lower() + text[1:]
