"""Name forms of the station directory that the masker shields besides the names themselves.

Split from ``masking.py`` (650-line limit of its parts, ``tests/test_build_feed_bindings.py``)
on 2026-12-03, when WL's hyphen and space spellings of one stop came in
(``_HYPHEN_IN_NAME_RE``); ``masking`` re-imports every name.
"""

from __future__ import annotations

import re
from typing import Any

from ..utils.name_letters import latin_names
from ..utils.wl_stop_markers import without_stop_markers

__all__ = [
    "_station_comma_forms", "_ALIAS_NOISE_RE", "_STATION_ABBREVIATION_RE", "_station_written_out_forms",
    "_WL_STOP_NOISE_RE", "_HYPHEN_IN_NAME_RE", "_wl_stop_names", "station_name_pattern",
]


# The hyphen between the two named parts of a stop (``Burggasse-Stadthalle``,
# ``Währinger Straße-Volksoper``): a word of four letters or more on either
# side. Only names with a single hyphen get a comma form, so
# ``Franz-Josefs-Bahnhof`` and other hyphenated names stay whole.
_STATION_PART_HYPHEN_RE: re.Pattern[str] = re.compile(latin_names(
    r"(?<=[a-zäöüß]{4})-(?=[A-ZÄÖÜ][a-zäöüß]{3})"
))


def _station_comma_forms(variants: set[str]) -> set[str]:
    """The comma forms WL's realtime texts use for two-part stop names.

    The directory writes ``Burggasse-Stadthalle``, a WL notice "Richtung
    Burggasse, Stadthalle". Without this form only the street half was
    shielded and the model rendered the rest, "Burggasse, city hall"
    (2026-10-01, EN audit 2026-10-03).
    """
    forms: set[str] = set()
    for variant in variants:
        if variant.count("-") != 1:
            continue
        comma_form = _STATION_PART_HYPHEN_RE.sub(", ", variant)
        if comma_form != variant:
            forms.add(comma_form)
    return forms


# Aliases that look like a noise-prefixed station ("Bahnhof X", "Bf X",
# "Station X", …) are skipped — those are spelling variants of the
# canonical name, not user-facing short forms. The match is
# case-insensitive and bounded by ``\b`` so the regex does not eat
# fragments of legitimate words ("Bahnhofstraße" stays untouched).
_ALIAS_NOISE_RE: re.Pattern[str] = re.compile(
    r"(?i)\b(?:Bahnhof|Bahnst|Bahnhst|Bhf|Bf|Hbf|Station|Hp|hl\.?\s*st\.?)\b"
)


# WL's stop directory abbreviates "Bahnhof" ("Bhf. Meidling", "Bhf. Hütteldorf",
# "Bhf. Atzgersdorf S, Knotzenbachgasse": ten names in data/stations.json),
# its notices write the name out: "Haltestellenverlegung der Linie 15A in
# Richtung Bahnhof Meidling S U, Schedifkaplatz" (2026-11-05). Only
# "Meidling" was shielded, and the model made "Station Meidling" of the
# stop's name (finding of the KI watcher, 2026-11-06). The written-out and
# the dotless form stand for the same name. A "Bahnhof" in front of a stop
# the directory names without it ("Bahnhof Heiligenstadt") stays running
# text, as every other word does.
_STATION_ABBREVIATION_RE: re.Pattern[str] = re.compile(r"^(?P<wien>(?:Wien )?)Bhf\.? (?=\S)")


def _station_written_out_forms(variants: set[str]) -> set[str]:
    """``Bahnhof Meidling`` and ``Bhf Meidling`` for WL's ``Bhf. Meidling`` (see above)."""
    forms: set[str] = set()
    for variant in variants:
        match = _STATION_ABBREVIATION_RE.match(variant)
        if match is None:
            continue
        rest = variant[match.end():]
        forms.add(f"{match['wien']}Bahnhof {rest}")
        forms.add(f"{match['wien']}Bhf {rest}")
    return forms


# WL's own name of a stop has two parts, place and stop ("Laaer Berg, Kurpark
# Nordosteingang", "Atzgersdorf, Friedhof", "Liesing, Feuerwache"), and WL's
# texts write it so ("Haltestellenverlegung der Linie 68A in Richtung Laaer
# Berg, Nordosteingang"). The directory's name of the entry is another one
# ("Wien Kurpark Nordosteingang (WL)"), so only the place was shielded and the
# model rendered the rest: "towards Laaer Berg, northeast entrance" (finding
# of the KI watcher, 08.11.2026). 79 such names of Vienna entries were not
# shielded. A direction may drop the leading words of the second part
# ("Laaer Berg, Nordosteingang" for "Laaer Berg, Kurpark Nordosteingang");
# that short form stands for the same stop and keeps its place in front, so
# it matches only after "Laaer Berg, ".
_WL_STOP_NOISE_RE: re.Pattern[str] = re.compile(r"\s*(?:\([^)]*\)|[←→]+)\s*")


