"""WL's heading over a display text: asterisks are markup, and a heading that only names the line reads "Störung".

Over many display texts (``stoerungkurz``) of the U-Bahn WL sets a heading.
Title and text of the message hold it alike, and WL writes it in many ways
(28 messages from May to December 2026)::

    **Störung U2**          Kein Betrieb zwischen Rathaus > und Schottenring >   (28.12.2026)
    U2 Störung              Kein Betrieb zwischen Rathaus und Schottenring       (11.12.2026)
    Linie U4                Kein Betrieb zw.Heiligenstadt und Schottenring       (27.11.2026)
    Störung Linie U2        Kein Betrieb zwischen Schottenring und Schottentor   (22.07.2026)

No rule of the feed knew that these lines are one heading. The feed read
"U2: **Störung U2** Kein Betrieb …" over nothing but the time line
(28.12.2026, found by the KI-Wächter), "U4: Linie U4 Kein Betrieb …" over the
same sentence once more (27.11.2026, 17:30 to 23:00), or "Störung" as a cause
beside the real one ("U2: Störung, Schadhaftes Fahrzeug", 11.12.2026).

Two or more asterisks in a row are markup and leave the text; the words
between them keep a board line of their own. A heading that holds only the
word "Störung" and the lines of a disruption says the same in every spelling,
and the prefix ("U2:") names the line already: it reads "Störung". From there
on the rules of every display text apply. The first line is the title and the
rest the text (operator decision 2026-12-03): "U2: Störung" over "Kein Betrieb
zwischen Rathaus und Schottenring.". Beside a message that names the cause,
"Störung" is none of its own (``wl_tickers._known_incident``).

"Linie U4" does not say "Störung", but WL set it only over closures of the
U-Bahn (seven since May), and no display text of the U-Bahn announced planned
works without naming them. Trams and buses are different: "Linien 25 und 26"
stood over "Betrieb ab Josef-Baumann-Gasse", track works from 14.09.2026. Such
a heading stays.

Any other heading stays too, as the cause it is: "**Verspätung**" over
"Schadhaftes Fahrzeug" (9, 18.09.2026) reads like WL's "Verspätung" over
"Schadhafter Zug" without the marks. So does one that names only some of the
item's lines, because it says which ones, and a first line whose sentence
goes on in small letters.
"""

from __future__ import annotations

import re
from typing import Any

from ..providers.wl_lines import _extract_prefix_lines

__all__ = ["plain_line_heading"]

_HEADING = "Störung"
_LINE_WORDS = frozenset({"linie", "linien", "und"})
_UNDERGROUND_LINE_RE = re.compile(r"u\d")

# "**Störung U2**" at the start of a text, with the rest on the next board
# line or behind the closing marks ("**Störung U2** Kein Betrieb …", 09.09.2026).
_MARKED_HEADING_RE = re.compile(r"^\s*\*{2,}(?P<heading>[^*\n]+)\*{2,}\s*")
_MARKS_RE = re.compile(r"\*{2,}")
_WORD_RE = re.compile(r"\w+")


def _without_marks(text: str) -> str:
    """*text* without WL's asterisks; the words between the first ones end their board line."""
    if not _MARKS_RE.search(text):
        return text
    text = _MARKS_RE.sub(" ", _MARKED_HEADING_RE.sub(lambda match: f"{match['heading']}\n", text))
    return "\n".join(" ".join(line.split()) for line in text.strip().split("\n"))


def _words(text: str) -> list[str]:
    return [word.casefold() for word in _WORD_RE.findall(text)]


def _only_names_the_line(heading: str, lines: set[str]) -> bool:
    """Whether *heading* holds "Störung", with all the *lines* or none, and nothing else.

    A heading without the word counts where all lines are the U-Bahn's (see
    module doc); "U6E" is a bus.
    """
    words = set(_words(heading))
    named = words & lines
    if not words <= lines | _LINE_WORDS | {_HEADING.casefold()} or named not in (lines, set()):
        return False
    return _HEADING.casefold() in words or bool(named) and all(map(_UNDERGROUND_LINE_RE.fullmatch, lines))


def _below_heading(body: str, rest: str, lines: set[str]) -> str | None:
    """What the title *body* says behind the heading, ``None`` where it is not *rest*, the text below the heading.

    The title may hold the whole heading or what the fetch left of it
    ("Störung Kein Betrieb …": ``_tidy_title_wl`` and the line prefix each
    take a part).
    """
    heading_words = lines | _LINE_WORDS | {_HEADING.casefold()}
    words = body.split()
    start = 0
    while start < len(words) and heading_words.issuperset(_words(words[start])):
        start += 1
    below = " ".join(words[start:])
    return below if not below or _words(below)[:1] == _words(rest)[:1] else None


def plain_line_heading(item: dict[str, Any]) -> dict[str, Any]:
    """*item* without WL's heading markup, and with "Störung" for a heading that only names its line (see module doc).

    Args:
        item: A WL item as the cache holds it.

    Returns:
        *item* itself when its title and text hold neither, else a copy. A
        title that says something else than the text below the heading stays,
        and the heading leaves the text.
    """
    title, desc = item.get("title"), item.get("description")
    if not isinstance(title, str) or not isinstance(desc, str):
        return item
    body, tokens = _extract_prefix_lines(" ".join(title.split()))
    text, shown = _without_marks(desc), " ".join(_without_marks(body).split())
    heading, _, rest = text.strip().partition("\n")
    rest = rest.strip()
    lines = {token.casefold() for token in tokens}
    if item.get("category") == _HEADING and rest[:1].isupper() and _only_names_the_line(heading, lines):
        below = _below_heading(shown, rest, lines)
        text = rest if below is None else f"{_HEADING}\n{rest}"
        shown = shown if below is None else f"{_HEADING} {below}".strip()
    if text == desc and shown == body:
        return item
    return {**item, "title": f"{'/'.join(tokens)}: {shown}" if tokens else shown, "description": text}
