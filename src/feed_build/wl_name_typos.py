"""A WL street name missing one of its double letters: put it back before anything reads the text.

WL's display ticker of 24.11.2026 read "11: Schadhafter Zug Betrieb ab
Grillgase" for the stop Grillgasse (lines 6, 11, 71). The masking knew
"Grillgasse", not "Grillgase", so the model translated the word: "Grill
Gases" (KI-Wächter, issue #2226). A name that is a street of the station
directory with one letter of a double letter missing ("Grillgase",
"Rochusgase", "Kundmangasse") is that street; the double letter goes back.
Only street names count, whose last part is a street word ("gasse",
"straße", "platz" …), and only when the short form is no name of its own,
so a real word ("Gase", "Abgase") never changes.

A spacing accent typed inside a word goes too: WL's ticker of 11.12.2026
read "O: Rettungseinsatz Züge ha´lten bei Linie 11". The stop rule did not
know "ha´lten", the English feed read "Trains were on line 11" (KI-Wächter,
issue #2260), and the German feed showed the typo. German writes no "´" or
"`" between two letters, so one there is a slip of the keyboard
(:func:`repair_stray_accents`); an apostrophe ("Josef's") is another
character and stays.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from functools import lru_cache

__all__ = ["repair_dropped_double_letters", "dropped_double_letter_forms", "repair_stray_accents", "repair_wl_typos"]

_STREET_NAME_RE = re.compile(
    r"[A-ZÄÖÜ][\w-]*(?:gasse|straße|platz|weg|gürtel|ring|allee|kai|brücke|zeile|markt|steig|lände)",
)
_MIN_LENGTH = 8


def dropped_double_letter_forms(names: Iterable[str]) -> dict[str, str]:
    """Each street name of *names* with one double letter halved, mapped to the name."""
    streets = {token for name in names for token in _STREET_NAME_RE.findall(name) if len(token) >= _MIN_LENGTH}
    forms: dict[str, str] = {}
    for street in streets:
        for index in range(1, len(street)):
            if street[index] == street[index - 1] and street[index].isalpha():
                short = street[:index] + street[index + 1 :]
                if short not in streets:
                    forms.setdefault(short, street)
    return forms


@lru_cache(maxsize=1)
def _directory_forms() -> tuple[dict[str, str], re.Pattern[str] | None]:
    try:
        from ..utils.stations import _station_entries
    except ImportError:  # pragma: no cover - the directory helper ships with the package
        return {}, None
    names: list[str] = []
    for entry in _station_entries():
        names.append(str(entry.get("name") or ""))
        names.extend(str(stop.get("name") or "") for stop in entry.get("wl_stops") or [] if isinstance(stop, dict))
    forms = dropped_double_letter_forms(names)
    if not forms:
        return forms, None
    return forms, re.compile(r"\b(?:" + "|".join(map(re.escape, sorted(forms, key=len, reverse=True))) + r")\b")


def repair_dropped_double_letters(text: str) -> str:
    """*text* with a street name that lost one of its double letters restored (see module doc)."""
    if not text:
        return text
    forms, pattern = _directory_forms()
    if pattern is None:
        return text
    return pattern.sub(lambda match: forms[match.group()], text)


# A spacing acute or grave accent between two letters ("ha´lten").
_STRAY_ACCENT_RE: re.Pattern[str] = re.compile(r"(?<=[^\W\d_])[´`](?=[^\W\d_])")


def repair_stray_accents(text: str) -> str:
    """*text* without a spacing accent typed inside a word (see module doc)."""
    return _STRAY_ACCENT_RE.sub("", text) if text else text


def repair_wl_typos(text: str) -> str:
    """*text* with WL's typing slips repaired: stray accents, then halved double letters."""
    return repair_dropped_double_letters(repair_stray_accents(text))
