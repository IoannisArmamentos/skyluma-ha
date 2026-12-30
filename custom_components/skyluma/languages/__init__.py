"""The words of SkyLuma in every language but English, one module for each.

Nothing here decides anything or knows Home Assistant. The English words are
beside the code that says them. A new language is a module, its line below and
what docs/architecture.md lists under "Units and language".
"""

from collections.abc import Mapping

from . import bg, da, de, el, es, fi, fr, it, nb, nl, pl, pt, ro, sv, tr
from .words import Words, capitalized, uncapitalized

__all__ = ["LANGUAGES", "Words", "capitalized", "spoken", "uncapitalized"]

LANGUAGES: Mapping[str, Words] = {
    "el": el.WORDS,
    "de": de.WORDS,
    "es": es.WORDS,
    "fr": fr.WORDS,
    "it": it.WORDS,
    "pt": pt.WORDS,
    "nl": nl.WORDS,
    "sv": sv.WORDS,
    "da": da.WORDS,
    "nb": nb.WORDS,
    "fi": fi.WORDS,
    "pl": pl.WORDS,
    "ro": ro.WORDS,
    "bg": bg.WORDS,
    "tr": tr.WORDS,
}

# Norwegian is Bokmål here, whichever of its names Home Assistant has it by.
_SAME = {"nn": "nb", "no": "nb"}


def spoken(language: str) -> str:
    """Return the language of a code of Home Assistant, without its region."""
    code = language.partition("-")[0]
    return _SAME.get(code, code)
