"""A WL stop or street name with one slip of the keyboard: the directory's spelling goes back before anything reads the text.

WL types the texts of its display tickers by hand. The one of 24.11.2026
read "11: Schadhafter Zug Betrieb ab Grillgase" (KI-Wächter, issue #2226),
the one of 19.12.2026 "63A: Schadhafter Pkw Betrieb ab
Hans-Mandl-Berufschule" for the stop Hans-Mandl-Berufsschule (#2266). The
masking knows the directory's names, not their slips, so the model
translated the words: "Grill Gases", "Hans Mandl Vocational School", and
earlier "Trains keep Währinger quality" (Währinger Gütel, 17.09.2026),
"Trains keep moving belt" (Währigner Gürtel) and "Folktheter" (Volkstheter).
The German feed showed the slip.

A name of the station directory counts from eight letters on: every WL stop
name, with and without its S/U marker, and every street word in a name
("Enkplatz, Grillgasse" also gives "Grillgasse"). Two kinds of slip in one
of its words are that name on every line:

* one of two equal letters is missing ("Grillgase"), or a letter is typed
  twice ("Scchwarzenbergplatz");
* the second letter is still a capital ("FIckeysstraße").

Two more are that name only if one of the item's own lines stops there:

* any other letter is missing ("Julis-Raab-Platz");
* two neighbouring letters are swapped ("Kalrsplatz").

They need the line because Vienna has streets that are one such slip away
from a stop's name: Schickgasse (92A) and the stop Schlickgasse (D),
Zeidlergasse and the stop Ziedlergasse (58A), five more. Tried on the 7043
street names of the city's street graph (data.gv.at, 22.12.2026), the repair
changes none without a line and only these seven with all lines at once; none
of the seven lies within 300 m of a stop of the look-alike's lines. A wrong
letter and an additional one stay as WL wrote them, because they can be
another street (Dennweg and Rennweg, Lainzer and Linzer Straße) or another
word (Station and Stadion).

A word of the directory itself is never a slip (the 17A stops at
Bischofgasse, the 63A at Bischoffgasse). The other words of a longer name
have to stand in their places, with a space, hyphen, comma, period or slash
between ("Hans-Mandl-…"), and a hyphen to one more word makes another name
(Innozenz-Lang-Gasse is not Lange Gasse). Where two names fit ("Stiegegasse"
on the 57A: Stiegengasse, Stiegergasse) nothing changes. Only the slipped
word is replaced; HTML tags and web addresses stay.

A spacing accent typed inside a word goes too: WL's ticker of 11.12.2026
read "O: Rettungseinsatz Züge ha´lten bei Linie 11". The stop rule did not
know "ha´lten", the English feed read "Trains were on line 11" (KI-Wächter,
issue #2260), and the German feed showed the typo. German writes no "´" or
"`" between two letters, so one there is a slip of the keyboard
(:func:`repair_stray_accents`); an apostrophe ("Josef's") is another
character and stays.
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterable, Mapping, Sequence
from functools import lru_cache
from typing import Any, NamedTuple

from ..utils.wl_stop_markers import without_stop_markers
from .station_name_forms import _WL_STOP_NOISE_RE

__all__ = ["StopNames", "stop_names", "repair_name_slips", "repair_stray_accents", "repair_wl_typos"]

_STREET_NAME_RE = re.compile(
    r"[A-ZÄÖÜ][\w-]*(?:gasse|straße|platz|weg|gürtel|ring|allee|kai|brücke|zeile|markt|steig|lände)",
)
# A word in plain text or HTML: WL's notices write "H&uuml;tteldorf", so an
# umlaut entity is a letter; any other entity ("&nbsp;") is matched to be
# passed over (no group).
_LETTER_ENTITY = r"&(?:[AOUaou]uml|szlig);"
_WORD_RE: re.Pattern[str] = re.compile(rf"(?P<word>(?:[^\W_]|{_LETTER_ENTITY})+)|&#?\w+;")
# What may stand between two words of one name ("Hans-Mandl-…", "St. Marx", "Parlament/ Volkstheater").
_GAP_RE: re.Pattern[str] = re.compile(r"(?:[\s,./-]|&nbsp;){1,4}")
# HTML tags and web addresses: a link stays as it is.
_LINK_RE: re.Pattern[str] = re.compile(r"(</?[A-Za-z][^<>]*>|(?:https?://|www\.)[^\s<>]+)")
_MIN_NAME_LETTERS = 8
_MIN_WORD_LETTERS = 4
_MAX_WORD_LETTERS = 40  # longer than any word of a name; bounds the work on a broken text


class _Name(NamedTuple):
    """One name of the directory: its words in order and the WL lines that stop there."""

    words: tuple[str, ...]
    lines: frozenset[str]


class StopNames(NamedTuple):
    """What the repair reads of the station directory (:func:`stop_names`)."""

    words: frozenset[str]  # every word of every name: spelled right, never a slip
    holders: Mapping[str, Sequence[tuple[_Name, int]]]  # a word of a name that counts -> the names, its place in them
    shortened: Mapping[str, frozenset[str]]  # such a word without one of its letters -> the word


def _words(name: str) -> list[str]:
    """The words of a directory name, letters and digits only."""
    return re.findall(r"[^\W_]+", name)


def stop_names(entries: Iterable[Mapping[str, Any]]) -> StopNames:
    """The names of the station directory, indexed for :func:`repair_name_slips`.

    Args:
        entries: Station entries as in ``data/stations.json`` (``name``,
            ``wl_stops``, ``wl_lines``).

    Returns:
        Every word of every name, and for the names that count (WL stop
        names and street words from eight letters on) where each word stands.
    """
    words: set[str] = set()
    lines_of: dict[tuple[str, ...], set[str]] = {}
    for entry in entries:
        stops = list(dict.fromkeys(str(stop.get("name") or "") for stop in entry.get("wl_stops") or [] if isinstance(stop, dict)))
        spellings = [_WL_STOP_NOISE_RE.sub(" ", name) for name in stops]
        spellings += [without_stop_markers(name) for name in spellings]
        written = [str(entry.get("name") or ""), *stops, *spellings]
        words.update(word for name in written for word in _words(name))
        streets = [street for name in written for street in _STREET_NAME_RE.findall(name)]
        for name in [*spellings, *streets]:
            parts = tuple(_words(name))
            if sum(map(len, parts)) >= _MIN_NAME_LETTERS:
                lines_of.setdefault(parts, set()).update(map(str, entry.get("wl_lines") or []))
    holders: dict[str, list[tuple[_Name, int]]] = {}
    for parts, lines in lines_of.items():
        for place, word in enumerate(parts):
            if len(word) >= _MIN_WORD_LETTERS and word.isalpha():
                holders.setdefault(word, []).append((_Name(parts, frozenset(lines)), place))
    shortened: dict[str, set[str]] = {}
    for word in holders:
        for index in range(len(word)):
            shortened.setdefault(word[:index] + word[index + 1 :], set()).add(word)
    return StopNames(frozenset(words), holders, {short: frozenset(full) for short, full in shortened.items()})


@lru_cache(maxsize=1)
def _directory() -> StopNames:
    try:
        from ..utils.stations import _station_entries
    except ImportError:  # pragma: no cover - the directory helper ships with the package
        return stop_names([])
    return stop_names(_station_entries())


def _is_halved(right: str, written: str) -> bool:
    """Whether *written* lacks one of two equal letters of *right*, which has one letter more."""
    index = next((i for i, (a, b) in enumerate(zip(right, written, strict=False)) if a != b), len(written))
    return index > 0 and right[index] == right[index - 1]


def _right_words(written: str, names: StopNames) -> dict[str, bool]:
    """The words of *names* that one slip turns into *written*; ``True`` where only the line can tell (see module doc)."""
    found = {right: not _is_halved(right, written) for right in names.shortened.get(written, ())}
    if written[:2].isupper() and written[2:].islower():
        found[written[0] + written[1:].lower()] = False
    for index in range(1, len(written)):
        before, here = written[index - 1], written[index]
        if before == here:
            found[written[:index] + written[index + 1 :]] = False
        else:
            found[written[: index - 1] + here + before + written[index + 1 :]] = True
    return {right: needs_line for right, needs_line in found.items() if right in names.holders}


def _plain(token: re.Match[str]) -> str:
    """The word of a match of ``_WORD_RE`` with its umlaut entities as letters."""
    return html.unescape(token.group())


def _gap(tokens: Sequence[re.Match[str]], index: int) -> str:
    """What stands between the word *index* and the next one, "" outside the text."""
    return tokens[index].string[tokens[index].end() : tokens[index + 1].start()] if 0 <= index < len(tokens) - 1 else ""


def _stands_around(name: _Name, place: int, tokens: Sequence[re.Match[str]], index: int) -> bool:
    """Whether the word *index* stands in *name*: the other words around it, only separators between, no hyphen to more."""
    first = index - place
    last = first + len(name.words) - 1
    if first < 0 or last >= len(tokens):
        return False
    if any(_plain(tokens[first + at]) != word for at, word in enumerate(name.words) if at != place):
        return False
    if "-" in (_gap(tokens, first - 1), _gap(tokens, last)):
        return False
    return all(_GAP_RE.fullmatch(_gap(tokens, at)) for at in range(first, last))


def _right_spelling(tokens: Sequence[re.Match[str]], index: int, names: StopNames, lines: frozenset[str]) -> str | None:
    """The directory's word for the word *index*, if it is one slip of exactly one (see module doc)."""
    written = _plain(tokens[index])
    if written in names.words or not written.isalpha() or len(written) > _MAX_WORD_LETTERS:
        return None
    rights = {
        right
        for right, needs_line in _right_words(written, names).items()
        for name, place in names.holders[right]
        if (not needs_line or name.lines & lines) and _stands_around(name, place, tokens, index)
    }
    return rights.pop() if len(rights) == 1 else None


