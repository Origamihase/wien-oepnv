"""WL's "mit der U6 von Floridsdorf", written as "mit der U6 ab Floridsdorf".

"von" in front of a place names an origin or an owner. Behind something that
runs it is the origin, but the model reads line and place as owner and thing:
"Sie erreichen die Station Neue Donau mit der U6 von Floridsdorf." stood in
the EN feed as "You can reach the station Neue Donau with the U6 of
Floridsdorf." (KI-Wächter issue #2277), and "Die Züge von Floridsdorf" becomes
"Floridsdorf trains", which English reads as the trains to Floridsdorf.
"ab" has the origin as its one meaning: in 200 probes with the real model
"von" came back as "from" 153 times and "ab" every time.

The rule is the position, not a list of sentences: a line, a vehicle, a ride
or the traffic, "von" or "vom", and a place the masker knows as a name. Where
the model gets the origin right the text stays: with its destination ("von
Floridsdorf bis Handelskai", "nach Siebenhirten"), with "aus" or "kommend"
behind the place, and with a noun in front of it ("von der Haltestelle
Donaumarina U"). EN only; the German feed keeps WL's words.
"""

from __future__ import annotations

import re

from .entities import _MAIN_STATION_RE, _PLACE_NAME_ENTITY_RE, _STATION_NOUN_NAME_RE, _STREET_SUFFIX_RE
from .masking import _station_entity_pattern

__all__ = ["_origin_as_ab"]

_LINE = r"(?:U[1-6][A-Z]?|(?:S|R|REX|CJX) ?[1-9]\d?|N?[1-9]\d{0,2}[A-Z]{0,2}|(?<=Linie )[DO])"
# What runs, by the last part of its word: "Ersatzbus", "Retourfahrt",
# "Schienenersatzverkehr". "Zug" stands alone, an "Aufzug" stays in its station.
_RUNS = (
    _LINE + r"|(?:S-|U-|Straßen|Schnell|Badner )[Bb]ahn|WLB|Zug|Zügen?|\w*[Bb]us(?:sen?)?"
    r"|\w*[Ff]ahrt(?:en)?|\w*[Vv]erkehr"
)
_ORIGIN_RE: re.Pattern[str] = re.compile(
    rf"(?<![\w-])(?P<runs>{_RUNS}) vo[nm] (?P<article>(?:der|den|dem) )?(?=[^\W\d_a-z])"
)
# The point of "bzw." and "St." does not end the sentence.
_ORIGIN_IS_CLEAR_RE: re.Pattern[str] = re.compile(
    r"(?: [SU])* (?:aus|her)\b|(?:[^.;:!?]|(?:bzw|St)\.)*\b(?:bis|nach|kommend)\b"
)


def _place_end(text: str, start: int) -> int | None:
    """Where the place name that opens at *start* ends, ``None`` when none does."""
    for pattern in (
        _station_entity_pattern(), _STREET_SUFFIX_RE, _MAIN_STATION_RE, _PLACE_NAME_ENTITY_RE, _STATION_NOUN_NAME_RE
    ):
        match = pattern.match(text, start) if pattern is not None else None
        if match is not None:
            return match.end()
    return None


def _origin_as_ab(text: str) -> str:
    """Rewrite "U6 von Floridsdorf" into "U6 ab Floridsdorf" (see module doc)."""

    def _swap(match: re.Match[str]) -> str:
        end = _place_end(text, match.end())
        if end is None or _ORIGIN_IS_CLEAR_RE.match(text, end):
            return match.group(0)
        return f"{match['runs']} ab {match['article'] or ''}"

    return _ORIGIN_RE.sub(_swap, text)
