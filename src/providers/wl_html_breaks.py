"""WL disruption texts glue two lines of their HTML together: put the word boundary back.

WL sends every long disruption (``stoerunglang``) twice: as plain text
(``description``) and as HTML (``descriptionHTML``). The plain text is the
HTML without its tags, and a line break (``<br>``, a new paragraph) leaves
nothing behind. Where WL ends a line without a full stop or colon, two
words become one. Real text, ``data/raw/wl/trafficInfoList.json``
(I20261214-0036, 14.12.2026)::

    HTML:  Umleitung in Richtung Prater Hauptallee<br>zwischen Karlsplatz U …
           Umleitung in Richtung Nußdorf<br>zwischen Schwarzenbergplatz und Börse<br>über Stubentor U …
    plain: Umleitung in Richtung Prater Hauptalleezwischen Karlsplatz U …
           Umleitung in Richtung Nußdorfzwischen Schwarzenbergplatz und Börseüber Stubentor U …

The feed showed "Prater Hauptalleezwischen" (KI-Wächter, issue #2262).
``src/feed_build/wl_spacing.py`` repairs the gaps it can recognise in the
plain text alone (behind a full stop or a line label); a gap between two
words cannot be told from a real word there ("Richtungenzwischen"), but the
HTML says where WL broke the line. :func:`plain_description` walks the plain
text along the HTML's lines and puts a space where a line starts right
behind the previous one without any whitespace, and only where the new line
starts with a letter or digit. A hyphen, slash or bracket at the end of a
line stays glued ("Julius-<br>Raab-Platz" would be one name). Where the two
texts do not match up (other wording, other characters), the plain text
stays exactly as WL sent it.
"""

from __future__ import annotations

import html
import re
from typing import Any

__all__ = ["plain_description"]

# The tags after which a browser starts a new line.
_LINE_BREAK_RE = re.compile(r"<\s*(?:br|/?p|/?div|/?li|/?ul|/?ol|/?h[1-6])\b[^>]*>", re.IGNORECASE)
_TAG_RE = re.compile(r"<[^>]*>")
# A line that ends on one of these continues the same word on the next line.
_GLUE_ENDS = frozenset("-‐/(")


def _html_lines(description_html: str) -> list[str]:
    """The visible lines of *description_html*, whitespace collapsed, empty ones left out."""
    lines = (
        " ".join(html.unescape(_TAG_RE.sub("", part)).split())
        for part in _LINE_BREAK_RE.split(description_html)
    )
    return [line for line in lines if line]


def _line_end(plain: str, start: int, line: str) -> int | None:
    """Where *line* ends in *plain* when it starts at *start*; ``None`` if the characters differ.

    Whitespace does not count on either side: WL's plain text collapses or
    drops the spaces of its HTML (``Ersatz:  U-Bahnlinien`` in the HTML,
    ``Ersatz: U-Bahnlinien`` in the plain text).
    """
    end = start
    for char in line.replace(" ", ""):
        while end < len(plain) and plain[end].isspace():
            end += 1
        if end >= len(plain) or plain[end] != char:
            return None
        end += 1
    return end


def _with_breaks(plain: str, lines: list[str]) -> str | None:
    """*plain* with a space where one of *lines* begins glued to the one before; ``None`` on mismatch."""
    out: list[str] = []
    pos = 0
    for line in lines:
        start = pos
        while start < len(plain) and plain[start].isspace():
            start += 1
        end = _line_end(plain, start, line)
        if end is None:
            return None
        # No whitespace between the end of the previous line and this one.
        if 0 < pos == start and plain[pos - 1] not in _GLUE_ENDS and line[0].isalnum():
            out.append(" ")
        out.append(plain[pos:end])
        pos = end
    if plain[pos:].strip():
        return None
    out.append(plain[pos:])
    return "".join(out)


def plain_description(info: dict[str, Any]) -> str:
    """The plain ``description`` of a WL traffic info, with the word boundaries of its HTML lines.

    Args:
        info: One entry of WL's ``trafficInfos`` (``description`` and, for a
            long message, ``descriptionHTML``).

    Returns:
        ``description`` stripped, with a space where one of the HTML's lines
        starts right behind the previous one; ``description`` unchanged when
        there is no HTML or the two do not match character for character.
    """
    plain = str(info.get("description") or "").strip()
    description_html = info.get("descriptionHTML")
    if not plain or not isinstance(description_html, str) or "<" not in description_html:
        return plain
    repaired = _with_breaks(plain, _html_lines(description_html))
    return plain if repaired is None else repaired