def repair_name_slips(text: str, lines: Iterable[str] = ()) -> str:
    """*text* with each stop or street name that has one slip in the directory's spelling (see module doc).

    Args:
        text: Title or description of a WL item, plain or HTML.
        lines: The item's own lines ("63A"). A missing or swapped letter
            counts only in the name of a stop of one of them.

    Returns:
        *text* with only the slipped words replaced.
    """
    names, own = _directory(), frozenset(lines)
    parts = _LINK_RE.split(text)
    for at in range(0, len(parts), 2):  # the odd parts are the tags and addresses
        tokens = [match for match in _WORD_RE.finditer(parts[at]) if match["word"]]
        for index in range(len(tokens) - 1, -1, -1):
            right = _right_spelling(tokens, index, names, own)
            if right is not None:
                start, end = tokens[index].span()
                parts[at] = parts[at][:start] + right + parts[at][end:]
    return "".join(parts)


# A spacing acute or grave accent between two letters ("ha´lten").
_STRAY_ACCENT_RE: re.Pattern[str] = re.compile(r"(?<=[^\W\d_])[´`](?=[^\W\d_])")


def repair_stray_accents(text: str) -> str:
    """*text* without a spacing accent typed inside a word (see module doc)."""
    return _STRAY_ACCENT_RE.sub("", text) if text else text


def repair_wl_typos(text: str, lines: Iterable[str] = ()) -> str:
    """*text* with WL's typing slips repaired: stray accents, then one slip in a name (:func:`repair_name_slips`).

    Args:
        text: Title or description of a WL item.
        lines: The item's own lines, as in its title.

    Returns:
        The repaired text.
    """
    return repair_name_slips(repair_stray_accents(text), lines) if text else text