_HYPHEN_IN_NAME_RE: re.Pattern[str] = re.compile(r"(?<=[A-Za-zÄÖÜäöüß])-(?=[A-ZÄÖÜ])")


# A stop with a name of one part is a name like the two-part ones, but the
# directory often files it under another stop of the same place: "Maurer
# Lange Gasse" under "Wien Valentingasse (WL)", "Messe" under "Wien
# Messe-Prater (WL)". Of the first only "Lange Gasse" was shielded, a stop of
# the 8th district, and the EN feed read "redirected via the Lange Gasse and
# Rodauner Straße masons" (60A, KI-Wächter issue #2285, 29.12.2026); the
# second read "no service between fair and Donaumarina". Left out: a name with
# a digit is a platform ("Kagran U 26A", "Abstellplatz der Linie 74A") or a
# gate, which has its own pass; a pair with a slash is two names, each
# shielded on its own; and "Bahnhof X" stays running text (operator decision
# 2026-10-16), as with the aliases.
_NO_STOP_NAME_RE: re.Pattern[str] = re.compile(r"[\d/]")


def _wl_stop_names(entry: dict[str, Any]) -> set[str]:
    """The names of *entry*'s stops as WL writes and as the feed shows them, and their short forms (see above)."""
    forms: set[str] = set()
    stops = entry.get("wl_stops")
    if not isinstance(stops, list):
        return forms
    for stop in stops:
        raw = stop.get("name") if isinstance(stop, dict) else None
        if not isinstance(raw, str):
            continue
        written = " ".join(_WL_STOP_NOISE_RE.sub(" ", raw).split()).strip(" ,")
        # The feed drops WL's "S" and "U" behind a stop, and the English
        # text is made from the feed's.
        shown = without_stop_markers(written)
        if ", " in written:
            forms |= _two_part_forms(written) | _two_part_forms(shown)
        elif len(shown) >= 4 and not _NO_STOP_NAME_RE.search(shown) and not _ALIAS_NOISE_RE.search(shown):
            forms.add(shown)
    return forms


def _two_part_forms(name: str) -> set[str]:
    """The two-part *name* ("place, stop") and the forms WL's texts use for it (see above)."""
    place, _, rest = name.partition(", ")
    if len(place) < 4 or not rest or "," in rest:
        return set()
    forms = {name}
    # WL writes the same stop with a hyphen and with a space: the
    # directory has "Küniglberg, ORF-Zentrum", the 8A notices of
    # 16.-24.11.2026 "Küniglberg, ORF Zentrum", which read "ORF Centre"
    # in English (KI-Wächter #2218, #2223).
    spaced = _HYPHEN_IN_NAME_RE.sub(" ", rest)
    if spaced != rest:
        forms.add(f"{place}, {spaced}")
    words = rest.split(" ")
    for start in range(1, len(words)):
        tail = " ".join(words[start:])
        if len(tail) >= 6 and tail[0].isupper():
            forms.add(f"{place}, {tail}")
    return forms


# WL writes one stop with whatever stands between the words of its name: the
# directory's "Kaisermühlen, VIC" read "Kaisermühlen-VIC", "Kaisermühlen,-VIC",
# "Kaisermühlen V.I.C." and "Kaisermühlen, V.I.C." in the WL texts of June to
# December 2026, "Julius-Raab-Platz" read "Julius Raab Platz" and
# "Franz-Josefs-Bahnhof" "Franz Josefs Bahnhof". A form the masker did not
# know reached the model as words, and the English feed read "between the
# stations Kaisermühle V.I.C." (11.12.2026, KI-Wächter issue #2260), "from
# Julius Raab place" and "from Franz Josefs station". The rule is the shape
# of the name, not a list of its spellings: between two words of a name any
# space, hyphen or comma stands for the same name, a period inside a word may
# be followed by a space ("3.Tor", "3. Tor"), and a word in capitals of two to
# five letters may be written with a period behind each letter ("VIC",
# "V.I.C."). Only the forms of the directory's own words count, so a phrase
# of running text still needs every word of a name, in order.
_NAME_PART_SEPARATOR = r"[\s,-]+"
_NAME_PART_SEPARATOR_RE: re.Pattern[str] = re.compile(_NAME_PART_SEPARATOR)
_INITIALS_RE: re.Pattern[str] = re.compile(latin_names(r"[A-ZÄÖÜ]{2,5}"))


def _name_part_pattern(part: str) -> str:
    """The regex of one word of a stop name (see above)."""
    if _INITIALS_RE.fullmatch(part):
        dotted = r"\.".join(re.escape(letter) for letter in part)
        return rf"(?:{re.escape(part)}|{dotted}\.?)"
    return r"\.\s?".join(re.escape(piece) for piece in part.split(".")) if "." in part.rstrip(".") else re.escape(part)


def station_name_pattern(name: str) -> str:
    """A regex for *name* that every spelling of the separators between its words matches (see above)."""
    parts = [part for part in _NAME_PART_SEPARATOR_RE.split(name.strip(" ,-")) if part]
    return _NAME_PART_SEPARATOR.join(_name_part_pattern(part) for part in parts)
