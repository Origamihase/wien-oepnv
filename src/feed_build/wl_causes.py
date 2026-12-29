"""What a WL cause says: an incident or a measure, WL's synonyms and the display's cut words.

Moved verbatim out of ``wl_tickers`` on 2026-12-29, which reached the limit of
650 lines for a part of the feed build. Pure functions on the cause's text;
``wl_tickers`` reads the cause out of a ticker.
"""

from __future__ import annotations

import re

from ..feed.glossary import _GLOSSARY_BASE, _GLOSSARY_BY_SOURCE
from ..utils.text import names_planned_measure

__all__ = ["_names_incident", "_cause_key"]


# WL causes that name the measure, not a reason: "N71: Ersatzverkehr Busse
# halten …", "31: Kein Betrieb …" (the parser reads "Kein"), "26E: Busse
# halten Satzingerweg 41", "27: Linie 25 in Tokiostraße benützen", "40/41/42:
# Derzeit kein Linienbetrieb", "12: Betrieb ab Franz-Josefs-Bahnhof" (a title
# without a cause reads as one). Over the WL cache since July 2026 such
# messages began on a full hour; they keep the clock rule
# (:func:`time_line._scheduled_clock`).
_MEASURE_CAUSE_RE = re.compile(
    r"^(?:ersatz(?:verkehr|bus)|(?:derzeit\s+)?kein|(?:busse|züge)\s+halten|linie\b.*\bbenützen"
    r"|betrieb\s+(?:ab|über|bis|nur|zwischen)|umleitung)\b",
    re.IGNORECASE,
)


def _names_incident(cause: str) -> bool:
    """Whether *cause* names an incident: set, no planned measure, no measure word."""
    cause = cause.strip()
    return bool(cause) and not names_planned_measure(cause) and not _MEASURE_CAUSE_RE.match(cause)


# WL names one incident differently on the display and in the long message.
# Within one publication window, cache since September: "Schadhafter Zug"
# beside "Schadhaftes Fahrzeug" 14 times, "Fremdunfall" or "Verkehrsunfall"
# beside "Fremder Verkehrsunfall" 9, "Beschädigte Oberleitung" beside
# "Oberleitungsgebrechen" 6, "Schadhafter Bus" beside "Schadhaftes
# Fahrzeug" once, "Gasrohrbruch" beside "Gasrohrgebrechen" (2026-10-11).
# Only what WL wrote side by side; "Bauarbeiten" and
# "Gleisbauarbeiten" can be two sites and stay apart.
_CAUSE_SYNONYMS: dict[str, str] = {
    "schadhafter zug": "schadhaftes fahrzeug",
    "schadhafter bus": "schadhaftes fahrzeug",
    "fremdunfall": "fremder verkehrsunfall",
    "verkehrsunfall": "fremder verkehrsunfall",
    "beschädigte oberleitung": "oberleitungsgebrechen",
    "oberleitungsgebr": "oberleitungsgebrechen",
    "rettungseinatz": "rettungseinsatz",
    "gasrohrbruch": "gasrohrgebrechen",
    # "62: Beschädigte Oberleitung" beside "62: Fahrleitungsschaden Betrieb
    # ab Hofwiesengasse" four minutes later (2026-10-28).
    "fahrleitungsschaden": "oberleitungsgebrechen",
}


def _same_translation() -> dict[str, str]:
    """The causes the glossary renders with one English term, each mapped to the first term listed.

    "13A: Wasserrohrbruch, Wasserrohrgebrechen" (2026-11-05 20:31 to 06.11.
    05:30): the display wrote "Wasserrohrbruch", the long message
    "Wasserrohrgebrechen", and the English title read "Burst water pipe,
    burst water pipe" — ``src/feed/glossary.py`` renders both as "burst
    water pipe". Two causes the English feed cannot tell apart are one
    cause, and the glossary says which ("Reparaturarbeiten" and
    "Instandsetzungsarbeiten", "Oberleitungsstörung" and
    "Fahrleitungsgebrechen"). Operator decision 2026-11-06.
    """
    first_for: dict[str, str] = {}
    alike: dict[str, str] = {}
    for german, english in {**_GLOSSARY_BASE, **_GLOSSARY_BY_SOURCE.get("Wiener Linien", {})}.items():
        key = " ".join(german.casefold().split())
        first = first_for.setdefault(" ".join(english.casefold().split()), key)
        if first != key:
            alike[key] = first
    return alike


_SAME_TRANSLATION: dict[str, str] = _same_translation()


def _cause_key(cause: str) -> str:
    """*cause* for comparison: casefolded, one space, WL's synonyms and the glossary's resolved.

    Both maps are applied twice: a synonym can lead into a glossary group
    ("Fahrleitungsschaden" → "Oberleitungsgebrechen" → "Oberleitungsstörung")
    and a glossary group into a synonym ("Schadhaftem Zug" → "Schadhafter
    Zug" → "Schadhaftes Fahrzeug").
    """
    return _expanded_abbreviation(_resolved(" ".join(cause.casefold().split())))


def _resolved(key: str) -> str:
    """*key* with WL's synonyms and the glossary's groups resolved, twice (see above)."""
    for _ in range(2):
        key = _CAUSE_SYNONYMS.get(key, key)
        key = _SAME_TRANSLATION.get(key, key)
    return key


# WL's display cuts a long cause to fit its line: "12: Fahrleitungsgebr."
# and "2: Fahrleitungsgebr" stood beside the long message "2/12/31:
# Beschädigte Oberleitung durch einen LKW" on 2026-11-09 from 12:30 to 14:30
# Vienna time, and "12: Fahrleitungsgebr, Beschädigte Oberleitung" read as
# two causes on 2026-11-05. A cause the synonyms and the glossary do not
# know is written out when, without a closing period and with at least six
# letters, it opens the causes of exactly one group ("fahrleitungsgebr" →
# "fahrleitungsgebrechen" → "oberleitungsstörung"); one that opens two
# groups stays as WL wrote it. A rule for every cut cause, not a list of
# cut words (operator decision 2026-11-10, card "Zusammenfassen prüfen").
_MIN_ABBREVIATION = 6


def _known_causes() -> frozenset[str]:
    """Every cause the synonyms and the glossary know, casefolded."""
    glossary = {**_GLOSSARY_BASE, **_GLOSSARY_BY_SOURCE.get("Wiener Linien", {})}
    return frozenset({*_CAUSE_SYNONYMS, *_CAUSE_SYNONYMS.values(), *(" ".join(g.casefold().split()) for g in glossary)})


_KNOWN_CAUSES = _known_causes()


def _expanded_abbreviation(key: str) -> str:
    """*key* written out when WL's display cut it (see above)."""
    if key in _KNOWN_CAUSES:
        return key
    stem = key.rstrip(". ")
    if len(stem) < _MIN_ABBREVIATION:
        return key
    groups = {_resolved(name) for name in _KNOWN_CAUSES if name.startswith(stem)}
    return groups.pop() if len(groups) == 1 else key
